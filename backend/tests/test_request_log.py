"""Request IDs and the per-request log line (app/core/request_log.py)."""

import json
import logging
import re
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.request_log import JsonFormatter
from app.main import create_app
from tests.conftest import PASSWORD, Login, MakeUser


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)

    def fields(self) -> list[dict[str, object]]:
        return [r.fields for r in self.records]  # type: ignore[attr-defined]

    def rendered(self) -> str:
        formatter = JsonFormatter()
        return "\n".join(formatter.format(r) for r in self.records)


@pytest.fixture
def logs() -> Iterator[Capture]:
    logger = logging.getLogger("morix.request")
    handler = Capture()
    logger.addHandler(handler)
    old_level = logger.level
    logger.setLevel(logging.INFO)
    yield handler
    logger.removeHandler(handler)
    logger.setLevel(old_level)


def test_every_response_gets_a_request_id_and_one_log_line(
    client: TestClient, logs: Capture
) -> None:
    response = client.get("/health")
    request_id = response.headers["x-request-id"]
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)

    [entry] = logs.fields()
    assert entry["request_id"] == request_id
    assert entry["method"] == "GET"
    assert entry["path"] == "/health"
    assert entry["status"] == 200
    assert isinstance(entry["duration_ms"], float)
    assert entry["user_id"] is None


def test_a_valid_incoming_request_id_is_kept(client: TestClient, logs: Capture) -> None:
    response = client.get("/health", headers={"X-Request-ID": "proxy-abc.123"})
    assert response.headers["x-request-id"] == "proxy-abc.123"
    assert logs.fields()[0]["request_id"] == "proxy-abc.123"


@pytest.mark.parametrize("bad", ["has space", "x" * 129, "semi;colon", 'quote"d'])
def test_an_unsafe_incoming_request_id_is_replaced(
    client: TestClient, logs: Capture, bad: str
) -> None:
    response = client.get("/health", headers={"X-Request-ID": bad})
    assert re.fullmatch(r"[0-9a-f]{32}", response.headers["x-request-id"])
    assert bad not in logs.rendered()


def test_errors_are_logged_with_their_status(client: TestClient, logs: Capture) -> None:
    client.get("/api/v1/users")  # no token
    assert logs.fields()[0]["status"] == 401


def test_signed_in_user_is_logged_but_secrets_and_query_strings_are_not(
    make_user: MakeUser, login: Login, logs: Capture
) -> None:
    user = make_user("logger", is_superuser=True)
    account = login(user)  # the login body holds the password
    account.client.get("/api/v1/users", params={"search": "private-term"})

    login_entry, list_entry = logs.fields()
    assert login_entry["path"] == "/api/v1/auth/login"
    assert login_entry["user_id"] is None  # not signed in yet
    assert list_entry["path"] == "/api/v1/users"
    assert list_entry["user_id"] == str(user.id)

    text = logs.rendered()
    for secret in (account.token, PASSWORD, "private-term", "Bearer"):
        assert secret not in text
    for line in text.splitlines():
        json.loads(line)  # every line is valid JSON


def test_unhandled_exceptions_are_logged_and_re_raised(logs: Capture) -> None:
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("kaboom")

    with TestClient(app) as client, pytest.raises(RuntimeError, match="kaboom"):
        client.get("/boom")

    [record] = logs.records
    assert record.levelname == "ERROR"
    assert record.fields["status"] == 500  # type: ignore[attr-defined]
    assert "RuntimeError" in logs.rendered()
