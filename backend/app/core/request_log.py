"""Request IDs and one structured (JSON) log line per request.

Logged fields are fixed: request id, method, path (without the query string),
status, duration and the signed-in user's id. Headers, bodies and query strings
are never logged, so tokens and passwords cannot leak into logs.
"""

import json
import logging
import re
import sys
import time
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

LOGGER_NAME = "morix"
log = logging.getLogger(f"{LOGGER_NAME}.request")

REQUEST_ID_HEADER = "x-request-id"
# Accept a caller's id only if it is short and plain, so it is safe to log and echo.
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


class SafeServerErrorFilter(logging.Filter):
    """Uvicorn also logs re-raised ASGI exceptions; redact that second trace."""

    def filter(self, record: logging.LogRecord) -> bool:
        if record.exc_info:
            kind = record.exc_info[0]
            record.msg = "ASGI error (%s); see request log for request ID"
            record.args = (kind.__name__ if kind else "Exception",)
            record.exc_info = None
            record.exc_text = None
        return True


class JsonFormatter(logging.Formatter):
    """One JSON object per line; `extra={"fields": {...}}` adds fields."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str, ensure_ascii=False)


def configure_logging() -> None:
    """Send the app's logs to stderr as JSON. Safe to call more than once."""
    logger = logging.getLogger(LOGGER_NAME)
    server_errors = logging.getLogger("uvicorn.error")
    if not any(isinstance(f, SafeServerErrorFilter) for f in server_errors.filters):
        server_errors.addFilter(SafeServerErrorFilter())
    if any(getattr(h, "_morix", False) for h in logger.handlers):
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    handler._morix = True  # type: ignore[attr-defined]
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def _request_id(scope: Scope) -> str:
    for name, value in scope.get("headers", []):
        if name == REQUEST_ID_HEADER.encode():
            candidate = value.decode("latin-1")
            if _VALID_REQUEST_ID.fullmatch(candidate):
                return candidate
            break
    return uuid.uuid4().hex


class RequestLogMiddleware:
    """Pure ASGI logging outside the framework's server-error middleware.

    Observe generated error responses too, without buffering streaming bodies.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = _request_id(scope)
        # Shared with `request.state`; the auth dependency adds `user_id`.
        state = scope.setdefault("state", {})
        state["request_id"] = request_id
        started = time.perf_counter()
        status = 500  # until a response starts; an error before that becomes a 500

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                # One canonical ID, even when a response handler supplies its own.
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != REQUEST_ID_HEADER.encode()
                ]
                headers.append((REQUEST_ID_HEADER.encode(), request_id.encode()))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            # If the response had already started, its status is what the client got.
            self._log(scope, state, status=status, started=started, error=type(exc).__name__)
            raise
        self._log(scope, state, status=status, started=started)

    @staticmethod
    def _log(
        scope: Scope,
        state: dict[str, Any],
        *,
        status: int,
        started: float,
        error: str | None = None,
    ) -> None:
        fields = {
            "request_id": state["request_id"],
            "method": scope["method"],
            "path": scope["path"],
            "status": status,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            "user_id": str(state["user_id"]) if state.get("user_id") else None,
        }
        if error:
            # Exception text/tracebacks can contain passwords, tokens or SQL parameters.
            fields["exception_type"] = error
            log.error("request failed", extra={"fields": fields})
        else:
            log.info("request", extra={"fields": fields})
