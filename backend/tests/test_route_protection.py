"""Every API route must reject requests without a token, except an explicit allowlist.

This runs against the real application, so a new module cannot ship an
unprotected route by mistake. Routes are taken from the OpenAPI schema, the
public list of routes (FastAPI nests included routers, so `app.routes` alone
does not show them). A route hidden with `include_in_schema=False` is not
checked; do not hide API routes.
"""

import re
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app

# Routes that are public on purpose.
PUBLIC = {
    ("GET", "/health"),
    ("GET", "/health/db"),
    ("POST", "/api/v1/auth/login"),
}


def api_routes(app: FastAPI) -> set[tuple[str, str]]:
    return {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }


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
