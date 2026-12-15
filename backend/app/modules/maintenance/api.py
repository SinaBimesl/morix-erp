import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select

from app.core import audit
from app.core.crud import changes, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict, not_found, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.core.schemas import UtcTimestamp
from app.modules.catalog.lookups import CatalogKind, require_active, require_maintenance_task
from app.modules.maintenance.models import Equipment, MaintenanceEntry, MaintenanceSchedule
from app.modules.maintenance.permissions import MAINTENANCE_MANAGE, MAINTENANCE_READ
from app.modules.maintenance.schemas import (
    EntryCreate,
    EntryRead,
    EquipmentCreate,
    EquipmentRead,
    EquipmentUpdate,
    ScheduleCreate,
    ScheduleRead,
    ScheduleUpdate,
)
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/equipment", tags=["maintenance"])
Reader = Annotated[Auth, Depends(require(MAINTENANCE_READ))]
Manager = Annotated[Auth, Depends(require(MAINTENANCE_MANAGE))]
MISSING = error_response("Equipment not found.")
SCHEDULE_MISSING = error_response("Equipment or maintenance schedule not found.")


@router.get(
    "/maintenance-due",
    summary="List due maintenance schedules",
    responses=permission_responses(MAINTENANCE_READ),
)
def list_due(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    due_by: UtcTimestamp | None = None,
) -> Page[ScheduleRead]:
    """List active schedules on active equipment due by a timestamp. Defaults to now."""
    stmt = (
        select(MaintenanceSchedule)
        .join(Equipment)
        .where(
            Equipment.is_active,
            MaintenanceSchedule.is_active,
            MaintenanceSchedule.next_due_at <= (due_by or utcnow()),
        )
        .order_by(MaintenanceSchedule.next_due_at, MaintenanceSchedule.id)
    )
    return paginate(session, stmt, page, ScheduleRead)


@router.get("", summary="List equipment", responses=permission_responses(MAINTENANCE_READ))
def list_equipment(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    equipment_type_id: uuid.UUID | None = None,
    include_inactive: bool = False,
) -> Page[EquipmentRead]:
    """List equipment by code, with optional type and inactive records."""
    stmt = select(Equipment).order_by(Equipment.code)
    if equipment_type_id is not None:
        stmt = stmt.where(Equipment.equipment_type_id == equipment_type_id)
    if not include_inactive:
        stmt = stmt.where(Equipment.is_active)
    return paginate(session, stmt, page, EquipmentRead)


@router.post(
    "",
    status_code=201,
    summary="Register equipment",
    responses={
        **permission_responses(MAINTENANCE_MANAGE),
        409: error_response("Equipment code already exists."),
        422: unprocessable_response("the selected equipment type is unavailable"),
    },
)
def create_equipment(
    body: EquipmentCreate, auth: Manager, request: Request, session: SessionDep
) -> EquipmentRead:
    """Register one workshop equipment asset. Its code and type are fixed."""
    require_active(session, CatalogKind.EQUIPMENT_TYPE, body.equipment_type_id)
    row = Equipment(**body.model_dump())
    session.add(row)
    flush_or_conflict(session, "equipment code already exists")
    audit.record(
        session,
        "equipment.created",
        actor_id=auth.user.id,
        entity_type="equipment",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"equipment_code": row.code},
    )
    return EquipmentRead.model_validate(row)


@router.get(
    "/{equipment_id}",
    summary="Get equipment",
    responses={**permission_responses(MAINTENANCE_READ), 404: MISSING},
)
def get_equipment(equipment_id: uuid.UUID, auth: Reader, session: SessionDep) -> EquipmentRead:
    """Get one equipment record by ID, including an inactive asset."""
    return EquipmentRead.model_validate(get_or_404(session, Equipment, equipment_id, "equipment"))


@router.patch(
    "/{equipment_id}",
    summary="Update equipment",
    responses={
        **permission_responses(MAINTENANCE_MANAGE),
        404: MISSING,
        422: unprocessable_response("the equipment name or active flag is null"),
    },
)
def update_equipment(
    equipment_id: uuid.UUID,
    body: EquipmentUpdate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> EquipmentRead:
    """Rename, retire, or reactivate equipment. History remains available."""
    row = get_or_404(session, Equipment, equipment_id, "equipment", for_update=True)
    data = changes(body, required=("name", "is_active"))
    for field, value in data.items():
        setattr(row, field, value)
    session.flush()
    audit.record(
        session,
        "equipment.updated",
        actor_id=auth.user.id,
        entity_type="equipment",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"fields": sorted(data)},
    )
    return EquipmentRead.model_validate(row)


@router.get(
    "/{equipment_id}/maintenance",
    summary="List equipment maintenance history",
    responses={**permission_responses(MAINTENANCE_READ), 404: MISSING},
)
def list_maintenance(
    equipment_id: uuid.UUID,
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[EntryRead]:
    """List completed task entries by performance time, newest first."""
    get_or_404(session, Equipment, equipment_id, "equipment")
    stmt = (
        select(MaintenanceEntry)
        .where(MaintenanceEntry.equipment_id == equipment_id)
        .order_by(MaintenanceEntry.performed_at.desc(), MaintenanceEntry.id)
    )
    return paginate(session, stmt, page, EntryRead)


@router.post(
    "/{equipment_id}/maintenance",
    status_code=201,
    summary="Record completed maintenance",
    responses={
        **permission_responses(MAINTENANCE_MANAGE),
        404: MISSING,
        409: error_response("The equipment is inactive."),
        422: unprocessable_response(
            "the task is unavailable, has a different type, or the time is in the future"
        ),
    },
)
def record_maintenance(
    equipment_id: uuid.UUID,
    body: EntryCreate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> EntryRead:
    """Append a completed task to an active asset. The performance time defaults to now."""
    equipment = get_or_404(session, Equipment, equipment_id, "equipment", for_update=True)
    if not equipment.is_active:
        raise conflict("equipment is inactive")
    require_maintenance_task(session, equipment.equipment_type_id, body.task_id)
    now = utcnow()
    performed_at = body.performed_at or now
    if performed_at > now:
        raise unprocessable("performed_at cannot be in the future")
    row = MaintenanceEntry(
        equipment_id=equipment.id,
        task_id=body.task_id,
        performed_at=performed_at,
        recorded_by_id=auth.user.id,
        notes=body.notes,
    )
    session.add(row)
    schedule = session.scalar(
        select(MaintenanceSchedule).where(
            MaintenanceSchedule.equipment_id == equipment_id,
            MaintenanceSchedule.task_id == body.task_id,
        )
    )
    if schedule is not None:
        schedule.record_service(performed_at)
    session.flush()
    audit.record(
        session,
        "maintenance_entry.created",
        actor_id=auth.user.id,
        entity_type="maintenance_entry",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={
            "equipment_id": str(row.equipment_id),
            "task_id": str(row.task_id),
            "schedule_id": str(schedule.id) if schedule else None,
        },
    )
    return EntryRead.model_validate(row)


@router.get(
    "/{equipment_id}/maintenance-schedules",
    summary="List equipment maintenance schedules",
    responses={**permission_responses(MAINTENANCE_READ), 404: MISSING},
)
def list_schedules(
    equipment_id: uuid.UUID,
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[ScheduleRead]:
    """List an asset's schedules, including paused schedules, in due date order."""
    get_or_404(session, Equipment, equipment_id, "equipment")
    stmt = (
        select(MaintenanceSchedule)
        .where(MaintenanceSchedule.equipment_id == equipment_id)
        .order_by(MaintenanceSchedule.next_due_at, MaintenanceSchedule.id)
    )
    return paginate(session, stmt, page, ScheduleRead)


@router.post(
    "/{equipment_id}/maintenance-schedules",
    status_code=201,
    summary="Configure periodic maintenance",
    responses={
        **permission_responses(MAINTENANCE_MANAGE),
        404: MISSING,
        409: error_response("The asset is inactive or this task already has a schedule."),
        422: unprocessable_response("a task is unavailable or incompatible with the asset"),
    },
)
def create_schedule(
    equipment_id: uuid.UUID,
    body: ScheduleCreate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> ScheduleRead:
    """Set one schedule for an equipment task with an explicit initial due date."""
    equipment = get_or_404(session, Equipment, equipment_id, "equipment", for_update=True)
    if not equipment.is_active:
        raise conflict("equipment is inactive")
    require_maintenance_task(session, equipment.equipment_type_id, body.task_id)
    last_performed = session.scalar(
        select(func.max(MaintenanceEntry.performed_at)).where(
            MaintenanceEntry.equipment_id == equipment_id, MaintenanceEntry.task_id == body.task_id
        )
    )
    row = MaintenanceSchedule(
        equipment_id=equipment_id, last_performed_at=last_performed, **body.model_dump()
    )
    session.add(row)
    flush_or_conflict(session, "maintenance task already has a schedule")
    audit.record(
        session,
        "maintenance_schedule.created",
        actor_id=auth.user.id,
        entity_type="maintenance_schedule",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"equipment_id": str(equipment_id), "task_id": str(row.task_id)},
    )
    return ScheduleRead.model_validate(row)


@router.patch(
    "/{equipment_id}/maintenance-schedules/{schedule_id}",
    summary="Update a maintenance schedule",
    responses={
        **permission_responses(MAINTENANCE_MANAGE),
        404: SCHEDULE_MISSING,
        409: error_response("An inactive asset's schedule cannot be resumed."),
        422: unprocessable_response("an updated field is null or the task is unavailable"),
    },
)
def update_schedule(
    equipment_id: uuid.UUID,
    schedule_id: uuid.UUID,
    body: ScheduleUpdate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> ScheduleRead:
    """Pause, resume, or reschedule a task. Interval edits apply to later service entries."""
    equipment = get_or_404(session, Equipment, equipment_id, "equipment", for_update=True)
    row = get_or_404(session, MaintenanceSchedule, schedule_id, "maintenance schedule")
    if row.equipment_id != equipment_id:
        raise not_found("maintenance schedule")
    data = changes(body, required=("interval_days", "next_due_at", "is_active"))
    if data.get("is_active"):
        if not equipment.is_active:
            raise conflict("equipment is inactive")
        require_maintenance_task(session, equipment.equipment_type_id, row.task_id)
    for field, value in data.items():
        setattr(row, field, value)
    session.flush()
    audit.record(
        session,
        "maintenance_schedule.updated",
        actor_id=auth.user.id,
        entity_type="maintenance_schedule",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"fields": sorted(data)},
    )
    return ScheduleRead.model_validate(row)
