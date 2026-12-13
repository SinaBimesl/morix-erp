import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import exists, select

from app.core import audit
from app.core.crud import changes, check_parent, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict, not_found, unprocessable
from app.core.locks import transaction_lock
from app.core.openapi import error_response, unprocessable_response
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.users.models import Department, Team, TeamMember, User
from app.modules.users.permissions import ORG_MANAGE, ORG_READ
from app.modules.users.schemas import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    TeamCreate,
    TeamMemberSet,
    TeamRead,
    TeamUpdate,
)

router = APIRouter(tags=["organisation"])

Reader = Annotated[Auth, Depends(require(ORG_READ))]
Manager = Annotated[Auth, Depends(require(ORG_MANAGE))]

DEPARTMENT_MISSING = error_response("Department not found.")
TEAM_MISSING = error_response("Team not found.")
TEAM_NAME_CONFLICT = error_response("A team with this name already exists in the department.")


# --- departments ----------------------------------------------------------


@router.get("/departments", summary="List departments", responses=permission_responses(ORG_READ))
def list_departments(
    auth: Reader, session: SessionDep, include_inactive: bool = False
) -> list[DepartmentRead]:
    """Return a flat list ordered by code. Inactive departments are omitted by default."""
    stmt = select(Department).order_by(Department.code)
    if not include_inactive:
        stmt = stmt.where(Department.is_active)
    return [DepartmentRead.model_validate(d) for d in session.scalars(stmt)]


@router.post(
    "/departments",
    status_code=status.HTTP_201_CREATED,
    summary="Create a department",
    responses={
        **permission_responses(ORG_MANAGE),
        409: error_response("Department code is already in use."),
        422: unprocessable_response("the parent department ID is unknown"),
    },
)
def create_department(
    body: DepartmentCreate, auth: Manager, request: Request, session: SessionDep
) -> DepartmentRead:
    """Create a department, optionally under an existing parent department."""
    if session.scalar(select(Department.id).where(Department.code == body.code)):
        raise conflict("department code already exists")
    check_parent(session, Department, None, body.parent_id, "department")
    department = Department(**body.model_dump())
    session.add(department)
    flush_or_conflict(session, "department code already exists")
    audit.record(
        session,
        "department.created",
        actor_id=auth.user.id,
        entity_type="department",
        entity_id=department.id,
        ip_address=client_ip(request),
        details={"code": department.code},
    )
    return DepartmentRead.model_validate(department)


@router.get(
    "/departments/{department_id}",
    summary="Get a department",
    responses={**permission_responses(ORG_READ), 404: DEPARTMENT_MISSING},
)
def get_department(department_id: uuid.UUID, auth: Reader, session: SessionDep) -> DepartmentRead:
    """Get a department by ID, including its parent ID when present."""
    return DepartmentRead.model_validate(
        get_or_404(session, Department, department_id, "department")
    )


@router.patch(
    "/departments/{department_id}",
    summary="Update a department",
    responses={
        **permission_responses(ORG_MANAGE),
        404: DEPARTMENT_MISSING,
        422: unprocessable_response(
            "the parent is unknown, the move creates a cycle, or name or is_active is null"
        ),
    },
)
def update_department(
    department_id: uuid.UUID,
    body: DepartmentUpdate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> DepartmentRead:
    """Update supplied department fields. Send null for parent_id to move it to the root."""
    transaction_lock(session, "tree:departments")
    department = get_or_404(session, Department, department_id, "department")
    data = changes(body, required=("name", "is_active"))
    if "parent_id" in data:
        check_parent(session, Department, department, data["parent_id"], "department")
    for field, value in data.items():
        setattr(department, field, value)
    audit.record(
        session,
        "department.updated",
        actor_id=auth.user.id,
        entity_type="department",
        entity_id=department.id,
        ip_address=client_ip(request),
        details={"fields": sorted(data)},
    )
    return DepartmentRead.model_validate(department)


@router.delete(
    "/departments/{department_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a department",
    responses={
        **permission_responses(ORG_MANAGE),
        404: DEPARTMENT_MISSING,
        409: error_response("The department still has sub-departments, users, or teams."),
    },
)
def delete_department(
    department_id: uuid.UUID, auth: Manager, request: Request, session: SessionDep
) -> None:
    """Delete an unused department. Deactivate it instead if anything refers to it."""
    transaction_lock(session, "tree:departments")
    department = get_or_404(session, Department, department_id, "department")
    for column, what in (
        (Department.parent_id, "sub-departments"),
        (User.department_id, "users"),
        (Team.department_id, "teams"),
    ):
        if session.scalar(select(exists().where(column == department.id))):
            raise conflict(f"department still has {what}; deactivate it instead")
    audit.record(
        session,
        "department.deleted",
        actor_id=auth.user.id,
        entity_type="department",
        entity_id=department.id,
        ip_address=client_ip(request),
        details={"code": department.code},
    )
    session.delete(department)


# --- teams ----------------------------------------------------------------


def _check_team_department(session: SessionDep, department_id: uuid.UUID) -> None:
    if session.get(Department, department_id) is None:
        raise unprocessable("unknown department_id")


def _check_team_name(
    session: SessionDep, team: Team | None, department_id: uuid.UUID, name: str
) -> None:
    if session.scalar(
        select(Team.id).where(
            Team.department_id == department_id,
            Team.name == name,
            Team.id != (team.id if team else None),
        )
    ):
        raise conflict("a team with this name already exists in the department")


@router.get("/teams", summary="List teams", responses=permission_responses(ORG_READ))
def list_teams(
    auth: Reader,
    session: SessionDep,
    department_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    include_inactive: bool = False,
) -> list[TeamRead]:
    """Return teams and their members, ordered by team name.

    Filter by department or member user ID. Inactive teams are omitted by default.
    """
    stmt = select(Team).order_by(Team.name)
    if department_id is not None:
        stmt = stmt.where(Team.department_id == department_id)
    if user_id is not None:
        stmt = stmt.where(
            Team.id.in_(select(TeamMember.team_id).where(TeamMember.user_id == user_id))
        )
    if not include_inactive:
        stmt = stmt.where(Team.is_active)
    return [TeamRead.model_validate(t) for t in session.scalars(stmt)]


@router.post(
    "/teams",
    status_code=status.HTTP_201_CREATED,
    summary="Create a team",
    responses={
        **permission_responses(ORG_MANAGE),
        409: TEAM_NAME_CONFLICT,
        422: unprocessable_response("the department ID is unknown"),
    },
)
def create_team(body: TeamCreate, auth: Manager, request: Request, session: SessionDep) -> TeamRead:
    """Create an empty team in an existing department."""
    _check_team_department(session, body.department_id)
    _check_team_name(session, None, body.department_id, body.name)
    team = Team(**body.model_dump(), members=[])
    session.add(team)
    flush_or_conflict(session, "a team with this name already exists in the department")
    audit.record(
        session,
        "team.created",
        actor_id=auth.user.id,
        entity_type="team",
        entity_id=team.id,
        ip_address=client_ip(request),
        details={"name": team.name},
    )
    return TeamRead.model_validate(team)


@router.get(
    "/teams/{team_id}",
    summary="Get a team",
    responses={**permission_responses(ORG_READ), 404: TEAM_MISSING},
)
def get_team(team_id: uuid.UUID, auth: Reader, session: SessionDep) -> TeamRead:
    """Get a team by ID, including its members and their lead flags."""
    return TeamRead.model_validate(get_or_404(session, Team, team_id, "team"))


@router.patch(
    "/teams/{team_id}",
    summary="Update a team",
    responses={
        **permission_responses(ORG_MANAGE),
        404: TEAM_MISSING,
        409: TEAM_NAME_CONFLICT,
        422: unprocessable_response(
            "the department ID is unknown or department_id, name or is_active is null"
        ),
    },
)
def update_team(
    team_id: uuid.UUID, body: TeamUpdate, auth: Manager, request: Request, session: SessionDep
) -> TeamRead:
    """Update supplied team fields, including moving the team to a different department."""
    team = get_or_404(session, Team, team_id, "team")
    data = changes(body, required=("department_id", "name", "is_active"))
    if "department_id" in data:
        _check_team_department(session, data["department_id"])
    if "department_id" in data or "name" in data:
        _check_team_name(
            session,
            team,
            data.get("department_id", team.department_id),
            data.get("name", team.name),
        )
    for field, value in data.items():
        setattr(team, field, value)
    flush_or_conflict(session, "a team with this name already exists in the department")
    audit.record(
        session,
        "team.updated",
        actor_id=auth.user.id,
        entity_type="team",
        entity_id=team.id,
        ip_address=client_ip(request),
        details={"fields": sorted(data)},
    )
    return TeamRead.model_validate(team)


@router.delete(
    "/teams/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a team",
    responses={**permission_responses(ORG_MANAGE), 404: TEAM_MISSING},
)
def delete_team(team_id: uuid.UUID, auth: Manager, request: Request, session: SessionDep) -> None:
    """Delete the team and its memberships."""
    team = get_or_404(session, Team, team_id, "team")
    audit.record(
        session,
        "team.deleted",
        actor_id=auth.user.id,
        entity_type="team",
        entity_id=team.id,
        ip_address=client_ip(request),
        details={"name": team.name},
    )
    session.delete(team)


@router.put(
    "/teams/{team_id}/members/{user_id}",
    summary="Set team membership",
    responses={
        **permission_responses(ORG_MANAGE),
        404: TEAM_MISSING,
        409: error_response("Team membership changed concurrently. Retry the request."),
        422: unprocessable_response("the user ID is unknown"),
    },
)
def set_team_member(
    team_id: uuid.UUID,
    user_id: uuid.UUID,
    body: TeamMemberSet,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> TeamRead:
    """Add a user to the team, or update their lead flag."""
    team = get_or_404(session, Team, team_id, "team")
    if session.get(User, user_id) is None:
        raise unprocessable("unknown user_id")
    member = next((m for m in team.members if m.user_id == user_id), None)
    if member is None:
        team.members.append(TeamMember(user_id=user_id, is_lead=body.is_lead))
    else:
        member.is_lead = body.is_lead
    flush_or_conflict(session, "membership changed concurrently; retry")
    audit.record(
        session,
        "team.member_set",
        actor_id=auth.user.id,
        entity_type="team",
        entity_id=team.id,
        ip_address=client_ip(request),
        details={"user_id": str(user_id), "is_lead": body.is_lead},
    )
    return TeamRead.model_validate(team)


@router.delete(
    "/teams/{team_id}/members/{user_id}",
    summary="Remove a team member",
    responses={
        **permission_responses(ORG_MANAGE),
        404: error_response("Team or membership not found."),
    },
)
def remove_team_member(
    team_id: uuid.UUID, user_id: uuid.UUID, auth: Manager, request: Request, session: SessionDep
) -> TeamRead:
    """Remove a user's membership and return the updated team."""
    team = get_or_404(session, Team, team_id, "team")
    member = next((m for m in team.members if m.user_id == user_id), None)
    if member is None:
        raise not_found("team member")
    team.members.remove(member)
    audit.record(
        session,
        "team.member_removed",
        actor_id=auth.user.id,
        entity_type="team",
        entity_id=team.id,
        ip_address=client_ip(request),
        details={"user_id": str(user_id)},
    )
    return TeamRead.model_validate(team)
