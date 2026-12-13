import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd

from app.domain.dataset import CsvContract, DatasetImport
from app.services.conversions import ConversionError, apply_column_conversions


MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 10_000
MAX_COLUMNS = 100
BUSINESS_ID_COLUMNS = {"house_id", "vivienda_id", "id"}


class CsvImportError(ValueError):
    pass


def validate_contract(contract: CsvContract) -> None:
    if contract.separator not in {",", ";", "\t"}:
        raise CsvImportError("Separador no permitido.")
    if contract.decimal not in {".", ","}:
        raise CsvImportError("Separador decimal no permitido.")
    if contract.separator == contract.decimal:
        raise CsvImportError("Separador y decimal deben ser distintos.")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", contract.target_column):
        raise CsvImportError("El nombre del objetivo contiene caracteres no permitidos.")


def parse_csv(
    content: bytes,
    contract: CsvContract,
) -> tuple[pd.DataFrame, str]:
    validate_contract(contract)
    if not content:
        raise CsvImportError("El archivo esta vacio.")
    if len(content) > MAX_BYTES:
        raise CsvImportError("El archivo supera el limite de 5 MB.")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvImportError("El archivo no usa codificacion UTF-8.") from exc

    try:
        frame = pd.read_csv(
            io.StringIO(text),
            sep=contract.separator,
            decimal=contract.decimal,
            low_memory=False,
        )
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise CsvImportError("No se pudo analizar la estructura CSV.") from exc

    if frame.empty:
        raise CsvImportError("El CSV no contiene filas.")
    if len(frame) > MAX_ROWS:
        raise CsvImportError("El CSV supera el limite de 10000 filas.")
    if len(frame.columns) > MAX_COLUMNS:
        raise CsvImportError("El CSV supera el limite de 100 columnas.")
    raw_header = text.splitlines()[0].split(contract.separator)
    normalized_raw_header = [column.strip() for column in raw_header]
    if len(normalized_raw_header) != len(set(normalized_raw_header)):
        raise CsvImportError("Hay encabezados duplicados.")

    normalized_columns = [str(column).strip() for column in frame.columns]
    if any(not column for column in normalized_columns):
        raise CsvImportError("Hay un encabezado vacio.")
    if contract.target_column not in normalized_columns:
        raise CsvImportError("La columna objetivo no existe.")

    missing_required = [
        column
        for column in frame.columns
        if frame[column].isna().all()
    ]
    if missing_required:
        raise CsvImportError("Una columna esta vacia por completo.")

    target = pd.to_numeric(frame[contract.target_column], errors="coerce")
    if target.isna().any():
        raise CsvImportError("La columna objetivo contiene valores no numericos o vacios.")
    if (target <= 0).any():
        raise CsvImportError("La columna objetivo contiene valores no positivos.")

    if "superficie" in frame.columns:
        surface = pd.to_numeric(frame["superficie"], errors="coerce")
        if surface.isna().any() or (surface <= 0).any():
            raise CsvImportError("La superficie debe ser positiva.")
    if "edad" in frame.columns:
        age = pd.to_numeric(frame["edad"], errors="coerce")
        present_age = age.dropna()
        if (present_age < 0).any():
            raise CsvImportError("La edad debe ser cero o positiva.")

    sha256 = hashlib.sha256(content).hexdigest()
    return frame, sha256


def build_import(
    content: bytes,
    contract: CsvContract,
    dictionary: dict[str, Any] | None,
    name: str,
    conversions: dict[str, Any] | None = None,
) -> tuple[DatasetImport, pd.DataFrame]:
    frame, sha256 = parse_csv(content, contract)
    try:
        internal_only = conversions is None or conversions == {}
        frame, unit_conversions = apply_column_conversions(frame, conversions, internal_only=internal_only)
    except ConversionError as exc:
        raise CsvImportError(str(exc)) from exc

    columns = tuple(str(column) for column in frame.columns)
    missing_counts = {
        column: int(frame[column].isna().sum())
        for column in columns
    }
    preview = tuple(
        json.loads(frame.head(5).to_json(orient="records", date_format="iso"))
    )
    excluded_columns = tuple(
        column
        for column in columns
        if column.lower() in BUSINESS_ID_COLUMNS
    )
    feature_columns = tuple(
        column
        for column in columns
        if column not in excluded_columns and column != contract.target_column
    )
    converted_dictionary = dict(dictionary or {})
    for column, conversion in unit_conversions.items():
        column_metadata = converted_dictionary.get(column)
        if not isinstance(column_metadata, dict):
            column_metadata = {}
        else:
            column_metadata = dict(column_metadata)
        column_metadata["unit"] = conversion["to_unit"]
        converted_dictionary[column] = column_metadata

    return (
        DatasetImport(
            id=str(uuid4()),
            name=name,
            sha256=sha256,
            row_count=len(frame),
            column_count=len(columns),
            columns=columns,
            missing_counts=missing_counts,
            preview=preview,
            dictionary=converted_dictionary,
            feature_columns=feature_columns,
            excluded_columns=excluded_columns,
            target_column=contract.target_column,
            separator=contract.separator,
            decimal=contract.decimal,
            unit_conversions=unit_conversions,
        ),
        frame,
    )


def save_dataset_file(
    storage_root: Path,
    owner_sub: str,
    dataset_id: str,
    content: bytes,
    normalized_content: bytes | None = None,
) -> Path:
    owner_directory = storage_root / "datasets" / owner_sub / dataset_id
    owner_directory.mkdir(parents=True, exist_ok=False)
    destination = owner_directory / "source.csv"
    destination.write_bytes(content)
    if normalized_content is None:
        return destination
    normalized_destination = owner_directory / "normalized.csv"
    normalized_destination.write_bytes(normalized_content)
    return normalized_destination
