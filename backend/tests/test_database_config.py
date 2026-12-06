"""Reject missing or unsafe test targets before connecting or resetting data."""

from collections.abc import Callable
from unittest.mock import Mock

import pytest
from sqlalchemy import Engine

from tests.database import clean_engine, empty_engine, postgres_url


@pytest.mark.parametrize("builder", [empty_engine, clean_engine])
@pytest.mark.parametrize(
    ("url", "message"),
    [
        (None, "require TEST_DATABASE_URL"),
        ("", "require TEST_DATABASE_URL"),
        ("not a URL", "valid PostgreSQL URL"),
        ("sqlite://", "postgresql\\+psycopg driver"),
        ("mysql://user:secret@localhost/merp_test", "postgresql\\+psycopg driver"),
        ("postgresql+psycopg://user:secret@localhost/merp", "ending in _test"),
        ("postgresql+psycopg://user:secret@localhost", "ending in _test"),
    ],
)
def test_invalid_database_targets_are_rejected_before_connection(
    monkeypatch: pytest.MonkeyPatch,
    builder: Callable[[], Engine],
    url: str | None,
    message: str,
) -> None:
    connect = Mock(side_effect=AssertionError("unsafe target reached create_engine"))
    monkeypatch.setattr("tests.database.create_engine", connect)
    if url is None:
        monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("TEST_DATABASE_URL", url)

    with pytest.raises(pytest.UsageError, match=message) as error:
        builder()
    assert "secret" not in str(error.value)
    connect.assert_not_called()


def test_explicit_postgresql_test_target_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    # Application POSTGRES_* values must never become the destructive test target.
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    with pytest.raises(pytest.UsageError, match="require TEST_DATABASE_URL"):
        postgres_url()

    url = "postgresql+psycopg://user:secret@localhost:55432/merp_test"
    monkeypatch.setenv("TEST_DATABASE_URL", url)
    assert postgres_url() == url
