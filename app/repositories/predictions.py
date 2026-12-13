import psycopg

from app.config import get_database_url


def get_registered_model(owner_sub: str, model_id: str) -> dict | None:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, artifact_path, manifest, state
                FROM models
                WHERE id = %s::uuid AND owner_sub = %s
                """,
                (model_id, owner_sub),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "artifact_path": row[1],
        "manifest": row[2],
        "state": row[3],
    }


def list_registered_models(owner_sub: str, limit: int = 50) -> list[dict]:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, manifest, state, created_at
                FROM models
                WHERE owner_sub = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (owner_sub, limit),
            )
            rows = cursor.fetchall()
    models: list[dict] = []
    for row in rows:
        manifest = row[1] or {}
        models.append(
            {
                "id": row[0],
                "state": row[2],
                "created_at": row[3].isoformat() if row[3] else manifest.get("created_at"),
                "dataset_id": manifest.get("dataset_id"),
                "algorithm": manifest.get("algorithm"),
                "algorithm_name": manifest.get("algorithm_name"),
                "parameters": manifest.get("parameters", {}),
                "feature_columns": manifest.get("feature_columns", []),
                "feature_units": manifest.get("feature_units", {}),
                "target": manifest.get("target", "precio"),
                "units": manifest.get("units", "EUR"),
                "development_rows": manifest.get("development_rows"),
                "test_rows_reserved": manifest.get("test_rows_reserved"),
                "validation_metrics": manifest.get("validation_metrics", {}),
                "convergence_warnings": manifest.get("convergence_warnings", []),
                "diagnostics": manifest.get("diagnostics", {}),
                "sha256": manifest.get("sha256"),
            }
        )
    return models
