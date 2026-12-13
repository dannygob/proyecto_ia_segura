from pathlib import Path

import joblib
import pandas as pd

from app.schemas.prediction import PredictionRow


class PredictionError(ValueError):
    pass


def resolve_registered_model(
    owner_sub: str,
    model_id: str,
    artifact_path: str,
    state: str,
) -> Path:
    if state != "completed":
        raise PredictionError("El modelo no esta disponible.")
    expected_directory = (
        Path("/app/storage/models")
        / owner_sub
        / model_id
    ).resolve()
    artifact = Path(artifact_path).resolve()
    if artifact.parent != expected_directory:
        raise PredictionError("El artefacto no pertenece al modelo registrado.")
    if artifact.name != "model.joblib":
        raise PredictionError("El artefacto no tiene el nombre registrado.")
    if not artifact.is_file():
        raise PredictionError("El artefacto registrado no existe.")
    return artifact


def load_registered_pipeline(artifact: Path):
    # The route resolves only a server-created, owner-checked model_id.
    return joblib.load(artifact)


def rows_to_frame(
    rows: list[PredictionRow],
    feature_columns: list[str],
) -> tuple[list[str], pd.DataFrame]:
    row_ids: list[str] = []
    records: list[dict] = []
    for row in rows:
        missing = set(feature_columns) - set(row.features)
        extra = set(row.features) - set(feature_columns)
        if missing:
            raise PredictionError(
                "Faltan columnas: " + ", ".join(sorted(missing))
            )
        if extra:
            raise PredictionError(
                "Columnas no previstas: " + ", ".join(sorted(extra))
            )
        row_ids.append(row.row_id)
        records.append({column: row.features[column] for column in feature_columns})
    frame = pd.DataFrame.from_records(records, columns=feature_columns)
    for column in feature_columns:
        values = frame[column]
        if values.isna().any():
            raise PredictionError(f"{column}: contiene un valor ausente.")
    return row_ids, frame
