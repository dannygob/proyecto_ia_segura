import numpy as np
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


def regression_metrics(
    observed: np.ndarray,
    predicted: np.ndarray,
) -> dict[str, float]:
    observed_array = np.asarray(observed, dtype=float)
    predicted_array = np.asarray(predicted, dtype=float)
    if observed_array.size == 0:
        return {
            "warnings": ["El conjunto evaluado esta vacio."],
            "mae": None,
            "mse": None,
            "rmse": None,
            "r2": None,
            "bias": None,
            "pearson": None,
        }
    if observed_array.size != predicted_array.size:
        raise ValueError("observed y predicted deben tener la misma longitud.")

    residual = predicted_array - observed_array
    warnings: list[str] = []
    mae = float(mean_absolute_error(observed_array, predicted_array))
    mse = mean_squared_error(observed, predicted)
    rmse = float(mse**0.5)

    if observed_array.size < 2:
        r2 = None
        pearson = None
        warnings.append("R2 y Pearson no son utiles con una sola observacion.")
    else:
        tss = float(np.square(observed_array - observed_array.mean()).sum())
        rss = float(np.square(observed_array - predicted_array).sum())
        if tss == 0:
            r2 = None
            warnings.append("R2 no esta definido para un objetivo constante.")
        else:
            r2 = float(1 - rss / tss)
        if float(observed_array.std()) == 0 or float(predicted_array.std()) == 0:
            pearson = None
            warnings.append("Pearson no esta definido si una serie es constante.")
        else:
            pearson = float(np.corrcoef(observed_array, predicted_array)[0, 1])

    return {
        "mae": mae,
        "mse": float(mse),
        "rmse": rmse,
        "r2": r2,
        "bias": float(residual.mean()),
        "pearson": pearson,
        "warnings": warnings,
    }
