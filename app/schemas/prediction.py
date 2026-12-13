from pydantic import BaseModel, ConfigDict, Field


class PredictionRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    row_id: str = Field(min_length=1, max_length=128)
    features: dict[str, float | str]


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rows: list[PredictionRow] = Field(min_length=1, max_length=1000)


class PredictionItem(BaseModel):
    row_id: str
    prediction: float
    units: str = "EUR"


class PredictionResponse(BaseModel):
    model_id: str
    version: str
    predictions: list[PredictionItem]
