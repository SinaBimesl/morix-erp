"""Authentication and authorization dependencies for every module's routes."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.core.db import SessionDep, utcnow
from app.core.errors import forbidden
from app.core.locks import transaction_lock
from app.core.openapi import bearer_error, error_response
from app.modules.users.models import AuthSession, User
from app.modules.users.security import hash_token
from app.modules.users.service import user_permissions

bearer = HTTPBearer(
    auto_error=False,
    description="Opaque session token returned by POST /api/v1/auth/login.",
)

AUTH_RESPONSES = {
    401: bearer_error(
        "Missing or invalid bearer credentials, expired or revoked session, or inactive account."
    ),
}


def permission_responses(permission: str, reason: str = "") -> dict[int, dict[str, Any]]:
    """Document the common errors from require() and any additional access rule."""
    description = f"Requires `{permission}` and no pending password change."
    if reason:
        description += f" {reason}"
    return {**AUTH_RESPONSES, 403: error_response(description)}


@dataclass(frozen=True)
class Auth:
    user: User
    auth_session: AuthSession
    permissions: frozenset[str]


def _unauthorized() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _authenticate(
    request: Request,
    session: SessionDep,
    credentials: HTTPAuthorizationCredentials | None,
    *,
    security_write: bool,
) -> Auth:
    if credentials is None:
        raise _unauthorized()
    # Acquire BEFORE reading auth, user flags or grants. Writers cannot validate
    # against stale credentials/roles, or upgrade a shared lock and deadlock.
    transaction_lock(session, "users.security", shared=not security_write)
    row = session.execute(
        select(AuthSession, User)
        .join(User, User.id == AuthSession.user_id)
        .where(
            AuthSession.token_hash == hash_token(credentials.credentials),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > utcnow(),
            User.is_active,
        )
    ).one_or_none()
    if row is None:
        raise _unauthorized()
    auth_session, user = row
    request.state.user_id = user.id  # for the request log
    return Auth(user, auth_session, user_permissions(session, user))


def get_auth(
    request: Request,
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Auth:
    return _authenticate(request, session, credentials, security_write=False)


def get_security_auth(
    request: Request,
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Auth:
    return _authenticate(request, session, credentials, security_write=True)


# Any signed-in user, including one who must still change their password.
CurrentAuth = Annotated[Auth, Depends(get_auth, scope="function")]
SecurityAuth = Annotated[Auth, Depends(get_security_auth, scope="function")]


def require(*permissions: str, security_write: bool = False) -> Callable[[Auth], Auth]:
    """Dependency: signed in, password not pending change, and all permissions held."""

    dependency = get_security_auth if security_write else get_auth

    def check(auth: Annotated[Auth, Depends(dependency, scope="function")]) -> Auth:
        if auth.user.must_change_password:
            raise forbidden("password change required")
        missing = sorted(set(permissions) - auth.permissions)
        if missing:
            raise forbidden(f"missing permission: {', '.join(missing)}")
        return auth

    return check
