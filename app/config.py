import os


def get_database_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://ia_app:replace-with-a-local-secret@db:5432/ia_secure",
    )


def get_redis_url() -> str:
    return os.getenv("REDIS_URL", "redis://redis:6379/0")

