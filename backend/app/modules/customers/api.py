import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import changes, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.core.schemas import DatabaseText
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.customers.models import Customer
from app.modules.customers.permissions import CUSTOMERS_MANAGE, CUSTOMERS_READ
from app.modules.customers.schemas import CustomerCreate, CustomerRead, CustomerUpdate
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/customers", tags=["customers"])
Reader = Annotated[Auth, Depends(require(CUSTOMERS_READ))]
Manager = Annotated[Auth, Depends(require(CUSTOMERS_MANAGE))]
MISSING = error_response("Customer not found.")
CONFLICT = error_response("The selected reference changed concurrently. Retry the request.")


@router.get("", summary="List customers", responses=permission_responses(CUSTOMERS_READ))
def list_customers(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    q: Annotated[DatabaseText | None, Query(max_length=100)] = None,
    include_inactive: bool = False,
) -> Page[CustomerRead]:
    """List customers by display name and ID, with optional name search and inactive rows."""
    stmt = select(Customer).order_by(Customer.display_name, Customer.id)
    if not include_inactive:
        stmt = stmt.where(Customer.is_active)
    if q and q.strip():
        stmt = stmt.where(Customer.display_name.icontains(q.strip(), autoescape=True))
    return paginate(session, stmt, page, CustomerRead)


@router.get(
    "/{customer_id}",
    summary="Get a customer",
    responses={**permission_responses(CUSTOMERS_READ), 404: MISSING},
)
def get_customer(customer_id: uuid.UUID, auth: Reader, session: SessionDep) -> CustomerRead:
    """Get an internal customer record by ID, including an inactive record."""
    return CustomerRead.model_validate(get_or_404(session, Customer, customer_id, "customer"))


@router.post(
    "",
    status_code=201,
    summary="Create a customer",
    responses={
        **permission_responses(CUSTOMERS_MANAGE),
        409: CONFLICT,
        422: unprocessable_response("the selected contact channel is unavailable"),
    },
)
def create_customer(
    body: CustomerCreate, auth: Manager, request: Request, session: SessionDep
) -> CustomerRead:
    """Create an internal customer record with an optional contact method."""
    if body.contact_channel_id is not None:
        require_active(session, CatalogKind.CONTACT_CHANNEL, body.contact_channel_id)
    row = Customer(**body.model_dump())
    session.add(row)
    flush_or_conflict(session, "contact channel changed concurrently")
    audit.record(
        session,
        "customer.created",
        actor_id=auth.user.id,
        entity_type="customer",
        entity_id=row.id,
        ip_address=client_ip(request),
    )
    return CustomerRead.model_validate(row)


@router.patch(
    "/{customer_id}",
    summary="Update a customer",
    responses={
        **permission_responses(CUSTOMERS_MANAGE),
        404: MISSING,
        409: CONFLICT,
        422: unprocessable_response(
            "the selected contact channel is unavailable or display_name or is_active is null"
        ),
    },
)
def update_customer(
    customer_id: uuid.UUID,
    body: CustomerUpdate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> CustomerRead:
    """Update supplied fields or deactivate the customer to keep their history."""
    row = get_or_404(session, Customer, customer_id, "customer", for_update=True)
    data = changes(body, required=("display_name", "is_active"))
    if (channel_id := data.get("contact_channel_id")) is not None:
        require_active(session, CatalogKind.CONTACT_CHANNEL, channel_id)
    for field, value in data.items():
        setattr(row, field, value)
    flush_or_conflict(session, "contact channel changed concurrently")
    audit.record(
        session,
        "customer.updated",
        actor_id=auth.user.id,
        entity_type="customer",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"fields": sorted(data)},
    )
    return CustomerRead.model_validate(row)
