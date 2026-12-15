"""Editable starter grants for the four V1 staff audiences."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import audit
from app.core.locks import transaction_lock
from app.modules.users.models import Role, RolePermission
from app.modules.users.permissions import PERMISSIONS

DEFAULT_ROLES = {
    "workshop-manager": (
        "Workshop manager",
        (
            "catalog.read",
            "catalog.manage",
            "customers.read",
            "customers.manage",
            "repairs.read",
            "repairs.manage",
            "maintenance.read",
            "maintenance.manage",
            "inventory.read",
            "inventory.manage",
            "purchasing.read",
            "purchasing.manage",
            "production.read",
            "production.manage",
            "sales.read",
            "sales.manage",
            "warranty.read",
            "warranty.manage",
            "warranty.review",
            "warranty.configure",
            "reports.read",
        ),
    ),
    "technician": (
        "Technician",
        (
            "catalog.read",
            "customers.read",
            "repairs.read",
            "repairs.manage",
            "maintenance.read",
            "maintenance.manage",
            "production.read",
            "production.manage",
            "inventory.read",
        ),
    ),
    "sales": (
        "Sales",
        (
            "catalog.read",
            "customers.read",
            "customers.manage",
            "sales.read",
            "sales.manage",
            "warranty.read",
            "warranty.manage",
        ),
    ),
    "accounting": ("Accounting", ("customers.read", "finance.read", "finance.manage")),
}


def seed_roles(session: Session) -> list[str]:
    """Fill absent role codes without modifying grants or assignments in existing roles."""
    unknown = {
        grant for _, grants in DEFAULT_ROLES.values() for grant in grants
    } - PERMISSIONS.keys()
    if unknown:
        raise ValueError(f"unregistered default grants: {', '.join(sorted(unknown))}")
    transaction_lock(session, "users.security")
    existing = set(session.scalars(select(Role.code)))
    created = []
    for code, (name, grants) in DEFAULT_ROLES.items():
        if code in existing:
            continue
        role = Role(
            code=code,
            name=name,
            permission_rows=[RolePermission(permission=grant) for grant in grants],
        )
        session.add(role)
        session.flush()
        audit.record(
            session,
            "role.created",
            entity_type="role",
            entity_id=role.id,
            details={"code": code, "permissions": role.permissions, "via": "seed-roles"},
        )
        created.append(code)
    return created
