import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import changes, client_ip, get_or_404
from app.core.db import SessionDep
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.customers.lookups import require_active_customer
from app.modules.users.deps import Auth, permission_responses, require
from app.modules.warranty.models import WarrantyInquiry
from app.modules.warranty.permissions import WARRANTY_MANAGE, WARRANTY_READ
from app.modules.warranty.schemas import InquiryCreate, InquiryRead, InquiryUpdate

router = APIRouter(prefix="/warranty-inquiries", tags=["warranty"])
Reader = Annotated[Auth, Depends(require(WARRANTY_READ))]
Manager = Annotated[Auth, Depends(require(WARRANTY_MANAGE))]
MISSING = error_response("Warranty inquiry not found.")


@router.get("", summary="List warranty inquiries", responses=permission_responses(WARRANTY_READ))
def list_inquiries(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    customer_id: uuid.UUID | None = None,
    include_archived: bool = False,
) -> Page[InquiryRead]:
    """List inquiries newest first, with optional customer filtering and archived entries."""
    stmt = select(WarrantyInquiry).order_by(WarrantyInquiry.created_at.desc(), WarrantyInquiry.id)
    if customer_id is not None:
        stmt = stmt.where(WarrantyInquiry.customer_id == customer_id)
    if not include_archived:
        stmt = stmt.where(~WarrantyInquiry.is_archived)
    return paginate(session, stmt, page, InquiryRead)


@router.get(
    "/{inquiry_id}",
    summary="Get a warranty inquiry",
    responses={**permission_responses(WARRANTY_READ), 404: MISSING},
)
def get_inquiry(inquiry_id: uuid.UUID, auth: Reader, session: SessionDep) -> InquiryRead:
    """Get the captured question and its related customer and category IDs."""
    return InquiryRead.model_validate(
        get_or_404(session, WarrantyInquiry, inquiry_id, "warranty inquiry")
    )


@router.post(
    "",
    status_code=201,
    summary="Capture a warranty inquiry",
    responses={
        **permission_responses(WARRANTY_MANAGE),
        422: unprocessable_response("the selected customer or warranty category is unavailable"),
    },
)
def create_inquiry(
    body: InquiryCreate, auth: Manager, request: Request, session: SessionDep
) -> InquiryRead:
    """Capture a customer's question for staff follow-up. Eligibility is determined separately."""
    require_active_customer(session, body.customer_id)
    require_active(session, CatalogKind.WARRANTY_CATEGORY, body.category_id)
    row = WarrantyInquiry(**body.model_dump())
    session.add(row)
    session.flush()
    audit.record(
        session,
        "warranty_inquiry.created",
        actor_id=auth.user.id,
        entity_type="warranty_inquiry",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"customer_id": str(row.customer_id), "category_id": str(row.category_id)},
    )
    return InquiryRead.model_validate(row)


@router.patch(
    "/{inquiry_id}",
    summary="Update a warranty inquiry",
    responses={
        **permission_responses(WARRANTY_MANAGE),
        404: MISSING,
        422: unprocessable_response("the summary or archive flag is null"),
    },
)
def update_inquiry(
    inquiry_id: uuid.UUID, body: InquiryUpdate, auth: Manager, request: Request, session: SessionDep
) -> InquiryRead:
    """Update the question or archive it to retain its history."""
    row = get_or_404(session, WarrantyInquiry, inquiry_id, "warranty inquiry", for_update=True)
    data = changes(body, required=("summary", "is_archived"))
    for field, value in data.items():
        setattr(row, field, value)
    session.flush()
    audit.record(
        session,
        "warranty_inquiry.updated",
        actor_id=auth.user.id,
        entity_type="warranty_inquiry",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"fields": sorted(data)},
    )
    return InquiryRead.model_validate(row)
