import numpy as np

from app.ml.metrics import regression_metrics


def test_perfect_correlation_but_bad_calibration_manual_example() -> None:
    metrics = regression_metrics(
        np.array([10.0, 20.0, 30.0]),
        np.array([20.0, 30.0, 40.0]),
    )
    assert metrics["mae"] == 10.0
    assert metrics["rmse"] == 10.0
    assert metrics["bias"] == 10.0
    assert metrics["r2"] == -0.5
    assert metrics["pearson"] == 1.0


def test_constant_target_returns_r2_warning() -> None:
    metrics = regression_metrics(
        np.array([10.0, 10.0, 10.0]),
        np.array([9.0, 10.0, 11.0]),
    )
    assert metrics["r2"] is None
    assert any("R2" in warning for warning in metrics["warnings"])


def test_single_observation_returns_explicit_metric_warnings() -> None:
    metrics = regression_metrics(
        np.array([10.0]),
        np.array([10.0]),
    )
    assert metrics["r2"] is None
    assert metrics["pearson"] is None
    assert metrics["warnings"]
