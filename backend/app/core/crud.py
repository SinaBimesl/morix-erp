"""Session helpers shared by every module's routes."""

import uuid
from collections.abc import Iterable
from typing import Any

from fastapi import Request
from pydantic import BaseModel
from sqlalchemy import Select, func, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.db import Base
from app.core.errors import conflict, not_found, unprocessable
from app.core.locks import transaction_lock


def get_or_404[M: Base](
    session: Session, model: type[M], obj_id: uuid.UUID, what: str, *, for_update: bool = False
) -> M:
    obj = session.get(model, obj_id, with_for_update=True if for_update else None)
    if obj is None:
        raise not_found(what)
    return obj


def flush_or_conflict(session: Session, detail: str) -> None:
    """Flush pending changes; a unique or foreign key violation becomes 409.

    Callers check the common cases first; this covers concurrent requests.
    """
    try:
        session.flush()
    except IntegrityError:
        raise conflict(detail) from None


def changes(data: BaseModel, required: Iterable[str] = ()) -> dict[str, Any]:
    """Fields the client sent in a PATCH body. `required` fields may not be null."""
    sent = data.model_dump(exclude_unset=True)
    nulls = [name for name in required if name in sent and sent[name] is None]
    if nulls:
        raise unprocessable(f"cannot be null: {', '.join(nulls)}")
    return sent


def count(session: Session, stmt: Any) -> int:
    """Total rows a select would return, ignoring its ordering and paging."""
    return session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0


def grouped_status_counts(
    source: str, column: InstrumentedAttribute[str]
) -> Select[tuple[str, str, int]]:
    return select(literal(source), column, func.count()).group_by(column)


def client_ip(request: Request) -> str | None:
    # The peer address. Uvicorn replaces it with the X-Forwarded-For client
    # only when the peer is listed in FORWARDED_ALLOW_IPS (tests/test_proxy_headers.py).
    return request.client.host if request.client else None


def check_parent[M: Base](
    session: Session,
    model: type[M],
    node: M | None,
    parent_id: uuid.UUID | None,
    what: str = "record",
) -> None:
    """For a tree with `parent_id`: the parent must exist and must not be the
    node itself or one of its descendants (422 otherwise). `node` is None on create.
    """
    transaction_lock(session, f"tree:{model.__tablename__}")
    seen: set[uuid.UUID] = set()
    current = parent_id
    while current is not None:
        if node is not None and current == node.id:  # type: ignore[attr-defined]
            raise unprocessable(f"a {what} cannot be its own ancestor")
        if current in seen:  # existing cycle; should not happen
            break
        seen.add(current)
        parent = session.get(model, current, populate_existing=True)
        if parent is None:
            raise unprocessable("unknown parent_id")
        current = parent.parent_id  # type: ignore[attr-defined]
