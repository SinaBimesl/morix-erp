import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, get_or_404
from app.core.db import SessionDep
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.customers.lookups import require_active_customer
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.warranty.models import WarrantyCoverage
from app.modules.warranty.permissions import WARRANTY_CONFIGURE, WARRANTY_READ
from app.modules.warranty.schemas import CoverageArchive, CoverageCreate, CoverageRead

router = APIRouter(prefix="/warranty-coverages", tags=["warranty"])
Reader = Annotated[Auth, Depends(require(WARRANTY_READ))]
Manager = Annotated[Auth, Depends(require(WARRANTY_CONFIGURE))]
MISSING = error_response("Warranty coverage not found.")


@router.get(
    "", summary="List configured warranty coverage", responses=permission_responses(WARRANTY_READ)
)
def list_coverages(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    customer_id: uuid.UUID | None = None,
    include_archived: bool = False,
) -> Page[CoverageRead]:
    """List staff-configured coverage newest first, optionally by customer."""
    stmt = select(WarrantyCoverage).order_by(
        WarrantyCoverage.created_at.desc(), WarrantyCoverage.id
    )
    if customer_id is not None:
        stmt = stmt.where(WarrantyCoverage.customer_id == customer_id)
    if not include_archived:
        stmt = stmt.where(~WarrantyCoverage.is_archived)
    return paginate(session, stmt, page, CoverageRead)


@router.get(
    "/{coverage_id}",
    summary="Get warranty coverage",
    responses={**permission_responses(WARRANTY_READ), 404: MISSING},
)
def get_coverage(coverage_id: uuid.UUID, auth: Reader, session: SessionDep) -> CoverageRead:
    """Read the exact manually entered terms and UTC validity period."""
    return CoverageRead.model_validate(
        get_or_404(session, WarrantyCoverage, coverage_id, "warranty coverage")
    )


@router.post(
    "",
    status_code=201,
    summary="Configure warranty coverage and validity",
    responses={
        **permission_responses(WARRANTY_CONFIGURE),
        422: unprocessable_response("customer or category is unavailable or dates are invalid"),
    },
)
def configure_coverage(
    body: CoverageCreate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> CoverageRead:
    """Record explicit coverage for an item and customer with a start and end time.

    Terms are immutable. Archive a superseded record and configure a replacement.
    Staff determine claim entitlement using the recorded terms.
    """
    require_active_customer(session, body.customer_id)
    require_active(session, CatalogKind.WARRANTY_CATEGORY, body.category_id)
    row = WarrantyCoverage(**body.model_dump(), configured_by_id=auth.user.id)
    session.add(row)
    session.flush()
    audit.record(
        session,
        "warranty_coverage.configured",
        actor_id=auth.user.id,
        entity_type="warranty_coverage",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"customer_id": str(row.customer_id), "category_id": str(row.category_id)},
    )
    return CoverageRead.model_validate(row)


@router.patch(
    "/{coverage_id}",
    summary="Archive or restore warranty coverage",
    responses={**permission_responses(WARRANTY_CONFIGURE), 404: MISSING},
)
def archive_coverage(
    coverage_id: uuid.UUID,
    body: CoverageArchive,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> CoverageRead:
    """Change archive visibility while retaining the original terms and validity."""
    row = get_or_404(session, WarrantyCoverage, coverage_id, "warranty coverage", for_update=True)
    row.is_archived = body.is_archived
    session.flush()
    audit.record(
        session,
        "warranty_coverage.archived",
        actor_id=auth.user.id,
        entity_type="warranty_coverage",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"is_archived": row.is_archived},
    )
    return CoverageRead.model_validate(row)
