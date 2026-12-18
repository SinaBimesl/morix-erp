import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import or_, select

from app.core import audit
from app.core.crud import changes, client_ip, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict, forbidden
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.core.record_links import validate_link
from app.modules.tasks.models import Task, TaskAssignee, TaskNote
from app.modules.tasks.permissions import TASKS_MANAGE, TASKS_OVERSEE, TASKS_READ
from app.modules.tasks.schemas import (
    TaskCreate,
    TaskNoteCreate,
    TaskNoteRead,
    TaskPriority,
    TaskRead,
    TaskStatus,
    TaskUpdate,
)
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.users.directory import require_active_staff

router = APIRouter(prefix="/tasks", tags=["tasks"])
Reader = Annotated[Auth, Depends(require(TASKS_READ))]
Manager = Annotated[Auth, Depends(require(TASKS_MANAGE))]
Overseer = Annotated[Auth, Depends(require(TASKS_OVERSEE))]
ERRORS = {
    404: error_response("Task not found."),
    403: error_response("Task membership or ownership required."),
    409: error_response("Task is closed or archived."),
    422: unprocessable_response("an assignee or record link is invalid"),
}


def member(row: Task, auth: Auth) -> bool:
    return row.created_by_id == auth.user.id or auth.user.id in row.assignee_ids


def accessible(session, task_id, auth, *, writing=False):
    row = get_or_404(session, Task, task_id, "task", for_update=writing)
    if TASKS_OVERSEE not in auth.permissions and not member(row, auth):
        from app.core.errors import not_found

        raise not_found("task")
    return row


def record(session, request, auth, row, action, fields):
    audit.record(
        session,
        f"task.{action}",
        actor_id=auth.user.id,
        entity_type="task",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={
            "fields": fields,
            "status": row.status,
            "assignee_ids": [str(id) for id in row.assignee_ids],
        },
    )


def listing(session, page, stmt):
    return paginate(session, stmt.order_by(Task.created_at.desc(), Task.id), page, TaskRead)


@router.get("", summary="List my tasks", responses=permission_responses(TASKS_READ))
def list_tasks(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    include_archived: bool = False,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
) -> Page[TaskRead]:
    """List tasks you created or are assigned; manager overview is a separate endpoint."""
    stmt = select(Task).where(
        or_(
            Task.created_by_id == auth.user.id,
            Task.assignees.any(TaskAssignee.user_id == auth.user.id),
        )
    )
    if not include_archived:
        stmt = stmt.where(Task.is_archived.is_(False))
    if status:
        stmt = stmt.where(Task.status == status)
    if priority:
        stmt = stmt.where(Task.priority == priority)
    return listing(session, page, stmt)


@router.get(
    "/oversight",
    summary="Oversee all workshop tasks",
    responses=permission_responses(TASKS_OVERSEE),
)
def oversight(
    auth: Overseer,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    assignee_id: uuid.UUID | None = None,
    status: TaskStatus | None = None,
    include_archived: bool = False,
) -> Page[TaskRead]:
    """Manager queue across all staff, optionally filtered by assignee and status."""
    stmt = select(Task)
    if assignee_id:
        stmt = stmt.where(Task.assignees.any(TaskAssignee.user_id == assignee_id))
    if status:
        stmt = stmt.where(Task.status == status)
    if not include_archived:
        stmt = stmt.where(Task.is_archived.is_(False))
    return listing(session, page, stmt)


@router.get(
    "/{task_id}", summary="Get a task", responses={**ERRORS, **permission_responses(TASKS_READ)}
)
def get_task(task_id: uuid.UUID, auth: Reader, session: SessionDep) -> TaskRead:
    """Get a visible task; unrelated tasks return 404."""
    return TaskRead.model_validate(accessible(session, task_id, auth))


@router.post(
    "",
    status_code=201,
    summary="Create an internal task",
    responses={**ERRORS, **permission_responses(TASKS_MANAGE)},
)
def create_task(body: TaskCreate, auth: Manager, request: Request, session: SessionDep) -> TaskRead:
    """Create a personal task. Assigning other staff requires tasks.oversee as well."""
    ids = sorted(set(body.assignee_ids or [auth.user.id]))
    if TASKS_OVERSEE not in auth.permissions and ids != [auth.user.id]:
        raise forbidden("assigning other staff requires tasks.oversee")
    require_active_staff(session, ids)
    validate_link(session, body.linked_module, body.linked_record_id, auth.permissions)
    row = Task(
        **body.model_dump(exclude={"assignee_ids"}),
        created_by_id=auth.user.id,
        assignees=[TaskAssignee(user_id=id) for id in ids],
    )
    session.add(row)
    session.flush()
    record(session, request, auth, row, "created", list(body.model_fields_set))
    return TaskRead.model_validate(row)


@router.patch(
    "/{task_id}",
    summary="Update an internal task",
    responses={**ERRORS, **permission_responses(TASKS_MANAGE)},
)
def update_task(
    task_id: uuid.UUID, body: TaskUpdate, auth: Manager, request: Request, session: SessionDep
) -> TaskRead:
    """Assignees can update status. Creators can edit personal tasks; managers may reassign.

    Completed/cancelled tasks retain notes and can only be archived or restored.
    """
    row = accessible(session, task_id, auth, writing=True)
    data = changes(body, required=("title", "priority", "status", "assignee_ids", "is_archived"))
    oversee = TASKS_OVERSEE in auth.permissions
    if not oversee and row.created_by_id != auth.user.id and set(data) - {"status"}:
        raise forbidden("only the task creator or manager can edit task details")
    if row.is_archived and set(data) - {"is_archived"}:
        raise conflict("restore the task before editing")
    if row.status in {"completed", "cancelled"} and set(data) - {"is_archived"}:
        raise conflict("closed tasks can only be archived")
    if data.get("is_archived") and data.get("status", row.status) not in {"completed", "cancelled"}:
        raise conflict("complete or cancel the task before archiving")
    if "assignee_ids" in data:
        ids = sorted(set(data["assignee_ids"]))
        if not ids:
            raise conflict("at least one assignee is required")
        if not oversee and ids != row.assignee_ids:
            raise forbidden("reassignment requires tasks.oversee")
        require_active_staff(session, ids, set(row.assignee_ids))
        row.assignees = [TaskAssignee(user_id=id) for id in ids]
    if {"linked_module", "linked_record_id"} & data.keys():
        validate_link(
            session,
            data.get("linked_module", row.linked_module),
            data.get("linked_record_id", row.linked_record_id),
            auth.permissions,
        )
    for key, value in data.items():
        if key != "assignee_ids":
            setattr(row, key, value)
    session.flush()
    record(session, request, auth, row, "updated", sorted(data))
    return TaskRead.model_validate(row)


@router.get(
    "/{task_id}/notes",
    summary="List task notes",
    responses={**ERRORS, **permission_responses(TASKS_READ)},
)
def list_notes(task_id: uuid.UUID, auth: Reader, session: SessionDep) -> list[TaskNoteRead]:
    """Read attributed append-only notes in chronological order."""
    accessible(session, task_id, auth)
    return [
        TaskNoteRead.model_validate(n)
        for n in session.scalars(
            select(TaskNote)
            .where(TaskNote.task_id == task_id)
            .order_by(TaskNote.recorded_at, TaskNote.id)
        )
    ]


@router.post(
    "/{task_id}/notes",
    status_code=201,
    summary="Append a task note",
    responses={**ERRORS, **permission_responses(TASKS_MANAGE)},
)
def add_note(
    task_id: uuid.UUID, body: TaskNoteCreate, auth: Manager, request: Request, session: SessionDep
) -> TaskNoteRead:
    """Append a note without rewriting prior discussion; restore archived tasks first."""
    row = accessible(session, task_id, auth, writing=True)
    if row.is_archived:
        raise conflict("task is archived")
    note = TaskNote(task_id=task_id, actor_id=auth.user.id, note=body.note)
    session.add(note)
    session.flush()
    record(session, request, auth, row, "note_added", ["note"])
    return TaskNoteRead.model_validate(note)
