import json
import shutil
import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status

from app.dependencies import get_owner_sub
from app.domain.dataset import CsvContract
from app.repositories.datasets import create_dataset, get_dataset, list_datasets
from app.schemas.dataset import DatasetResponse
from app.security.audit import record_audit
from app.security.principal import require_csrf
from app.security.rbac import require_any_role, require_role
from app.services.conversions import CurrencyRateError
from app.services.csv_importer import CsvImportError, build_import, save_dataset_file


router = APIRouter(tags=["datasets"])
STORAGE_ROOT = Path("/app/storage")


@router.get("/api/datasets")
def list_owned_datasets(
    request: Request,
    owner_sub: str = Depends(get_owner_sub),
) -> dict:
    require_any_role(request, {"lector", "analista"})
    return {"datasets": list_datasets(owner_sub)}


@router.post("/datasets", response_model=DatasetResponse)
@router.post("/api/datasets", response_model=DatasetResponse)
async def import_dataset(
    request: Request,
    file: UploadFile = File(...),
    dictionary_file: UploadFile | None = File(default=None),
    target_column: str = Query(default="precio"),
    separator: str = Query(default=";"),
    decimal: str = Query(default=","),
    conversions_json: str = Form(default="{}"),
    owner_sub: str = Depends(get_owner_sub),
) -> DatasetResponse:
    require_csrf(request)
    require_role(request, "analista")
    dictionary: dict | None = None
    if dictionary_file is not None:
        try:
            dictionary = json.loads((await dictionary_file.read(1_048_576)).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El diccionario no contiene JSON UTF-8 valido.",
            ) from exc
    try:
        conversions = json.loads(conversions_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La configuración de unidades no contiene JSON válido.",
        ) from exc
    if not isinstance(conversions, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La configuración de unidades debe ser un objeto JSON.",
        )

    content = await file.read(5 * 1024 * 1024 + 1)
    contract = CsvContract(
        target_column=target_column,
        separator=separator,
        decimal=decimal,
    )
    try:
        imported, normalized_frame = await asyncio.to_thread(
            build_import,
            content=content,
            contract=contract,
            dictionary=dictionary,
            name=file.filename or "dataset.csv",
            conversions=conversions,
        )
    except CsvImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except CurrencyRateError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    normalized_content = None
    if imported.unit_conversions:
        normalized_content = normalized_frame.to_csv(
            index=False,
            sep=separator,
            decimal=decimal,
        ).encode("utf-8")

    try:
        storage_path = save_dataset_file(
            STORAGE_ROOT,
            owner_sub,
            imported.id,
            content,
            normalized_content=normalized_content,
        )
        create_dataset(owner_sub, str(storage_path), imported)
        record_audit(
            owner_sub,
            "dataset_import",
            "dataset",
            imported.id,
            "success",
        )
    except Exception as exc:
        if "storage_path" in locals():
            shutil.rmtree(storage_path.parent, ignore_errors=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo registrar el dataset.",
        ) from exc

    return DatasetResponse(
        id=imported.id,
        name=imported.name,
        sha256=imported.sha256,
        row_count=imported.row_count,
        column_count=imported.column_count,
        columns=imported.columns,
        missing_counts=imported.missing_counts,
        preview=imported.preview,
        dictionary=imported.dictionary,
        feature_columns=imported.feature_columns,
        excluded_columns=imported.excluded_columns,
        unit_conversions=imported.unit_conversions or {},
    )


@router.get("/datasets/{dataset_id}", response_model=DatasetResponse)
@router.get("/api/datasets/{dataset_id}", response_model=DatasetResponse)
def read_dataset(
    request: Request,
    dataset_id: str,
    owner_sub: str = Depends(get_owner_sub),
) -> DatasetResponse:
    require_any_role(request, {"lector", "analista"})
    dataset = get_dataset(owner_sub, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset no disponible.",
        )
    schema = dataset["schema"]
    return DatasetResponse(
        id=dataset["id"],
        name=dataset["name"],
        sha256=dataset["sha256"],
        row_count=dataset["row_count"],
        column_count=dataset["column_count"],
        columns=tuple(schema["columns"]),
        missing_counts=schema["missing_counts"],
        preview=(),
        dictionary=dataset["dictionary"],
        feature_columns=tuple(schema.get("feature_columns", [])),
        excluded_columns=tuple(schema.get("excluded_columns", [])),
        unit_conversions=dataset.get("unit_conversions", {}),
    )
