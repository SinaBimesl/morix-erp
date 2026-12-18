"""Public staff validation interface; no account writes outside User Manager."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import unprocessable
from app.modules.users.models import User


def require_active_staff(
    session: Session, ids: list[uuid.UUID], retained: set[uuid.UUID] | None = None
):
    new = set(ids) - (retained or set())
    found = set(session.scalars(select(User.id).where(User.id.in_(new), User.is_active)))
    if found != new:
        raise unprocessable("assignees must be active staff")
