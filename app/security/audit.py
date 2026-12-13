from uuid import uuid4

import psycopg

from app.config import get_database_url


def record_audit(
    actor_sub: str,
    action: str,
    resource_type: str,
    resource_id: str | None,
    outcome: str,
) -> None:
    forbidden = ("password", "token", "totp", "secret")
    if any(marker in action.lower() for marker in forbidden):
        raise ValueError("Accion no segura para auditoria.")
    with psycopg.connect(get_database_url(), connect_timeout=3) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO audit_events (
                    id, actor_sub, action, resource_type, resource_id, outcome
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    str(uuid4()),
                    actor_sub,
                    action,
                    resource_type,
                    resource_id,
                    outcome,
                ),
            )
