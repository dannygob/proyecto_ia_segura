import psycopg
import redis
from fastapi import Request

from app.config import get_database_url, get_redis_url
from app.security.principal import get_authenticated_principal


def check_postgres() -> bool:
    try:
        with psycopg.connect(get_database_url(), connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        return True
    except psycopg.Error:
        return False


def check_redis() -> bool:
    try:
        client = redis.Redis.from_url(get_redis_url(), socket_timeout=2)
        return bool(client.ping())
    except redis.RedisError:
        return False


def get_owner_sub(
    request: Request,
) -> str:
    return get_authenticated_principal(request).sub

