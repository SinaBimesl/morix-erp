import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.customers.lookups import require_active_customer
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.warranty.models import (
    ClaimStatus,
    WarrantyClaim,
    WarrantyCoverage,
    WarrantyInquiry,
)
from app.modules.warranty.permissions import WARRANTY_MANAGE, WARRANTY_READ, WARRANTY_REVIEW
from app.modules.warranty.schemas import ClaimAdvance, ClaimCreate, ClaimRead, CoverageArchive

router = APIRouter(prefix="/warranty-claims", tags=["warranty"])
Reader = Annotated[Auth, Depends(require(WARRANTY_READ))]
Manager = Annotated[Auth, Depends(require(WARRANTY_MANAGE))]
Reviewer = Annotated[Auth, Depends(require(WARRANTY_REVIEW))]
MISSING = error_response("Warranty claim not found.")


@router.get("", summary="List warranty claims", responses=permission_responses(WARRANTY_READ))
def list_claims(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    include_archived: bool = False,
    status: ClaimStatus | None = None,
    customer_id: uuid.UUID | None = None,
) -> Page[ClaimRead]:
    """List claims newest first, optionally filtered by customer or workflow status."""
    stmt = select(WarrantyClaim).order_by(WarrantyClaim.created_at.desc(), WarrantyClaim.id)
    if not include_archived:
        stmt = stmt.where(WarrantyClaim.is_archived.is_(False))
    if status is not None:
        stmt = stmt.where(WarrantyClaim.status == status)
    if customer_id is not None:
        stmt = stmt.where(WarrantyClaim.customer_id == customer_id)
    return paginate(session, stmt, page, ClaimRead)


@router.get(
    "/{claim_id}",
    summary="Get warranty claim",
    responses={**permission_responses(WARRANTY_READ), 404: MISSING},
)
def get_claim(claim_id: uuid.UUID, auth: Reader, session: SessionDep) -> ClaimRead:
    """Get the submission, reviewer, and manual decision for a claim."""
    return ClaimRead.model_validate(get_or_404(session, WarrantyClaim, claim_id, "warranty claim"))


@router.post(
    "",
    status_code=201,
    summary="Submit a warranty claim",
    responses={
        **permission_responses(WARRANTY_MANAGE),
        422: unprocessable_response(
            "a customer, category, linked inquiry or coverage is unavailable or mismatched"
        ),
    },
)
def submit_claim(
    body: ClaimCreate, auth: Manager, request: Request, session: SessionDep
) -> ClaimRead:
    """Record a claim for staff review. An optional inquiry must match its customer and category."""
    require_active_customer(session, body.customer_id)
    require_active(session, CatalogKind.WARRANTY_CATEGORY, body.category_id)
    if body.inquiry_id is not None:
        inquiry = session.get(WarrantyInquiry, body.inquiry_id, with_for_update={"read": True})
        if inquiry is None or (
            inquiry.customer_id != body.customer_id or inquiry.category_id != body.category_id
        ):
            raise unprocessable("linked inquiry must match the claim customer and category")
    if body.coverage_id is not None:
        coverage = session.get(WarrantyCoverage, body.coverage_id, with_for_update={"read": True})
        if (
            coverage is None
            or coverage.is_archived
            or (
                coverage.customer_id != body.customer_id or coverage.category_id != body.category_id
            )
        ):
            raise unprocessable("coverage must be active and match the claim customer and category")
    row = WarrantyClaim(**body.model_dump(), submitted_by_id=auth.user.id)
    session.add(row)
    session.flush()
    audit.record(
        session,
        "warranty_claim.submitted",
        actor_id=auth.user.id,
        entity_type="warranty_claim",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"customer_id": str(row.customer_id), "category_id": str(row.category_id)},
    )
    return ClaimRead.model_validate(row)


@router.patch(
    "/{claim_id}",
    summary="Review or decide a warranty claim",
    responses={
        **permission_responses(WARRANTY_REVIEW),
        404: MISSING,
        409: error_response("The claim status change is invalid or the decision is final."),
        422: unprocessable_response("a decision reason is missing or supplied during review"),
    },
)
def advance_claim(
    claim_id: uuid.UUID, body: ClaimAdvance, auth: Reviewer, request: Request, session: SessionDep
) -> ClaimRead:
    """Start review of a submitted claim, then approve or reject with a reason.

    Staff determine eligibility. A recorded decision is final through this API.
    Retrying the current status with the same reason returns the existing result.
    """
    row = get_or_404(session, WarrantyClaim, claim_id, "warranty claim", for_update=True)
    if row.status == body.status and row.decision_reason == body.decision_reason:
        return ClaimRead.model_validate(row)
    if not row.permits(body.status):
        raise conflict("invalid warranty claim status transition")
    before = row.status
    if body.status == ClaimStatus.IN_REVIEW:
        if body.decision_reason is not None:
            raise unprocessable("decision_reason is only for approval or rejection")
        row.reviewed_by_id = auth.user.id
        row.reviewed_at = utcnow()
    else:
        if body.decision_reason is None:
            raise unprocessable("decision_reason is required")
        row.decided_by_id = auth.user.id
        row.decided_at = utcnow()
        row.decision_reason = body.decision_reason
    row.status = body.status
    session.flush()
    audit.record(
        session,
        "warranty_claim.advanced",
        actor_id=auth.user.id,
        entity_type="warranty_claim",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"previous_status": before, "status": row.status},
    )
    return ClaimRead.model_validate(row)


@router.patch(
    "/{claim_id}/archive",
    summary="Archive or restore a warranty claim",
    responses={
        **permission_responses(WARRANTY_REVIEW),
        404: MISSING,
        409: error_response("Only decided claims can be archived."),
    },
)
def archive_claim(
    claim_id: uuid.UUID,
    body: CoverageArchive,
    auth: Reviewer,
    request: Request,
    session: SessionDep,
) -> ClaimRead:
    """Archive final decisions without changing their outcome, actor, reason or references."""
    row = get_or_404(session, WarrantyClaim, claim_id, "warranty claim", for_update=True)
    if body.is_archived and row.status not in {ClaimStatus.APPROVED, ClaimStatus.REJECTED}:
        raise conflict("decide the claim before archiving")
    if row.is_archived != body.is_archived:
        row.is_archived = body.is_archived
        audit.record(
            session,
            "warranty_claim.archive_changed",
            actor_id=auth.user.id,
            entity_type="warranty_claim",
            entity_id=row.id,
            ip_address=client_ip(request),
            details={"is_archived": row.is_archived},
        )
        session.flush()
    return ClaimRead.model_validate(row)
