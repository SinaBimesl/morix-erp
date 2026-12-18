"""Independent route/permission matrix; exercise real auth and PostgreSQL RBAC.

Unknown UUIDs and absent bodies keep these probes free of business mutations.
Allowed probes reach validation/lookup; workflow tests prove successful writes.
"""

import re

import pytest
from fastapi import FastAPI

from app.modules.users.permissions import PERMISSIONS
from tests.conftest import Login, MakeUser
from tests.integration.conftest import API, CATALOG
from tests.test_route_protection import PUBLIC, api_routes

ROUTE_PERMISSIONS: dict[tuple[str, str], str] = {}


def _routes(permission: str, method: str, *paths: str) -> None:
    for path in paths:
        ROUTE_PERMISSIONS[method, f"{API}{path}"] = permission


_routes("users.read", "GET", "/users", "/users/{user_id}")
_routes(
    "users.manage", "POST", "/users", "/users/{user_id}/reset-password", "/users/{user_id}/unlock"
)
_routes("users.manage", "PATCH", "/users/{user_id}")
_routes("users.assign_roles", "PUT", "/users/{user_id}/roles")
_routes("roles.read", "GET", "/permissions", "/roles", "/roles/{role_id}")
_routes("roles.manage", "POST", "/roles")
_routes("roles.manage", "PATCH", "/roles/{role_id}")
_routes("roles.manage", "DELETE", "/roles/{role_id}")
for resource, key in (("departments", "department_id"), ("teams", "team_id")):
    _routes("org.read", "GET", f"/{resource}", f"/{resource}/{{{key}}}")
    _routes("org.manage", "POST", f"/{resource}")
    _routes("org.manage", "PATCH", f"/{resource}/{{{key}}}")
    _routes("org.manage", "DELETE", f"/{resource}/{{{key}}}")
_routes("org.manage", "PUT", "/teams/{team_id}/members/{user_id}")
_routes("org.manage", "DELETE", "/teams/{team_id}/members/{user_id}")
_routes("audit.read", "GET", "/audit-events")
for resource in (
    "product-categories",
    "repair-item-types",
    "repair-services",
    "equipment-types",
    "maintenance-tasks",
    "supplies",
    "contact-channels",
    "warranty-categories",
):
    _routes("catalog.read", "GET", f"/catalog/{resource}", f"/catalog/{resource}/{{row_id}}")
    _routes("catalog.manage", "POST", f"/catalog/{resource}")
    _routes("catalog.manage", "PATCH", f"/catalog/{resource}/{{row_id}}")
    _routes("catalog.manage", "DELETE", f"/catalog/{resource}/{{row_id}}")
_routes("catalog.manage", "PUT", "/catalog/repair-services/{service_id}/item-types")

_routes("customers.read", "GET", "/customers", "/customers/{customer_id}")
_routes("customers.manage", "POST", "/customers")
_routes("customers.manage", "PATCH", "/customers/{customer_id}")

_routes(
    "repairs.read",
    "GET",
    "/repair-orders",
    "/repair-orders/{order_id}",
    "/repair-orders/{order_id}/history",
)
_routes("repairs.manage", "POST", "/repair-orders")
_routes("repairs.manage", "PATCH", "/repair-orders/{order_id}")

_routes(
    "maintenance.read",
    "GET",
    "/equipment",
    "/equipment/{equipment_id}",
    "/equipment/{equipment_id}/maintenance",
    "/equipment/{equipment_id}/maintenance-schedules",
    "/equipment/maintenance-due",
)
_routes(
    "maintenance.manage",
    "POST",
    "/equipment",
    "/equipment/{equipment_id}/maintenance",
    "/equipment/{equipment_id}/maintenance-schedules",
)
_routes(
    "maintenance.manage",
    "PATCH",
    "/equipment/{equipment_id}",
    "/equipment/{equipment_id}/maintenance-schedules/{schedule_id}",
)

_routes(
    "inventory.read",
    "GET",
    "/inventory/items",
    "/inventory/items/{item_id}",
    "/inventory/items/{item_id}/movements",
)
_routes("inventory.manage", "PATCH", "/inventory/items/{item_id}")
_routes("warranty.review", "PATCH", "/warranty-claims/{claim_id}/archive")
_routes("inventory.manage", "POST", "/inventory/items", "/inventory/items/{item_id}/movements")

_routes(
    "purchasing.read",
    "GET",
    "/purchase-requests",
    "/purchase-requests/{request_id}",
    "/purchase-orders",
    "/purchase-orders/{order_id}",
)
_routes(
    "purchasing.manage",
    "POST",
    "/purchase-requests",
    "/purchase-requests/{request_id}/cancel",
    "/purchase-requests/{request_id}/order",
)
_routes("purchasing.manage", "PATCH", "/purchase-orders/{order_id}")

_routes("production.read", "GET", "/production-orders", "/production-orders/{order_id}")
_routes("production.manage", "POST", "/production-orders")
_routes("production.manage", "PATCH", "/production-orders/{order_id}")

_routes("sales.read", "GET", "/sales-orders", "/sales-orders/{order_id}")
_routes("sales.manage", "POST", "/sales-orders")
_routes("sales.manage", "PATCH", "/sales-orders/{order_id}")

_routes("warranty.read", "GET", "/warranty-inquiries", "/warranty-inquiries/{inquiry_id}")
_routes("warranty.manage", "POST", "/warranty-inquiries")
_routes("warranty.manage", "PATCH", "/warranty-inquiries/{inquiry_id}")
_routes("warranty.read", "GET", "/warranty-claims", "/warranty-claims/{claim_id}")
_routes("warranty.manage", "POST", "/warranty-claims")
_routes("warranty.review", "PATCH", "/warranty-claims/{claim_id}")
_routes("warranty.read", "GET", "/warranty-coverages", "/warranty-coverages/{coverage_id}")
_routes("warranty.configure", "POST", "/warranty-coverages")
_routes("warranty.configure", "PATCH", "/warranty-coverages/{coverage_id}")
_routes("finance.read", "GET", "/finance/records/conversion")

_routes(
    "finance.read",
    "GET",
    "/finance/records",
    "/finance/records/{record_id}",
    "/finance/records/{record_id}/payments",
)
_routes(
    "finance.manage",
    "POST",
    "/finance/records",
    "/finance/records/{record_id}/payments",
    "/finance/records/{record_id}/payments/{payment_id}/reversals",
)
_routes(
    "finance.manage", "PATCH", "/finance/records/{record_id}", "/finance/records/{record_id}/status"
)

for prefix, context in (("repair-orders", "repairs"), ("production-orders", "production")):
    _routes(
        f"{context}.read",
        "GET",
        f"/{prefix}/{{order_id}}/assignees",
        f"/{prefix}/{{order_id}}/worklog",
    )
    _routes(f"{context}.manage", "PUT", f"/{prefix}/{{order_id}}/assignees")
    _routes(f"{context}.manage", "POST", f"/{prefix}/{{order_id}}/worklog")
    _routes("workshop.costs_read", "GET", f"/{prefix}/{{order_id}}/costs")
    _routes("workshop.costs_manage", "POST", f"/{prefix}/{{order_id}}/costs")
_routes("production.read", "GET", "/production-orders/{order_id}/history")
_routes("documents.read", "GET", "/invoice-templates", "/invoice-templates/{template_id}")
_routes("documents.manage", "POST", "/invoice-templates")
_routes("documents.manage", "PATCH", "/invoice-templates/{template_id}")
_routes("finance.read", "GET", "/finance/records/{record_id}/presentation")
_routes("finance.manage", "PUT", "/finance/records/{record_id}/presentation")
_routes("tasks.read", "GET", "/tasks", "/tasks/{task_id}", "/tasks/{task_id}/notes")
_routes("tasks.manage", "POST", "/tasks", "/tasks/{task_id}/notes")
_routes("tasks.manage", "PATCH", "/tasks/{task_id}")
_routes("tasks.oversee", "GET", "/tasks/oversight")
_routes("reports.read", "GET", "/reports/workload")

PASSWORD_PROTECTED = {("GET", f"{API}/users/directory")}

AUTHENTICATED = {
    ("GET", f"{API}/auth/me"),
    ("PATCH", f"{API}/auth/me"),
    ("POST", f"{API}/auth/logout"),
    ("POST", f"{API}/auth/change-password"),
}


def test_matrix_covers_every_documented_operation(app: FastAPI) -> None:
    schema = app.openapi()
    operations = {
        (method.upper(), path): operation
        for path, methods in schema["paths"].items()
        for method, operation in methods.items()
    }
    assert (
        set(operations)
        == api_routes(app)
        == set(ROUTE_PERMISSIONS) | PUBLIC | AUTHENTICATED | PASSWORD_PROTECTED
    )
    assert set(ROUTE_PERMISSIONS.values()) == set(PERMISSIONS)
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"

    for route, operation in operations.items():
        assert operation["summary"] and operation["description"] and operation["tags"], route
        responses = operation["responses"]
        success = next(value for code, value in responses.items() if code.startswith("2"))
        if "204" in responses:
            assert "content" not in success, route
        else:
            assert success["content"]["application/json"]["schema"], route
        if route in PUBLIC:
            assert not operation.get("security"), route
        else:
            assert operation["security"] == [{"HTTPBearer": []}], route
            assert "WWW-Authenticate" in responses["401"]["headers"], route
        if route in ROUTE_PERMISSIONS:
            assert f"`{ROUTE_PERMISSIONS[route]}`" in responses["403"]["description"], route
        elif route not in PASSWORD_PROTECTED:
            assert "403" not in responses, route


@pytest.mark.parametrize("permission", [None, *sorted(PERMISSIONS), "superuser"])
def test_each_permission_is_independent_across_all_modules(
    permission: str | None, make_user: MakeUser, login: Login
) -> None:
    account = login(
        make_user(
            permissions=(permission,) if permission and permission != "superuser" else (),
            is_superuser=permission == "superuser",
        )
    )
    for (method, path), needed in sorted(ROUTE_PERMISSIONS.items()):
        url = re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)
        response = account.client.request(method, url)
        if permission in (needed, "superuser"):
            assert response.status_code in (200, 404, 422), (method, path, response.text)
        else:
            assert response.status_code == 403, (method, path, response.text)
            assert response.json() == {"detail": f"missing permission: {needed}"}


def test_password_change_gate_covers_every_permission_route(
    make_user: MakeUser, login: Login
) -> None:
    account = login(make_user(is_superuser=True, must_change_password=True))
    assert account.client.get(f"{API}/auth/me").status_code == 200
    for method, path in sorted(set(ROUTE_PERMISSIONS) | PASSWORD_PROTECTED):
        url = re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)
        response = account.client.request(method, url)
        assert response.status_code == 403, (method, path, response.text)
        assert response.json() == {"detail": "password change required"}

    assert account.client.get(f"{CATALOG}/product-categories").status_code == 403
