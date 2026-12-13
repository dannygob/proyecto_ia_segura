from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CsvContract:
    target_column: str
    separator: str
    decimal: str


@dataclass(frozen=True)
class DatasetImport:
    id: str
    name: str
    sha256: str
    row_count: int
    column_count: int
    columns: tuple[str, ...]
    missing_counts: dict[str, int]
    preview: tuple[dict[str, Any], ...]
    dictionary: dict[str, Any]
    feature_columns: tuple[str, ...]
    excluded_columns: tuple[str, ...]
    target_column: str = "precio"
    separator: str = ";"
    decimal: str = ","
    unit_conversions: dict[str, Any] | None = None
