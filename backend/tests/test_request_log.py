"""Request IDs and the per-request log line (app/core/request_log.py)."""

import io
import json
import logging
import re
from collections.abc import AsyncIterator, Iterator

import pytest
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session, sessionmaker
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.request_log import JsonFormatter
from app.main import create_app
from app.modules.catalog.models import ProductCategory
from tests.conftest import PASSWORD, Account, Login, MakeUser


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


@pytest.mark.parametrize("bad", ["has space", "x" * 129, "semi;colon", 'quote"d', "unsafe\n"])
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


def test_exception_messages_and_database_parameters_cannot_leak_into_request_logs(
    logs: Capture,
) -> None:
    app = create_app()
    secret = "private-password-and-token"

    @app.get("/private-error")
    def error() -> None:
        raise RuntimeError(f"database parameters: {secret}")

    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/private-error").status_code == 500
    assert secret not in logs.rendered()
    assert "RuntimeError" in logs.rendered()
    assert logs.records[0].exc_info is None


def test_uvicorn_error_logger_does_not_repeat_sensitive_exception_text() -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    logger = logging.getLogger("uvicorn.error")
    logger.addHandler(handler)
    try:
        try:
            raise RuntimeError("private-password-and-token")
        except RuntimeError:
            logger.exception("Exception in ASGI application")
    finally:
        logger.removeHandler(handler)
    assert "private-password-and-token" not in stream.getvalue()
    assert "RuntimeError" in stream.getvalue()


@pytest.mark.parametrize("incoming_id", [None, "proxy-boom.123", "bad;id"])
@pytest.mark.parametrize("source", ["endpoint", "middleware"])
def test_unhandled_500_has_a_request_id_matching_its_single_log_entry(
    logs: Capture, incoming_id: str | None, source: str
) -> None:
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("kaboom")

    if source == "middleware":

        class BrokenMiddleware:
            def __init__(self, app: ASGIApp) -> None:
                self.app = app

            async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
                if scope["type"] == "http":
                    raise RuntimeError("kaboom")
                await self.app(scope, receive, send)

        app.add_middleware(BrokenMiddleware)

    headers = {"Authorization": "Bearer private-token"}
    if incoming_id is not None:
        headers["X-Request-ID"] = incoming_id
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/boom?query=private-term", headers=headers)

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert response.headers["content-type"] == "text/plain; charset=utf-8"
    [request_id] = response.headers.get_list("x-request-id")
    if incoming_id == "proxy-boom.123":
        assert request_id == incoming_id
    else:
        assert re.fullmatch(r"[0-9a-f]{32}", request_id)
    [record] = logs.records
    assert record.levelname == "ERROR"
    assert record.fields["request_id"] == request_id  # type: ignore[attr-defined]
    assert record.fields["status"] == 500  # type: ignore[attr-defined]
    assert "private-token" not in logs.rendered()
    assert "private-term" not in logs.rendered()


def test_debug_error_response_keeps_its_body_and_gets_a_request_id(logs: Capture) -> None:
    app = create_app()
    app.debug = True

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("debug kaboom")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/boom", headers={"X-Request-ID": "debug-123"})

    assert response.status_code == 500
    assert "RuntimeError: debug kaboom" in response.text
    assert response.headers.get_list("x-request-id") == ["debug-123"]
    assert logs.fields()[0]["request_id"] == "debug-123"
    assert len(logs.records) == 1


def test_custom_error_handler_keeps_body_and_headers_with_one_matching_request_id(
    logs: Capture,
) -> None:
    app = create_app()

    @app.exception_handler(Exception)
    async def custom_error(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            {"error": "custom"},
            status_code=500,
            headers={"Retry-After": "1", "X-Request-ID": "handler-id"},
        )

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("kaboom")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/boom", headers={"X-Request-ID": "custom-123"})

    assert response.status_code == 500
    assert response.json() == {"error": "custom"}
    assert response.headers["retry-after"] == "1"
    assert response.headers.get_list("x-request-id") == ["custom-123"]
    assert logs.fields()[0]["request_id"] == "custom-123"
    assert len(logs.records) == 1


def test_streaming_failure_preserves_the_started_status_and_request_id(logs: Capture) -> None:
    app = create_app()

    async def chunks() -> AsyncIterator[bytes]:
        yield b"started"
        raise RuntimeError("stream failed")

    @app.get("/stream")
    def stream() -> StreamingResponse:
        return StreamingResponse(chunks())

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/stream", headers={"X-Request-ID": "stream-123"})

    assert response.status_code == 200
    assert response.headers.get_list("x-request-id") == ["stream-123"]
    [record] = logs.records
    assert record.levelname == "ERROR"
    assert record.fields["status"] == 200  # type: ignore[attr-defined]
    assert record.fields["request_id"] == "stream-123"  # type: ignore[attr-defined]


def test_commit_failure_returns_500_with_request_id_and_rolls_back(
    admin: Account, sm: sessionmaker[Session], logs: Capture
) -> None:
    def fail_commit(session: Session) -> None:
        raise RuntimeError("commit failed")

    logs.records.clear()  # Bootstrap/login happened before the failure injection.
    event.listen(sm, "before_commit", fail_commit)
    try:
        with TestClient(
            admin.client.app,
            raise_server_exceptions=False,
            headers={"Authorization": f"Bearer {admin.token}", "X-Request-ID": "commit-123"},
        ) as client:
            response = client.post(
                "/api/v1/catalog/product-categories", json={"code": "rollback", "name": "Rollback"}
            )
    finally:
        event.remove(sm, "before_commit", fail_commit)

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert response.headers.get_list("x-request-id") == ["commit-123"]
    [entry] = logs.fields()
    assert entry["status"] == 500
    assert entry["request_id"] == "commit-123"
    assert entry["user_id"] == str(admin.user.id)
    with sm() as session:
        assert session.scalar(select(func.count()).select_from(ProductCategory)) == 0
