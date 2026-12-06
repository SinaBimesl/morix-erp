"""Test databases built by running the real migrations.

SQLite in memory by default, so the suite needs no external database. Set
`TEST_DATABASE_URL` to a PostgreSQL database to run the same tests on real
PostgreSQL, for example:

    TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest

Never point it at a database whose data you want to keep: it is wiped.

- `migrated_engine()` builds a fresh schema by running every migration. Tests
  of migrations themselves use it.
- `clean_engine()` (the `sm` fixture) gives an empty schema at head. On
  PostgreSQL it migrates once and then empties the tables before each test,
  which is much faster than migrating per test.
"""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.pool import StaticPool

import app.main  # noqa: F401  (registers every module's models in Base.metadata)
from app.core.db import Base

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def postgres_url() -> str | None:
    return os.environ.get("TEST_DATABASE_URL") or None


def requires_postgres() -> pytest.MarkDecorator:
    return pytest.mark.skipif(postgres_url() is None, reason="needs TEST_DATABASE_URL")


def empty_engine() -> Engine:
    """A database with no tables: wiped PostgreSQL, or fresh in-memory SQLite."""
    url = postgres_url()
    if url is not None:
        engine = create_engine(url)
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
        return engine
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    return engine


def run_alembic(engine: Engine, action: str, revision: str) -> None:
    config = Config(str(ALEMBIC_INI))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        getattr(command, action)(config, revision)


def migrated_engine() -> Engine:
    """A database whose schema was built by the real migrations, at head."""
    engine = empty_engine()
    run_alembic(engine, "upgrade", "head")
    return engine


def _at_head(engine: Engine) -> bool:
    head = ScriptDirectory.from_config(Config(str(ALEMBIC_INI))).get_current_head()
    with engine.connect() as connection:
        exists = connection.execute(text("SELECT to_regclass('public.alembic_version')")).scalar()
        if exists is None:
            return False
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == head


def clean_engine() -> Engine:
    """An empty database at head: fresh SQLite, or emptied PostgreSQL tables."""
    url = postgres_url()
    if url is None:
        return migrated_engine()
    engine = create_engine(url)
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
