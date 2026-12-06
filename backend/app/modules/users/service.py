"""Rules shared by the User Manager routes."""

import uuid
from collections.abc import Iterable

from sqlalchemy import exists, select, update
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.core.errors import conflict, forbidden, unprocessable
from app.modules.users.models import AuthSession, Role, RolePermission, User, UserRole
from app.modules.users.permissions import PERMISSIONS


def user_permissions(session: Session, user: User) -> frozenset[str]:
    if user.is_superuser:
        return frozenset(PERMISSIONS)
    rows = session.scalars(
        select(RolePermission.permission)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user.id)
    )
    # Ignore codes no longer defined in code (e.g. a removed permission).
    return frozenset(rows) & PERMISSIONS.keys()


def ensure_can_grant(
    actor: User, actor_permissions: frozenset[str], permissions: Iterable[str]
) -> None:
    """Block privilege escalation: only grant or remove permissions you hold."""
    if actor.is_superuser:
        return
    missing = sorted(set(permissions) - actor_permissions)
    if missing:
        raise forbidden(f"you cannot grant or remove permissions you lack: {', '.join(missing)}")


def role_permissions(roles: Iterable[Role]) -> set[str]:
    return {code for role in roles for code in role.permissions}


def ensure_can_manage_user(
    session: Session, actor: User, actor_permissions: frozenset[str], target: User
) -> None:
    """You may only manage accounts whose permissions you hold yourself.

    Otherwise resetting someone's password would let you sign in as them and
    gain their permissions.
    """
    if actor.is_superuser:
        return
    if target.is_superuser:
        raise forbidden("only a superuser can manage a superuser account")
    missing = sorted(user_permissions(session, target) - actor_permissions)
    if missing:
        raise forbidden(f"you cannot manage a user with permissions you lack: {', '.join(missing)}")


def ensure_other_active_superuser(session: Session, user: User) -> None:
    """Refuse a change that would leave no active superuser."""
    others = session.scalar(
        select(exists().where(User.is_superuser, User.is_active, User.id != user.id))
    )
    if not others:
        raise conflict("this is the last active superuser")


def load_roles(session: Session, role_ids: Iterable[uuid.UUID]) -> list[Role]:
    ids = set(role_ids)
    roles = list(session.scalars(select(Role).where(Role.id.in_(ids)))) if ids else []
    if len(roles) != len(ids):
        raise unprocessable("unknown role id")
    return roles


def revoke_sessions(session: Session, user_id: uuid.UUID, keep: uuid.UUID | None = None) -> None:
    stmt = (
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    if keep is not None:
        stmt = stmt.where(AuthSession.id != keep)
    session.execute(stmt)
