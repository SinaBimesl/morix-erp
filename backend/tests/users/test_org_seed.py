"""seed-org creates the confirmed organisation structure (BR-ORG-1)."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.modules.users import cli
from app.modules.users.models import Department
from app.modules.users.org_seed import ORG_STRUCTURE

# docs/BUSINESS_REQUIREMENTS.md §1 and §1.2.
AREAS = {
    "Repair and Service",
    "Paint Department",
    "Customer Communication",
    "Production",
    "Warranty",
    "Management",
    "Accounting",
    "Sales",
    "CNC",
    "Purchasing",
    "Carpentry",
}
PAINT_UNITS = {"Equipment maintenance", "Resource supply", "Management"}


def _departments(sm: sessionmaker[Session]) -> dict[str, Department]:
    with sm() as session:
        return {d.code: d for d in session.scalars(select(Department))}


def test_seed_creates_the_confirmed_structure(
    sm: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["seed-org"]) == 0
    assert f"Created {len(ORG_STRUCTURE)} departments" in capsys.readouterr().out

    departments = _departments(sm)
    top_level = {d.name for d in departments.values() if d.parent_id is None}
    paint = departments["paint"]
    paint_units = {d.name for d in departments.values() if d.parent_id == paint.id}
    assert top_level == AREAS
    assert paint_units == PAINT_UNITS
    assert all(d.is_active for d in departments.values())

    with sm() as session:
        events = session.scalars(
            select(AuditEvent).where(AuditEvent.action == "department.created")
        ).all()
    assert len(events) == len(ORG_STRUCTURE)
    assert {e.details["via"] for e in events} == {"seed-org"}


def test_seed_is_idempotent(sm: sessionmaker[Session], capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["seed-org"]) == 0
    first = _departments(sm)
    capsys.readouterr()

    assert cli.main(["seed-org"]) == 0
    assert "Created 0 departments" in capsys.readouterr().out
    assert _departments(sm).keys() == first.keys()


def test_seed_never_changes_existing_departments(sm: sessionmaker[Session]) -> None:
    with sm() as session, session.begin():
        session.add(Department(code="paint", name="Finishing", is_active=False))

    assert cli.main(["seed-org"]) == 0

    departments = _departments(sm)
    assert departments["paint"].name == "Finishing"
    assert departments["paint"].is_active is False
    # Missing sub-units are still created under the existing department.
    assert departments["paint-resource-supply"].parent_id == departments["paint"].id
