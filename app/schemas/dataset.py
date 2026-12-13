from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DatasetResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    sha256: str
    row_count: int
    column_count: int
    columns: tuple[str, ...]
    missing_counts: dict[str, int]
    preview: tuple[dict[str, Any], ...]
    dictionary: dict[str, Any]
    feature_columns: tuple[str, ...] = ()
    excluded_columns: tuple[str, ...] = ()
    unit_conversions: dict[str, dict[str, Any]] = Field(default_factory=dict)


class ImportErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detail: str
    field: str | None = Field(default=None)
