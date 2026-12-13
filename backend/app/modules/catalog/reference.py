"""Building blocks for the catalog's reference lists.

Every list has the same shape: an English code and name (glossary terms), the
source text in Persian, an optional parent (lists may be trees), a sort order
and an active flag. Rows referenced elsewhere cannot be deleted (409);
deactivate them instead.
"""

import uuid
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from itertools import chain
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import Field
from sqlalchemy import Boolean, ForeignKey, String, exists, select
from sqlalchemy.orm import InstrumentedAttribute, Mapped, Session, declared_attr, mapped_column

from app.core import audit
from app.core.crud import changes, check_parent, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep, TimestampMixin
from app.core.errors import conflict
from app.core.locks import transaction_lock
from app.core.openapi import error_response, unprocessable_response
from app.core.schemas import Code, Name, ReadModel, WriteModel
from app.modules.users.deps import Auth, permission_responses, require


class ReferenceMixin(TimestampMixin):
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    # The label in the source document (Persian), kept for display.
    name_fa: Mapped[str | None] = mapped_column(String(200))
    sort_order: Mapped[int] = mapped_column(default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    @declared_attr
    def parent_id(cls) -> Mapped[uuid.UUID | None]:
        return mapped_column(
            ForeignKey(f"{cls.__tablename__}.id", ondelete="RESTRICT"),  # type: ignore[attr-defined]
            index=True,
        )


SortOrder = Annotated[int, Field(ge=0, le=100_000)]


class ReferenceRead(ReadModel):
    id: uuid.UUID
    code: str
    name: str
    name_fa: str | None
    parent_id: uuid.UUID | None
    sort_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ReferenceCreate(WriteModel):
    code: Code
    name: Name
    name_fa: Name | None = Field(default=None, description="Persian label for display.")
    parent_id: uuid.UUID | None = Field(default=None, description="Parent in the same list.")
    sort_order: SortOrder = 0


class ReferenceUpdate(WriteModel):
    """Update supplied fields. Use null to clear the Persian label or parent."""

    name: Name | None = None
    name_fa: Name | None = None
    parent_id: uuid.UUID | None = None
    sort_order: SortOrder | None = None
    is_active: bool | None = None


# Extra validation for a list: (session, existing row or None on create, fields to set).
Check = Callable[[Session, Any, dict[str, Any]], None]


def _tree_order(rows: Sequence[ReferenceMixin]) -> Iterator[ReferenceMixin]:
    """Preorder rows already sorted by (sort_order, code) within each sibling set.

    Walk inactive ancestors too; filtering is applied only to the output.
    Iteration avoids a depth limit. The final pass preserves disconnected or
    cyclic rows from inconsistent data, once each, without hanging the listing.
    """
    children: dict[uuid.UUID | None, list[ReferenceMixin]] = {}
    for row in rows:
        children.setdefault(row.parent_id, []).append(row)
    seen: set[uuid.UUID] = set()
    for root in chain(children.get(None, ()), rows):
        stack = [root]
        while stack:
            row = stack.pop()
            if row.id in seen:
                continue
            seen.add(row.id)
            yield row
            stack.extend(reversed(children.get(row.id, ())))


def reference_router(
    model: type[ReferenceMixin],
    *,
    path: str,
    entity: str,
    label: str,
    read_schema: type[ReferenceRead],
    create_schema: type[ReferenceCreate],
    update_schema: type[ReferenceUpdate],
    read_permission: str,
    manage_permission: str,
    check: Check | None = None,
    references: Sequence[tuple[InstrumentedAttribute[Any], str]] = (),
) -> APIRouter:
    """CRUD routes for one reference list.

    `entity` names audit events (`<entity>.created`); `label` is used in error
    messages; `references` are columns elsewhere that point at this list and
    block deletion.
    """
    router = APIRouter(prefix=path)
    Reader = Annotated[Auth, Depends(require(read_permission))]
    Manager = Annotated[Auth, Depends(require(manage_permission))]
    read_responses = permission_responses(read_permission)
    manage_responses = permission_responses(manage_permission)
    missing = error_response(f"The {label} was not found.")
    blockers = [
        (model.parent_id, "has child rows"),
        *((column, f"is used by {what}") for column, what in references),
    ]

    def record(
        session: Session, auth: Auth, request: Request, action: str, row: Any, **details: Any
    ) -> None:
        audit.record(
            session,
            f"{entity}.{action}",
            actor_id=auth.user.id,
            entity_type=entity,
            entity_id=row.id,
            ip_address=client_ip(request),
            details=details,
        )

    @router.get(
        "", summary=f"List {path.removeprefix('/').replace('-', ' ')}", responses=read_responses
    )
    def list_rows(
        auth: Reader,
        session: SessionDep,
        include_inactive: Annotated[
            bool, Query(description="Include inactive rows in the result.")
        ] = False,
    ) -> list[read_schema]:  # type: ignore[valid-type]
        """Return a flat, unpaginated list in depth-first order.

        Each parent precedes its descendants. Roots and siblings sort by `sort_order` and
        then `code`. Active descendants of inactive rows retain their position and parent ID.
        """
        stmt = select(model).order_by(model.sort_order, model.code)
        return [
            read_schema.model_validate(row)
            for row in _tree_order(session.scalars(stmt).all())
            if include_inactive or row.is_active
        ]

    @router.post(
        "",
        status_code=status.HTTP_201_CREATED,
        summary=f"Create a {label}",
        responses={
            **manage_responses,
            409: error_response(f"The {label} code is already in use."),
            422: unprocessable_response("a parent or related reference is invalid"),
        },
    )
    def create_row(
        body: create_schema,  # type: ignore[valid-type]
        auth: Manager,
        request: Request,
        session: SessionDep,
    ) -> read_schema:  # type: ignore[valid-type]
        """Create an active reference row with a unique, immutable code."""
        data = body.model_dump()
        if session.scalar(select(model.id).where(model.code == data["code"])):
            raise conflict(f"{label} code already exists")
        check_parent(session, model, None, data["parent_id"], label)
        if check is not None:
            check(session, None, data)
        row = model(**data)
        session.add(row)
        flush_or_conflict(session, f"{label} code already exists")
        record(session, auth, request, "created", row, code=row.code)
        return read_schema.model_validate(row)

    @router.get("/{row_id}", summary=f"Get a {label}", responses={**read_responses, 404: missing})
    def get_row(row_id: uuid.UUID, auth: Reader, session: SessionDep) -> read_schema:  # type: ignore[valid-type]
        """Get a reference row by ID, including inactive rows."""
        return read_schema.model_validate(get_or_404(session, model, row_id, label))

    @router.patch(
        "/{row_id}",
        summary=f"Update a {label}",
        responses={
            **manage_responses,
            404: missing,
            409: error_response(f"The {label} changed concurrently. Retry the request."),
            422: unprocessable_response(
                "a parent or related reference is invalid, the move creates a cycle, "
                "or name, sort_order or is_active is null"
            ),
        },
    )
    def update_row(
        row_id: uuid.UUID,
        body: update_schema,  # type: ignore[valid-type]
        auth: Manager,
        request: Request,
        session: SessionDep,
    ) -> read_schema:  # type: ignore[valid-type]
        """Update supplied fields. The code is immutable. Use null for parent_id to move to root."""
        transaction_lock(session, f"tree:{model.__tablename__}")
        row = get_or_404(session, model, row_id, label)
        data = changes(body, required=("name", "sort_order", "is_active"))
        if "parent_id" in data:
            check_parent(session, model, row, data["parent_id"], label)
        if check is not None:
            check(session, row, data)
        for name, value in data.items():
            setattr(row, name, value)
        flush_or_conflict(session, f"{label} changed concurrently; retry")
        record(session, auth, request, "updated", row, fields=sorted(data))
        return read_schema.model_validate(row)

    @router.delete(
        "/{row_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        summary=f"Delete a {label}",
        responses={
            **manage_responses,
            404: missing,
            409: error_response(f"The {label} still has child rows or is in use."),
        },
    )
    def delete_row(row_id: uuid.UUID, auth: Manager, request: Request, session: SessionDep) -> None:
        """Delete an unused row. Deactivate it instead if anything refers to it."""
        transaction_lock(session, f"tree:{model.__tablename__}")
        row = get_or_404(session, model, row_id, label)
        for column, reason in blockers:
            if session.scalar(select(exists().where(column == row.id))):
                raise conflict(f"{label} {reason}; deactivate it instead")
        record(session, auth, request, "deleted", row, code=row.code)
        session.delete(row)
        flush_or_conflict(session, f"{label} is in use; deactivate it instead")

    return router


# --- seeding --------------------------------------------------------------------


@dataclass(frozen=True)
class Seed:
    """One row to seed, with its children. `extra` sets list-specific columns."""

    code: str
    name: str
    name_fa: str | None = None
    children: tuple["Seed", ...] = ()
    extra: Mapping[str, Any] = field(default_factory=dict)


def seed_tree(
    session: Session,
    model: type[ReferenceMixin],
    entity: str,
    seeds: Sequence[Seed],
    common: Mapping[str, Any] | None = None,
) -> list[str]:
    """Create the rows whose code does not exist yet; return the codes created.

    Existing rows are never changed, so a re-run cannot undo edits made through
    the API. Siblings are ordered as listed. `common` sets columns on every row.
    """
    existing = {code: row_id for code, row_id in session.execute(select(model.code, model.id))}
    created: list[str] = []

    def add(seeds: Sequence[Seed], parent_id: uuid.UUID | None) -> None:
        for position, seed in enumerate(seeds):
            if seed.code not in existing:
                row = model(
                    code=seed.code,
                    name=seed.name,
                    name_fa=seed.name_fa,
                    parent_id=parent_id,
                    sort_order=position,
                    **(common or {}),
                    **seed.extra,
                )
                session.add(row)
                session.flush()
                existing[seed.code] = row.id
                created.append(seed.code)
                audit.record(
                    session,
                    f"{entity}.created",
                    entity_type=entity,
                    entity_id=row.id,
                    details={"code": seed.code, "via": "seed"},
                )
            add(seed.children, existing[seed.code])

    add(seeds, None)
    return created
