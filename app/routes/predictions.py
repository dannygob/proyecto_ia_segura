import io

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status

from app.dependencies import get_owner_sub
from app.repositories.predictions import get_registered_model, list_registered_models
from app.schemas.prediction import (
    PredictionRequest,
    PredictionResponse,
)
from app.security.audit import record_audit
from app.security.principal import require_csrf
from app.security.rbac import require_any_role
from app.services.prediction import (
    PredictionError,
    load_registered_pipeline,
    resolve_registered_model,
    rows_to_frame,
)


router = APIRouter(prefix="/api/models", tags=["predictions"])
MAX_BATCH_BYTES = 5 * 1024 * 1024
MAX_BATCH_ROWS = 10_000


def get_prediction_context(owner_sub: str, model_id: str):
    model = get_registered_model(owner_sub, model_id)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Modelo no disponible.",
        )
    try:
        artifact = resolve_registered_model(
            owner_sub,
            model_id,
            model["artifact_path"],
            model["state"],
        )
    except PredictionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    pipeline = load_registered_pipeline(artifact)
    manifest = model["manifest"]
    return pipeline, manifest


@router.get("")
def list_models(
    request: Request,
    owner_sub: str = Depends(get_owner_sub),
) -> dict:
    require_any_role(request, {"lector", "analista"})
    return {"models": list_registered_models(owner_sub)}


@router.post("/{model_id}/predict", response_model=PredictionResponse)
def predict_json(
    request: Request,
    model_id: str,
    payload: PredictionRequest,
    owner_sub: str = Depends(get_owner_sub),
) -> PredictionResponse:
    require_csrf(request)
    require_any_role(request, {"lector", "analista"})
    pipeline, manifest = get_prediction_context(owner_sub, model_id)
    feature_columns = manifest["feature_columns"]
    units = manifest.get("units", "EUR")
    try:
        row_ids, frame = rows_to_frame(payload.rows, feature_columns)
        predicted = pipeline.predict(frame)
    except PredictionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="La entrada no es compatible con el modelo.",
        ) from exc
    record_audit(
        owner_sub,
        "prediction",
        "model",
        model_id,
        "success",
    )
    return PredictionResponse(
        model_id=model_id,
        version="1",
        predictions=[
            {
                "row_id": row_id,
                "prediction": float(prediction),
                "units": units,
            }
            for row_id, prediction in zip(row_ids, predicted)
        ],
    )


@router.post("/{model_id}/predict-csv", response_model=PredictionResponse)
async def predict_csv(
    request: Request,
    model_id: str,
    file: UploadFile = File(...),
    separator: str = Query(default=";"),
    decimal: str = Query(default=","),
    owner_sub: str = Depends(get_owner_sub),
) -> PredictionResponse:
    require_csrf(request)
    require_any_role(request, {"lector", "analista"})
    if separator not in {",", ";", "\t"} or decimal not in {".", ","} or separator == decimal:
        raise HTTPException(status_code=422, detail="Configuracion CSV no permitida.")
    pipeline, manifest = get_prediction_context(owner_sub, model_id)
    content = await file.read(MAX_BATCH_BYTES + 1)
    if len(content) > MAX_BATCH_BYTES:
        raise HTTPException(status_code=413, detail="El CSV supera el limite.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="El CSV debe usar UTF-8.") from exc
    try:
        frame = pd.read_csv(
            io.StringIO(text),
            sep=separator,
            decimal=decimal,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail="El CSV no es valido.") from exc
    if frame.empty:
        raise HTTPException(status_code=422, detail="El CSV no contiene filas.")
    if len(frame) > MAX_BATCH_ROWS:
        raise HTTPException(status_code=413, detail="El lote supera el limite de filas.")
    feature_columns = manifest["feature_columns"]
    if "row_id" not in frame.columns:
        raise HTTPException(status_code=422, detail="Falta la columna row_id.")
    missing = set(feature_columns) - set(frame.columns)
    extra = set(frame.columns) - set(feature_columns) - {"row_id"}
    if missing:
        raise HTTPException(
            status_code=422,
            detail="Faltan columnas: " + ", ".join(sorted(missing)),
        )
    if extra:
        raise HTTPException(
            status_code=422,
            detail="Columnas no previstas: " + ", ".join(sorted(extra)),
        )
    try:
        predicted = pipeline.predict(frame[feature_columns])
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="Una fila no es compatible con el modelo.",
        ) from exc
    row_ids = frame["row_id"].astype(str).tolist()
    units = manifest.get("units", "EUR")
    record_audit(
        owner_sub,
        "prediction_batch",
        "model",
        model_id,
        "success",
    )
    return PredictionResponse(
        model_id=model_id,
        version="1",
        predictions=[
            {
                "row_id": row_id,
                "prediction": float(prediction),
                "units": units,
            }
            for row_id, prediction in zip(row_ids, predicted)
        ],
    )
