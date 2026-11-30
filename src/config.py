"""Environment-backed PostgreSQL configuration."""

import os
from collections.abc import Mapping

from sqlalchemy import URL, Engine, create_engine


def get_postgres_url(env: Mapping[str, str] | None = None) -> URL:
    """Build the PostgreSQL URL without exposing credentials in source code."""
    settings = os.environ if env is None else env
    required = ("POSTGRES_USER", "POSTGRES_PASSWORD")
    missing = [key for key in required if not settings.get(key)]
    if missing:
        raise ValueError(
            "Missing required PostgreSQL environment variable(s): "
            + ", ".join(missing)
        )

    try:
        port = int(settings.get("POSTGRES_PORT", "5432"))
    except ValueError as exc:
        raise ValueError("POSTGRES_PORT must be an integer.") from exc
    if not 1 <= port <= 65535:
        raise ValueError("POSTGRES_PORT must be between 1 and 65535.")

    return URL.create(
        drivername="postgresql+psycopg2",
        username=settings["POSTGRES_USER"],
        password=settings["POSTGRES_PASSWORD"],
        host=settings.get("POSTGRES_HOST", "localhost"),
        port=port,
        database=settings.get("POSTGRES_DB", "customer_behavior"),
    )


def create_postgres_engine(env: Mapping[str, str] | None = None) -> Engine:
    """Create a lazy SQLAlchemy engine; this does not connect until used."""
    return create_engine(get_postgres_url(env), pool_pre_ping=True)
