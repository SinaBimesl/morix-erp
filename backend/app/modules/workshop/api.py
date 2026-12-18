"""Workshop owns assignments and operational journals, never stock or Finance writes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import delete, select

from app.core import audit
from app.core.crud import client_ip
from app.core.db import SessionDep
from app.core.errors import conflict
from app.core.openapi import error_response, unprocessable_response
from app.modules.inventory.links import require_record as require_stock
from app.modules.production.workshop import lock_order as lock_production
from app.modules.repairs.workshop import lock_order as lock_repair
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.users.directory import require_active_staff
from app.modules.workshop.models import WorkAssignee, WorkCost, WorkEntry, WorkOrder
from app.modules.workshop.permissions import COSTS_MANAGE, COSTS_READ
from app.modules.workshop.schemas import (
    AssignStaff,
    CostCreate,
    CostRead,
    WorkEntryCreate,
    WorkEntryRead,
)

router = APIRouter()
ERRORS = {
    404: error_response("Order not found."),
    409: error_response("Order is closed or replay differs."),
    422: unprocessable_response("an entry or staff reference is invalid"),
}


def order_router(prefix: str, module: str, lock):
    routes = APIRouter(prefix=prefix + "/{order_id}", tags=["workshop"])
    read_permission, write_permission = f"{module}.read", f"{module}.manage"
    Reader = Annotated[Auth, Depends(require(read_permission))]
    Manager = Annotated[Auth, Depends(require(write_permission))]
    CostReader = Annotated[Auth, Depends(require(COSTS_READ))]
    CostManager = Annotated[Auth, Depends(require(COSTS_MANAGE))]
    fk = "repair_id" if module == "repairs" else "production_id"

    def work(session, order_id, *, create=False, writing=False):
        is_open = lock(session, order_id)
        if writing and not is_open:
            raise conflict("order is closed")
        row = session.scalar(select(WorkOrder).where(getattr(WorkOrder, fk) == order_id))
        if row is None and create:
            row = WorkOrder(**{fk: order_id})
            session.add(row)
            session.flush()
        return row

    def recorded(session, request, auth, order_id, action, entity_id, assignee_ids=None):
        audit.record(
            session,
            f"workshop.{action}",
            actor_id=auth.user.id,
            entity_type="workshop_order" if action == "staff_assigned" else "workshop_entry",
            entity_id=entity_id,
            ip_address=client_ip(request),
            details={
                "module": module,
                "order_id": str(order_id),
                **(
                    {"assignee_ids": [str(id) for id in assignee_ids]}
                    if assignee_ids is not None
                    else {}
                ),
            },
        )

    @routes.get(
        "/assignees",
        summary="List assigned workshop staff",
        responses={**ERRORS, **permission_responses(read_permission)},
    )
    def assignees(order_id: uuid.UUID, auth: Reader, session: SessionDep) -> list[uuid.UUID]:
        """List staff assigned to this production or repair order, including inactive history."""
        row = work(session, order_id)
        return (
            list(
                session.scalars(
                    select(WorkAssignee.user_id)
                    .where(WorkAssignee.work_order_id == row.id)
                    .order_by(WorkAssignee.user_id)
                )
            )
            if row
            else []
        )

    @routes.put(
        "/assignees",
        summary="Assign workshop staff",
        responses={**ERRORS, **permission_responses(write_permission)},
    )
    def assign(
        order_id: uuid.UUID, body: AssignStaff, auth: Manager, request: Request, session: SessionDep
    ) -> list[uuid.UUID]:
        """Replace assigned staff on open work. Existing inactive assignments may be retained."""
        row = work(session, order_id, create=True, writing=True)
        old = set(
            session.scalars(
                select(WorkAssignee.user_id).where(WorkAssignee.work_order_id == row.id)
            )
        )
        ids = sorted(set(body.assignee_ids))
        require_active_staff(session, ids, old)
        session.execute(delete(WorkAssignee).where(WorkAssignee.work_order_id == row.id))
        session.add_all(WorkAssignee(work_order_id=row.id, user_id=id) for id in ids)
        session.flush()
        recorded(session, request, auth, order_id, "staff_assigned", order_id, ids)
        return ids

    @routes.get(
        "/worklog",
        summary="List workshop notes and work entries",
        responses={**ERRORS, **permission_responses(read_permission)},
    )
    def entries(order_id: uuid.UUID, auth: Reader, session: SessionDep) -> list[WorkEntryRead]:
        """Chronological append-only material/labor/notes; this never exposes internal money."""
        row = work(session, order_id)
        return (
            [
                WorkEntryRead.model_validate(e)
                for e in session.scalars(
                    select(WorkEntry)
                    .where(WorkEntry.work_order_id == row.id)
                    .order_by(WorkEntry.recorded_at, WorkEntry.id)
                )
            ]
            if row
            else []
        )

    @routes.post(
        "/worklog",
        status_code=201,
        summary="Append workshop work entry",
        responses={**ERRORS, **permission_responses(write_permission)},
    )
    def append(
        order_id: uuid.UUID,
        body: WorkEntryCreate,
        auth: Manager,
        request: Request,
        session: SessionDep,
    ) -> WorkEntryRead:
        """Record operational consumption or labor. Inventory posting is a separate explicit action.

        Preserve request_id and body on uncertain retry. Historical entries cannot be edited.
        """
        row = work(session, order_id, create=True)
        previous = session.scalar(
            select(WorkEntry).where(
                WorkEntry.work_order_id == row.id, WorkEntry.request_id == body.request_id
            )
        )
        data = body.model_dump()
        if previous:
            if any(getattr(previous, key) != value for key, value in data.items()):
                raise conflict("request ID reused with different work entry")
            return WorkEntryRead.model_validate(previous)
        work(session, order_id, writing=True)
        if body.staff_id:
            require_active_staff(session, [body.staff_id])
        if body.stock_item_id:
            require_stock(session, body.stock_item_id, unit=body.unit)
        entry = WorkEntry(work_order_id=row.id, actor_id=auth.user.id, **data)
        session.add(entry)
        session.flush()
        recorded(session, request, auth, order_id, "entry_added", entry.id)
        return WorkEntryRead.model_validate(entry)

    @routes.get(
        "/costs",
        summary="List internal workshop costs",
        responses={**ERRORS, **permission_responses(COSTS_READ)},
    )
    def costs(order_id: uuid.UUID, auth: CostReader, session: SessionDep) -> list[CostRead]:
        """Explicit cost grant covers internal repair/production costs, separately from charges."""
        row = work(session, order_id)
        return (
            [
                CostRead.model_validate(e)
                for e in session.scalars(
                    select(WorkCost)
                    .where(WorkCost.work_order_id == row.id)
                    .order_by(WorkCost.recorded_at, WorkCost.id)
                )
            ]
            if row
            else []
        )

    @routes.post(
        "/costs",
        status_code=201,
        summary="Append an internal cost or adjustment",
        responses={**ERRORS, **permission_responses(COSTS_MANAGE)},
    )
    def cost(
        order_id: uuid.UUID,
        body: CostCreate,
        auth: CostManager,
        request: Request,
        session: SessionDep,
    ) -> CostRead:
        """Append exact currency cost. Negative entries are reasoned adjustments; no ledger writes.

        Cost capture may follow order completion. Replays return the original attributed entry.
        """
        row = work(session, order_id, create=True)
        previous = session.scalar(
            select(WorkCost).where(
                WorkCost.work_order_id == row.id, WorkCost.request_id == body.request_id
            )
        )
        data = body.model_dump()
        if previous:
            if any(getattr(previous, key) != value for key, value in data.items()):
                raise conflict("request ID reused with different cost")
            return CostRead.model_validate(previous)
        entry = WorkCost(work_order_id=row.id, actor_id=auth.user.id, **data)
        session.add(entry)
        session.flush()
        recorded(session, request, auth, order_id, "cost_added", entry.id)
        return CostRead.model_validate(entry)

    return routes


router.include_router(order_router("/repair-orders", "repairs", lock_repair))
router.include_router(order_router("/production-orders", "production", lock_production))
