"""The confirmed organisation structure, as departments.

Source: docs/BUSINESS_REQUIREMENTS.md §1 (the eleven areas of the business
diagram) and §1.2 (the Paint Department's three sub-units). English names
follow the glossary in docs/DOMAIN_MODEL.md.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import audit
from app.core.locks import transaction_lock
from app.modules.users.models import Department


@dataclass(frozen=True)
class Unit:
    code: str
    name: str
    parent: str | None = None


ORG_STRUCTURE: tuple[Unit, ...] = (
    Unit("repair-service", "Repair and Service"),
    Unit("paint", "Paint Department"),
    Unit("paint-equipment-maintenance", "Equipment maintenance", parent="paint"),
    Unit("paint-resource-supply", "Resource supply", parent="paint"),
    Unit("paint-management", "Management", parent="paint"),
    Unit("customer-communication", "Customer Communication"),
    Unit("production", "Production"),
    Unit("warranty", "Warranty"),
    Unit("management", "Management"),
    Unit("accounting", "Accounting"),
    Unit("sales", "Sales"),
    Unit("cnc", "CNC"),
    Unit("purchasing", "Purchasing"),
    Unit("carpentry", "Carpentry"),
)


def seed_org(session: Session) -> list[str]:
    """Create the departments that do not exist yet; return the codes created.

    Departments are matched by code. An existing department is never changed,
    so a re-run cannot undo edits made through the API.
    """
    transaction_lock(session, "tree:departments")
    existing = {
        code: dept_id for code, dept_id in session.execute(select(Department.code, Department.id))
    }
    created = []
    for unit in ORG_STRUCTURE:  # parents come before their children
        if unit.code in existing:
            continue
        department = Department(
            code=unit.code,
            name=unit.name,
            parent_id=existing[unit.parent] if unit.parent else None,
        )
        session.add(department)
        session.flush()
        existing[unit.code] = department.id
        created.append(unit.code)
        audit.record(
            session,
            "department.created",
            entity_type="department",
            entity_id=department.id,
            details={"code": unit.code, "via": "seed-org"},
        )
    return created
