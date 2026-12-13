import json
from pathlib import Path

import numpy as np
from scipy.stats import probplot


def residual_diagnostic(
    observed: np.ndarray,
    predicted: np.ndarray,
) -> dict:
    observed_array = np.asarray(observed, dtype=float)
    predicted_array = np.asarray(predicted, dtype=float)
    residuals = observed_array - predicted_array
    values = residuals.tolist()
    if len(values) < 2:
        histogram = []
    else:
        counts, edges = np.histogram(residuals, bins=20)
        histogram = [
            {"left": float(left), "right": float(right), "count": int(count)}
            for left, right, count in zip(edges[:-1], edges[1:], counts)
        ]
    if len(values) >= 2:
        theory_quantiles, observed_quantiles = probplot(residuals, dist="norm")[0]
        qq_points = [
            {
                "theoretical": float(theory),
                "observed": float(observed),
            }
            for theory, observed in zip(theory_quantiles, observed_quantiles)
        ]
    else:
        qq_points = []
    return {
        "convention": "residual = observed - predicted",
        "bias_prediction_minus_observed": float(predicted_array.mean() - observed_array.mean()),
        "point_count": len(values),
        "histogram": histogram,
        "qq_points": qq_points,
        "points": [
            {
                "observed": float(observed_value),
                "predicted": float(predicted_value),
                "residual": float(residual_value),
            }
            for observed_value, predicted_value, residual_value in zip(
                observed_array,
                predicted_array,
                residuals,
            )
        ],
    }


def write_diagnostic(path: Path, diagnostic: dict) -> None:
    path.write_text(
        json.dumps(diagnostic, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
