"""Test databases built by running the real migrations.

Database-backed tests require `TEST_DATABASE_URL` pointing at a disposable
PostgreSQL database whose name ends in `_test`, for example:

    TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest

Never point it at a database whose data you want to keep: it is wiped.

- `migrated_engine()` builds a fresh schema by running every migration. Tests
  of migrations themselves use it.
- `clean_engine()` (the `sm` fixture) gives an empty schema at head. It
  migrates once and then empties the tables before each test,
  which is much faster than migrating per test.
"""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.exc import ArgumentError

import app.main  # noqa: F401  (registers every module's models in Base.metadata)
from app.core.db import Base

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def postgres_url() -> str:
    """Validate the explicit disposable target before any database connection.

    Never fall back to application settings. The name check catches common
    accidental targets; the caller must still provision a disposable database.
    """
    raw = os.environ.get("TEST_DATABASE_URL")
    if not raw:
        raise pytest.UsageError(
            "Database tests require TEST_DATABASE_URL; use the isolated compose.test.yaml "
            "stack or a disposable PostgreSQL database ending in _test."
        )
    try:
        url = make_url(raw)
    except (ArgumentError, ValueError):
        raise pytest.UsageError("TEST_DATABASE_URL must be a valid PostgreSQL URL.") from None
    if url.drivername != "postgresql+psycopg":
        raise pytest.UsageError("TEST_DATABASE_URL must use the postgresql+psycopg driver.")
    if not url.database or not url.database.endswith("_test"):
        raise pytest.UsageError(
            "TEST_DATABASE_URL must name a disposable database ending in _test."
        )
    return raw


def empty_engine() -> Engine:
    """A disposable PostgreSQL database with its public schema reset."""
    engine = create_engine(postgres_url())
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
    except Exception:
        engine.dispose()
        raise
    return engine


def run_alembic(engine: Engine, action: str, revision: str) -> None:
    config = Config(str(ALEMBIC_INI))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        getattr(command, action)(config, revision)


def migrated_engine() -> Engine:
    """A database whose schema was built by the real migrations, at head."""
    engine = empty_engine()
    try:
        run_alembic(engine, "upgrade", "head")
    except Exception:
        engine.dispose()
        raise
    return engine


def _at_head(engine: Engine) -> bool:
    head = ScriptDirectory.from_config(Config(str(ALEMBIC_INI))).get_current_head()
    with engine.connect() as connection:
        exists = connection.execute(text("SELECT to_regclass('public.alembic_version')")).scalar()
        if exists is None:
            return False
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == head


def clean_engine() -> Engine:
    """An empty PostgreSQL database at head, with tables cleaned between tests."""
    engine = create_engine(postgres_url())
    if not _at_head(engine):
        engine.dispose()
        return migrated_engine()
    # DELETE, children before parents: TRUNCATE recreates each table's files
    # and takes seconds; deleting the few rows a test leaves takes milliseconds.
    # The drift test keeps the models and the migrated tables identical.
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())
    return engine
