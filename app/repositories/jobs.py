import json
from uuid import uuid4

import psycopg

from app.config import get_database_url
from app.domain.jobs import JobState, can_transition


MAX_ACTIVE_JOBS_PER_USER = 3


def active_job_count(owner_sub: str) -> int:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT count(*)
                FROM training_jobs
                WHERE owner_sub = %s AND state IN ('pending', 'running')
                """,
                (owner_sub,),
            )
            return int(cursor.fetchone()[0])


def find_idempotent_job(owner_sub: str, idempotency_key: str) -> dict | None:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, request_hash, state, algorithm
                FROM training_jobs
                WHERE owner_sub = %s AND idempotency_key = %s
                """,
                (owner_sub, idempotency_key),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "request_hash": row[1],
        "state": row[2],
        "algorithm": row[3],
    }


def create_job(
    owner_sub: str,
    dataset_id: str,
    idempotency_key: str,
    request_hash: str,
    algorithm: str,
    parameters: dict,
) -> dict:
    job_id = str(uuid4())
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO training_jobs (
                    id, owner_sub, dataset_id, idempotency_key, request_hash,
                    algorithm, parameters, state
                )
                VALUES (%s, %s, %s::uuid, %s, %s, %s, %s::jsonb, %s)
                """,
                (
                    job_id,
                    owner_sub,
                    dataset_id,
                    idempotency_key,
                    request_hash,
                    algorithm,
                    json.dumps(parameters),
                    JobState.PENDING.value,
                ),
            )
    return {
        "id": job_id,
        "state": JobState.PENDING.value,
    }


def reserve_and_create_job(
    owner_sub: str,
    dataset_id: str,
    idempotency_key: str,
    request_hash: str,
    algorithm: str,
    parameters: dict,
    max_active: int = MAX_ACTIVE_JOBS_PER_USER,
) -> tuple[dict | None, bool, str | None]:
    """Atomically check idempotency, enforce active job quota, and insert job."""
    job_id = str(uuid4())
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (owner_sub,))
            cursor.execute(
                """
                SELECT id::text, request_hash, state
                FROM training_jobs
                WHERE owner_sub = %s AND idempotency_key = %s
                """,
                (owner_sub, idempotency_key),
            )
            existing = cursor.fetchone()
            if existing is not None:
                if existing[1] != request_hash:
                    return None, False, "idempotency_conflict"
                return {"id": existing[0], "state": existing[2]}, False, None

            cursor.execute(
                """
                SELECT count(*)
                FROM training_jobs
                WHERE owner_sub = %s AND state IN ('pending', 'running')
                """,
                (owner_sub,),
            )
            active_count = int(cursor.fetchone()[0])
            if active_count >= max_active:
                return None, False, "quota_exceeded"

            cursor.execute(
                """
                INSERT INTO training_jobs (
                    id, owner_sub, dataset_id, idempotency_key, request_hash,
                    algorithm, parameters, state
                )
                VALUES (%s, %s, %s::uuid, %s, %s, %s, %s::jsonb, %s)
                """,
                (
                    job_id,
                    owner_sub,
                    dataset_id,
                    idempotency_key,
                    request_hash,
                    algorithm,
                    json.dumps(parameters),
                    JobState.PENDING.value,
                ),
            )
    return {"id": job_id, "state": JobState.PENDING.value}, True, None


def get_job(owner_sub: str, job_id: str) -> dict | None:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, owner_sub, dataset_id::text, algorithm,
                       parameters, state, message, started_at, finished_at, created_at
                FROM training_jobs
                WHERE id = %s::uuid AND owner_sub = %s
                """,
                (job_id, owner_sub),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "owner_sub": row[1],
        "dataset_id": row[2],
        "algorithm": row[3],
        "parameters": row[4],
        "state": row[5],
        "message": row[6],
        "started_at": row[7].isoformat() if row[7] else None,
        "finished_at": row[8].isoformat() if row[8] else None,
        "created_at": row[9].isoformat() if row[9] else None,
    }


def list_jobs(owner_sub: str, limit: int = 50) -> list[dict]:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id::text, dataset_id::text, algorithm, parameters, state,
                       message, started_at, finished_at, created_at
                FROM training_jobs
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
            "dataset_id": row[1],
            "algorithm": row[2],
            "parameters": row[3],
            "state": row[4],
            "message": row[5],
            "started_at": row[6].isoformat() if row[6] else None,
            "finished_at": row[7].isoformat() if row[7] else None,
            "created_at": row[8].isoformat() if row[8] else None,
        }
        for row in rows
    ]


def update_job_state(
    job_id: str,
    target: JobState,
    message: str | None = None,
) -> None:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE training_jobs
                SET state = %s,
                    message = %s,
                    started_at = CASE WHEN %s = 'running' THEN COALESCE(started_at, CURRENT_TIMESTAMP) ELSE started_at END,
                    finished_at = CASE WHEN %s IN ('completed', 'failed', 'cancelled') THEN CURRENT_TIMESTAMP ELSE finished_at END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s::uuid
                """,
                (
                    target.value,
                    message,
                    target.value,
                    target.value,
                    job_id,
                ),
            )


def cancel_owned_job(owner_sub: str, job_id: str) -> bool:
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT state
                FROM training_jobs
                WHERE id = %s::uuid AND owner_sub = %s
                """,
                (job_id, owner_sub),
            )
            row = cursor.fetchone()
            if row is None:
                return False
            current = JobState(row[0])
            if not can_transition(current, JobState.CANCELLED):
                return False
            cursor.execute(
                """
                UPDATE training_jobs
                SET state = %s,
                    finished_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s::uuid AND owner_sub = %s
                """,
                (JobState.CANCELLED.value, job_id, owner_sub),
            )
    return True
