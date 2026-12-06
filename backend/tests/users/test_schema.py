from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect, select, text
from sqlalchemy.exc import StatementError
from sqlalchemy.orm import Session

from app.core.audit import AuditEvent
from app.core.db import Base
from tests.database import migrated_engine, run_alembic


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = migrated_engine()
    yield engine
    engine.dispose()


def test_migrations_match_models(engine: Engine) -> None:
    """Fails when a model changes without a matching migration."""
    with engine.connect() as connection:
        diff = compare_metadata(
            MigrationContext.configure(connection, opts={"compare_type": True}), Base.metadata
        )
    assert diff == []


def test_downgrade_removes_all_tables_and_upgrade_restores_them(engine: Engine) -> None:
    tables = set(inspect(engine).get_table_names())
    run_alembic(engine, "downgrade", "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    run_alembic(engine, "upgrade", "head")
    assert set(inspect(engine).get_table_names()) == tables


def test_timestamps_are_utc_aware(engine: Engine) -> None:
    plus_two = timezone(timedelta(hours=2))
    with Session(engine) as session, session.begin():
        session.add(AuditEvent(action="t", occurred_at=datetime(2026, 1, 1, 12, tzinfo=plus_two)))
    with Session(engine) as session:
        stored = session.scalars(select(AuditEvent.occurred_at)).one()
    assert stored == datetime(2026, 1, 1, 10, tzinfo=UTC)
    assert stored.tzinfo is not None

    with pytest.raises(StatementError, match="naive datetime"), Session(engine) as session:
        session.add(AuditEvent(action="t", occurred_at=datetime(2026, 1, 1)))
        session.flush()


def test_timestamps_are_returned_in_utc_whatever_the_server_time_zone(engine: Engine) -> None:
    """Regression: PostgreSQL returned timestamps in the server's time zone
    (e.g. +03:30), so API responses were not UTC. Instants compare equal across
    offsets, so the offset itself is checked."""
    with Session(engine) as session, session.begin():
        session.add(AuditEvent(action="t", occurred_at=datetime(2026, 1, 1, 10, tzinfo=UTC)))
    with Session(engine) as session:
        if engine.dialect.name == "postgresql":
            session.execute(text("SET TIME ZONE 'Asia/Tehran'"))
        stored = session.scalars(select(AuditEvent.occurred_at)).one()
    assert stored.utcoffset() == timedelta(0)
    assert stored == datetime(2026, 1, 1, 10, tzinfo=UTC)
