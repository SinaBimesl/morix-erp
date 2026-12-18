"""Composition-root registry of public, read-only business record references."""

import uuid
from collections.abc import Callable

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.errors import forbidden, unprocessable

READERS: dict[str, tuple[str, Callable[[Session, uuid.UUID], None]]] = {}


def validate_link(
    session: Session, module: str | None, record_id: uuid.UUID | None, permissions: frozenset[str]
) -> None:
    if (module is None) != (record_id is None):
        raise unprocessable("provide both linked_module and linked_record_id")
    if module is None:
        return
    if module not in READERS:
        raise unprocessable("unsupported linked module")
    permission, reader = READERS[module]
    if permission not in permissions:
        raise forbidden(f"missing permission: {permission}")
    try:
        reader(session, record_id)
    except HTTPException as error:
        if error.status_code == 404:
            raise unprocessable("linked record is unavailable") from None
        raise
