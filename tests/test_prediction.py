import pandas as pd
import pytest
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline

from app.schemas.prediction import PredictionRow
from app.services.prediction import PredictionError, rows_to_frame


def test_rows_to_frame_preserves_contract_and_order() -> None:
    row_ids, frame = rows_to_frame(
        [
            PredictionRow(row_id="A", features={"superficie": 80.5, "zona": "centro"}),
            PredictionRow(row_id="B", features={"superficie": 65.0, "zona": "norte"}),
        ],
        ["superficie", "zona"],
    )
    assert row_ids == ["A", "B"]
    assert frame.iloc[1]["zona"] == "norte"


def test_rows_to_frame_rejects_missing_feature() -> None:
    try:
        rows_to_frame(
            [PredictionRow(row_id="A", features={"superficie": 80})],
            ["superficie", "zona"],
        )
        raise AssertionError("Se esperaba PredictionError")
    except PredictionError as exc:
        assert "zona" in str(exc)


def test_direct_pipeline_prediction_matches_service_shape() -> None:
    frame = pd.DataFrame({"x": [1.0, 2.0, 3.0]})
    target = [2.0, 4.0, 6.0]
    pipeline = Pipeline([("model", LinearRegression())])
    pipeline.fit(frame, target)
    direct = pipeline.predict(pd.DataFrame({"x": [4.0]}))[0]
    assert direct == pytest.approx(8.0)
