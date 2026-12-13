from fastapi import FastAPI

from app.main import create_app


def test_create_app_returns_configured_app() -> None:
    app = create_app()

    assert isinstance(app, FastAPI)
    assert app.title == "MorixERP"
    assert app.version == "0.6.0"


def test_create_app_returns_independent_instances() -> None:
    assert create_app() is not create_app()


def test_health_routes_registered(app: FastAPI) -> None:
    paths = set(app.openapi()["paths"])

    assert {"/health", "/health/db"} <= paths


def test_openapi_documents_both_422_payloads(app: FastAPI) -> None:
    schema = app.openapi()
    paths = schema["paths"]
    models = schema["components"]["schemas"]
    validation = paths["/api/v1/auth/login"]["post"]["responses"]["422"]
    mixed = paths["/api/v1/users"]["post"]["responses"]["422"]

    def detail(response: dict) -> dict:
        ref = response["content"]["application/json"]["schema"]["$ref"]
        return models[ref.rsplit("/", 1)[-1]]["properties"]["detail"]

    assert detail(validation)["type"] == "array"
    assert {option["type"] for option in detail(mixed)["anyOf"]} == {"array", "string"}


def test_openapi_pagination_matches_response_shapes(app: FastAPI) -> None:
    schema = app.openapi()
    for path in ("/api/v1/users", "/api/v1/audit-events"):
        operation = schema["paths"][path]["get"]
        params = {param["name"]: param["schema"] for param in operation["parameters"]}
        assert params["limit"]["default"] == 50
        assert params["limit"]["minimum"] == 1
        assert params["limit"]["maximum"] == 200
        assert params["offset"]["default"] == params["offset"]["minimum"] == 0
        ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
        page = schema["components"]["schemas"][ref.rsplit("/", 1)[-1]]["properties"]
        assert set(page) == {"items", "total", "limit", "offset"}
        assert "before pagination" in page["total"]["description"]

    operation = schema["paths"]["/api/v1/catalog/product-categories"]["get"]
    assert {param["name"] for param in operation["parameters"]} == {"include_inactive"}
    assert operation["responses"]["200"]["content"]["application/json"]["schema"]["type"] == "array"
