import json

import psycopg

from app.config import get_database_url
from app.domain.dataset import DatasetImport


def create_dataset(owner_sub: str, storage_path: str, imported: DatasetImport) -> None:
    schema = {
        "columns": list(imported.columns),
        "missing_counts": imported.missing_counts,
        "feature_columns": list(imported.feature_columns),
        "excluded_columns": list(imported.excluded_columns),
        "target_column": imported.target_column,
        "separator": imported.separator,
        "decimal": imported.decimal,
        "unit_conversions": imported.unit_conversions or {},
    }
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO datasets (
                    id, owner_sub, name, storage_path, state, sha256,
                    dictionary, row_count, column_count, schema
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s::jsonb)
                """,
                (
                    imported.id,
                    owner_sub,
                    imported.name,
                    storage_path,
                    "ready",
                    imported.sha256,
                    json.dumps(imported.dictionary),
                    imported.row_count,
                    imported.column_count,
                    json.dumps(schema),
                ),
            )


def get_dataset(owner_sub: str, dataset_id: str) -> dict | None:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, name, sha256, row_count, column_count, dictionary, schema, created_at
                FROM datasets
                WHERE id = %s::uuid AND owner_sub = %s
                """,
                (dataset_id, owner_sub),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "name": row[1],
        "sha256": row[2],
        "row_count": row[3],
        "column_count": row[4],
        "dictionary": row[5],
        "schema": row[6],
        "unit_conversions": (row[6] or {}).get("unit_conversions", {}),
        "created_at": row[7].isoformat() if row[7] else None,
    }


def list_datasets(owner_sub: str, limit: int = 50) -> list[dict]:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, name, sha256, row_count, column_count, schema, created_at
                FROM datasets
                WHERE owner_sub = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (owner_sub, limit),
            )
            rows = cursor.fetchall()
    return [
        {
            "id": row[0],
            "name": row[1],
            "sha256": row[2],
            "row_count": row[3],
            "column_count": row[4],
            "target_column": (row[5] or {}).get("target_column", "precio"),
            "feature_columns": (row[5] or {}).get("feature_columns", []),
            "excluded_columns": (row[5] or {}).get("excluded_columns", []),
            "created_at": row[6].isoformat() if row[6] else None,
        }
        for row in rows
    ]
