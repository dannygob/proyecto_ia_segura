from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import warnings

import joblib
import pandas as pd
import psycopg
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import KFold, cross_val_predict

from app.config import get_database_url
from app.domain.jobs import JobState, can_transition
from app.ml.diagnostics import residual_diagnostic
from app.ml.metrics import regression_metrics
from app.ml.preprocessing import RANDOM_SEED, build_feature_sets, split_dataset
from app.ml.registry import (
    SUPPORTED_ALGORITHMS,
    build_model_pipeline,
    get_algorithm_meta,
)
from app.repositories.jobs import update_job_state


STORAGE_ROOT = Path("/app/storage")


def _get_job_state(job_id: str) -> JobState | None:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT state FROM training_jobs WHERE id = %s::uuid",
                (job_id,),
            )
            row = cursor.fetchone()
    return JobState(row[0]) if row else None


def train_model_job(
    job_id: str,
    owner_sub: str,
    dataset_id: str,
    algorithm: str,
    parameters: dict | None = None,
) -> dict:
    current_state = _get_job_state(job_id)
    if current_state == JobState.CANCELLED:
        return {"id": job_id, "state": JobState.CANCELLED.value}
    if current_state is not None and not can_transition(current_state, JobState.RUNNING):
        return {"id": job_id, "state": current_state.value}

    update_job_state(job_id, JobState.RUNNING)
    try:
        if algorithm not in SUPPORTED_ALGORITHMS:
            raise ValueError(f"Algoritmo no permitido: {algorithm}.")

        with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT storage_path, schema, dictionary
                    FROM datasets
                    WHERE id = %s::uuid AND owner_sub = %s
                    """,
                    (dataset_id, owner_sub),
                )
                row = cursor.fetchone()
        if row is None:
            raise ValueError("Dataset no disponible.")

        storage_path, schema, dictionary = row[0], row[1] or {}, row[2] or {}
        target_column = schema.get("target_column", "precio")
        separator = schema.get("separator", ";")
        decimal = schema.get("decimal", ",")

        frame = pd.read_csv(storage_path, sep=separator, decimal=decimal)
        if target_column not in frame.columns:
            raise ValueError(f"El dataset no contiene el objetivo '{target_column}'.")
        if len(frame) < 10:
            raise ValueError("El dataset requiere al menos 10 filas para entrenamiento y validacion.")

        development, test = split_dataset(frame)
        numeric, categorical, excluded = build_feature_sets(
            development,
            target_column=target_column,
        )
        feature_columns = [
            column
            for column in development.columns
            if column != target_column and column not in excluded
        ]
        if not feature_columns:
            raise ValueError("No hay columnas predictoras disponibles.")

        dev_features = development[feature_columns]
        dev_target = development[target_column]
        if algorithm == "log_target_ridge" and (dev_target <= -1).any():
            raise ValueError("Log-Target Ridge requiere un objetivo mayor que -1.")

        n_splits = min(5, max(2, len(development)))
        cv = KFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_SEED)
        min_fold_train_size = min(len(train_idx) for train_idx, _ in cv.split(dev_features))

        pipeline, validated_params = build_model_pipeline(
            algorithm=algorithm,
            parameters=parameters or {},
            numeric_columns=numeric,
            categorical_columns=categorical,
            min_fold_train_size=min_fold_train_size,
        )

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            cv_predicted = cross_val_predict(
                pipeline,
                dev_features,
                dev_target,
                cv=cv,
                n_jobs=1,
            )
            pipeline.fit(dev_features, dev_target)

        convergence_warnings = [
            str(warning.message)
            for warning in caught
            if issubclass(warning.category, ConvergenceWarning)
        ]
        metrics = regression_metrics(dev_target.to_numpy(), cv_predicted)
        diagnostic = residual_diagnostic(dev_target.to_numpy(), cv_predicted)
        # Keep up to 300 diagnostic points in the manifest for lightweight UI charts.
        diagnostic_summary = {
            "convention": diagnostic["convention"],
            "bias_prediction_minus_observed": diagnostic["bias_prediction_minus_observed"],
            "point_count": diagnostic["point_count"],
            "histogram": diagnostic["histogram"],
            "qq_points": diagnostic["qq_points"][:150],
            "points": diagnostic["points"][:300],
        }

        # Re-check cancellation before publishing artifact/model.
        if _get_job_state(job_id) == JobState.CANCELLED:
            return {"id": job_id, "state": JobState.CANCELLED.value}

        model_directory = STORAGE_ROOT / "models" / owner_sub / job_id
        model_directory.mkdir(parents=True, exist_ok=True)
        temporary = model_directory / "model.joblib.tmp"
        final = model_directory / "model.joblib"
        joblib.dump(pipeline, temporary)
        os.replace(temporary, final)
        digest = hashlib.sha256(final.read_bytes()).hexdigest()

        target_unit = (dictionary.get(target_column) or {}).get("unit", "EUR")
        feature_units = {}
        for column in feature_columns:
            column_metadata = dictionary.get(column)
            if isinstance(column_metadata, dict) and isinstance(column_metadata.get("unit"), str):
                feature_units[column] = column_metadata["unit"]
        meta = get_algorithm_meta(algorithm) or {"name": algorithm}
        manifest = {
            "model_id": job_id,
            "dataset_id": dataset_id,
            "owner_sub": owner_sub,
            "algorithm": algorithm,
            "algorithm_name": meta["name"],
            "parameters": validated_params,
            "seed": RANDOM_SEED,
            "feature_columns": feature_columns,
            "feature_units": feature_units,
            "numeric_columns": numeric,
            "categorical_columns": categorical,
            "excluded_columns": excluded,
            "target": target_column,
            "units": target_unit,
            "development_rows": len(development),
            "test_rows_reserved": len(test),
            "cv_folds": n_splits,
            "validation_metrics": metrics,
            "convergence_warnings": convergence_warnings,
            "diagnostics": diagnostic_summary,
            "sha256": digest,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "versions": {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "pandas": pd.__version__,
                "scikit_learn": sklearn.__version__,
            },
        }
        manifest_path = model_directory / "manifest.json"
        manifest_temp = model_directory / "manifest.json.tmp"
        manifest_temp.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(manifest_temp, manifest_path)

        with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO models (
                        id, owner_sub, experiment_id, artifact_path, manifest, state
                    )
                    VALUES (%s, %s, %s, %s, %s::jsonb, %s)
                    """,
                    (
                        job_id,
                        owner_sub,
                        None,
                        str(final),
                        json.dumps(manifest),
                        "completed",
                    ),
                )
        update_job_state(job_id, JobState.COMPLETED)
        return manifest
    except Exception as exc:
        if _get_job_state(job_id) != JobState.CANCELLED:
            update_job_state(job_id, JobState.FAILED, str(exc))
        raise
