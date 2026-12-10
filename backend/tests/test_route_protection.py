"""Walk registered routes, including hidden, nested and mounted HTTP routes."""

import re
import uuid
from collections.abc import Sequence

import pytest
from fastapi import APIRouter, Depends, FastAPI, WebSocket
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient
from starlette.routing import BaseRoute, Host, Mount, Route, WebSocketRoute

from app.main import create_app
from app.modules.users.deps import require

# Routes that are public on purpose.
PUBLIC = {
    ("GET", "/health"),
    ("GET", "/health/db"),
    ("POST", "/api/v1/auth/login"),
}
DOCS = {
    (method, path)
    for path in ("/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc")
    for method in ("GET", "HEAD")
}


def registered_routes(routes: Sequence[BaseRoute], prefix: str = "") -> set[tuple[str, str]]:
    found = set()
    # FastAPI's iterator resolves included-router prefixes without using OpenAPI.
    for context in iter_route_contexts(routes):
        route = context.route
        path = prefix + context.path if hasattr(context, "path") else prefix
        if isinstance(route, Mount):
            assert route.routes, f"Mount {path} needs an explicit security review"
            found |= registered_routes(route.routes, path)
        elif isinstance(route, (Host, WebSocketRoute)):
            raise AssertionError(f"{type(route).__name__} {path} needs an explicit security review")
        else:
            assert isinstance(route, Route), f"Unknown route type: {type(route).__name__}"
            found |= {(method, path) for method in context.methods or ()}
    return found


def api_routes(app: FastAPI) -> set[tuple[str, str]]:
    return registered_routes(app.routes) - DOCS


def _concrete(path: str) -> str:
    # Fill every path parameter with a valid UUID, so routing and parameter
    # parsing cannot be the reason for a non-401 response.
    return re.sub(r"\{[^}]+\}", str(uuid.uuid4()), path)


def unprotected_routes(app: FastAPI) -> list[str]:
    """Routes outside PUBLIC that do not answer 401 without a token."""
    offenders = []
    with TestClient(app) as client:
        for method, path in sorted(api_routes(app) - PUBLIC):
            response = client.request(method, _concrete(path))
            if response.status_code != 401:
                offenders.append(f"{method} {path} -> {response.status_code}")
    return offenders


def test_every_non_public_route_requires_authentication() -> None:
    assert unprotected_routes(create_app()) == []


def test_guard_sees_the_api() -> None:
    """Fails if route discovery breaks, which would make the guard pass vacuously."""
    routes = api_routes(create_app())
    assert routes >= PUBLIC  # also catches a stale allowlist entry
    assert ("GET", "/api/v1/users") in routes
    assert len(routes - PUBLIC) >= 30


def test_guard_detects_an_unprotected_route() -> None:
    app = create_app()

    @app.get("/api/v1/oops")
    def oops() -> dict[str, str]:
        return {"status": "open"}

    assert unprotected_routes(app) == ["GET /api/v1/oops -> 200"]


def test_guard_detects_hidden_nested_and_mounted_routes() -> None:
    app = create_app()
    router = APIRouter(prefix="/hidden")

    @router.get("/oops", include_in_schema=False)
    def hidden() -> dict[str, str]:
        return {"status": "open"}

    app.include_router(router, prefix="/api/v1")
    mounted = FastAPI(openapi_url=None)

    @mounted.post("/oops", include_in_schema=False)
    def hidden_mounted() -> dict[str, str]:
        return {"status": "open"}

    app.mount("/internal", mounted)
    assert unprotected_routes(app) == [
        "GET /api/v1/hidden/oops -> 200",
        "POST /internal/oops -> 200",
    ]


def test_hidden_router_keeps_inherited_authentication() -> None:
    app = create_app()
    router = APIRouter(dependencies=[Depends(require("catalog.read"))])

    @router.get("/protected", include_in_schema=False)
    def protected() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(router, prefix="/internal")
    assert ("GET", "/internal/protected") in api_routes(app)
    assert unprotected_routes(app) == []


def test_new_websocket_routes_require_explicit_security_review() -> None:
    app = create_app()

    @app.websocket("/ws")
    async def websocket(socket: WebSocket) -> None:
        await socket.accept()

    with pytest.raises(AssertionError, match="explicit security review"):
        api_routes(app)
