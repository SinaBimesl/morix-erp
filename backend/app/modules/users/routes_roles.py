import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select

from app.core import audit
from app.core.crud import changes, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict
from app.core.openapi import error_response, unprocessable_response
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.users.models import Role, RolePermission
from app.modules.users.permission_labels import localized_permission
from app.modules.users.permissions import PERMISSIONS, ROLES_MANAGE, ROLES_READ
from app.modules.users.schemas import PermissionRead, RoleCreate, RoleRead, RoleUpdate
from app.modules.users.service import ensure_can_grant

router = APIRouter(tags=["roles"])

Reader = Annotated[Auth, Depends(require(ROLES_READ))]
Manager = Annotated[Auth, Depends(require(ROLES_MANAGE, security_write=True))]

ROLE_MISSING = error_response("Role not found.")
EDIT_GRANTS = "Non-superusers must hold all permissions being granted or removed."


@router.get(
    "/permissions", summary="List permission codes", responses=permission_responses(ROLES_READ)
)
def list_permissions(auth: Reader) -> list[PermissionRead]:
    """Return the available permission codes and their descriptions, ordered by code."""
    return [PermissionRead(**localized_permission(c, d)) for c, d in sorted(PERMISSIONS.items())]


@router.get("/roles", summary="List roles", responses=permission_responses(ROLES_READ))
def list_roles(auth: Reader, session: SessionDep) -> list[RoleRead]:
    """Return all roles with their permission codes, ordered by role code."""
    return [RoleRead.model_validate(r) for r in session.scalars(select(Role).order_by(Role.code))]


@router.post(
    "/roles",
    status_code=status.HTTP_201_CREATED,
    summary="Create a role",
    responses={
        **permission_responses(ROLES_MANAGE, EDIT_GRANTS),
        409: error_response("Role code is already in use."),
    },
)
def create_role(body: RoleCreate, auth: Manager, request: Request, session: SessionDep) -> RoleRead:
    """Create a global role with the supplied permission codes from the permissions list."""
    ensure_can_grant(auth.user, auth.permissions, body.permissions)
    if session.scalar(select(Role.id).where(Role.code == body.code)):
        raise conflict("role code already exists")
    role = Role(
        code=body.code,
        name=body.name,
        description=body.description,
        permission_rows=[RolePermission(permission=p) for p in body.permissions],
    )
    session.add(role)
    flush_or_conflict(session, "role code already exists")
    audit.record(
        session,
        "role.created",
        actor_id=auth.user.id,
        entity_type="role",
        entity_id=role.id,
        ip_address=client_ip(request),
        details={"code": role.code, "permissions": role.permissions},
    )
    return RoleRead.model_validate(role)


@router.get(
    "/roles/{role_id}",
    summary="Get a role",
    responses={**permission_responses(ROLES_READ), 404: ROLE_MISSING},
)
def get_role(role_id: uuid.UUID, auth: Reader, session: SessionDep) -> RoleRead:
    """Get a role by ID, including its permission codes."""
    return RoleRead.model_validate(get_or_404(session, Role, role_id, "role"))


@router.patch(
    "/roles/{role_id}",
    summary="Update a role",
    responses={
        **permission_responses(ROLES_MANAGE, EDIT_GRANTS),
        404: ROLE_MISSING,
        409: error_response("Role update conflicts with existing data."),
        422: unprocessable_response("the role name or permissions is explicitly null"),
    },
)
def update_role(
    role_id: uuid.UUID, body: RoleUpdate, auth: Manager, request: Request, session: SessionDep
) -> RoleRead:
    """Update supplied role fields. Supplying permissions replaces the entire set."""
    role = get_or_404(session, Role, role_id, "role")
    data = changes(body, required=("name", "permissions"))
    if "permissions" in data:
        new = set(data.pop("permissions"))
        old = set(role.permissions)
        ensure_can_grant(auth.user, auth.permissions, old ^ new)
        role.permission_rows = [r for r in role.permission_rows if r.permission in new] + [
            RolePermission(permission=p) for p in sorted(new - old)
        ]
        data["permissions"] = sorted(new)
    for field in ("name", "description"):
        if field in data:
            setattr(role, field, data[field])
    flush_or_conflict(session, "role update conflicts with existing data")
    audit.record(
        session,
        "role.updated",
        actor_id=auth.user.id,
        entity_type="role",
        entity_id=role.id,
        ip_address=client_ip(request),
        details={"changes": data},
    )
    return RoleRead.model_validate(role)


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a role",
    responses={**permission_responses(ROLES_MANAGE, EDIT_GRANTS), 404: ROLE_MISSING},
)
def delete_role(role_id: uuid.UUID, auth: Manager, request: Request, session: SessionDep) -> None:
    """Delete a role and remove the grants it provides to assigned users."""
    role = get_or_404(session, Role, role_id, "role")
    ensure_can_grant(auth.user, auth.permissions, role.permissions)
    audit.record(
        session,
        "role.deleted",
        actor_id=auth.user.id,
        entity_type="role",
        entity_id=role.id,
        ip_address=client_ip(request),
        details={"code": role.code, "permissions": role.permissions},
    )
    session.delete(role)
