from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import union_all

from app.core.db import SessionDep
from app.modules.production import queries as production
from app.modules.purchasing import queries as purchasing
from app.modules.repairs import queries as repairs
from app.modules.reporting.permissions import REPORTS_READ
from app.modules.sales import queries as sales
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/reports", tags=["reporting"])
Reader = Annotated[Auth, Depends(require(REPORTS_READ))]


class WorkloadRead(BaseModel):
    repairs: dict[str, int]
    purchasing: dict[str, int]
    production: dict[str, int]
    sales: dict[str, int]


@router.get(
    "/workload",
    summary="Get operational order counts",
    responses=permission_responses(REPORTS_READ),
)
def workload(auth: Reader, session: SessionDep) -> WorkloadRead:
    """Count repair, purchase, production and sales orders by status in one database snapshot.

    Statuses with no orders are omitted. Counts include closed orders.
    """
    sources = union_all(
        repairs.order_counts(),
        purchasing.order_counts(),
        production.order_counts(),
        sales.order_counts(),
    )
    counts: dict[str, dict[str, int]] = {
        "repairs": {},
        "purchasing": {},
        "production": {},
        "sales": {},
    }
    for source, status, total in session.execute(sources):
        counts[source][status] = total
    return WorkloadRead.model_validate(counts)
