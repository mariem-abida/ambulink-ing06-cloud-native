"""A small synchronous PostgreSQL pool and one transaction per request."""

import os
from collections.abc import Generator

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def database_url() -> str | URL:
    if configured := os.getenv("DATABASE_URL"):
        if not configured.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must use postgresql+psycopg")
        return configured
    password = os.environ["DB_PASSWORD"]
    if password == "replace-with-local-random-password":
        raise ValueError("Configure a local password with scripts/configure.ps1")
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER", "ambulink"),
        password=password,
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "ambulink"),
    )


engine = create_engine(
    database_url(),
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    pool_timeout=5,
    connect_args={"connect_timeout": 3, "options": "-c statement_timeout=5000"},
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Generator[Session]:
    with SessionLocal() as session:
        yield session
