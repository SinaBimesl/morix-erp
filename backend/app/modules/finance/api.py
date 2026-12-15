import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import raiseload

from app.core import audit
from app.core.crud import changes, client_ip, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict, not_found, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.customers.lookups import require_active_customer
from app.modules.finance.models import (
    MAX_AMOUNT,
    FinancialRecord,
    InvoiceLine,
    Payment,
    RecordKind,
    RecordStatus,
)
from app.modules.finance.money import Currency, convert_amount
from app.modules.finance.permissions import FINANCE_MANAGE, FINANCE_READ
from app.modules.finance.schemas import (
    Amount,
    ConversionRead,
    DraftUpdate,
    InvoiceCreate,
    LineWrite,
    PaymentCreate,
    PaymentRead,
    PaymentReverse,
    RecordCreate,
    RecordRead,
    RecordSummary,
    StatusUpdate,
)
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/finance/records", tags=["finance"])
Reader = Annotated[Auth, Depends(require(FINANCE_READ))]
Manager = Annotated[Auth, Depends(require(FINANCE_MANAGE))]
MISSING = error_response("Financial record not found.")
PAYMENT_MISSING = error_response("Financial record or payment not found.")


def _set_lines(record: FinancialRecord, lines: list[LineWrite]) -> None:
    total = sum((line.amount for line in lines), Decimal(0))
    if total > MAX_AMOUNT:
        raise unprocessable("invoice total exceeds the supported amount")
    del record.lines[len(lines) :]
    for index, line in enumerate(lines):
        if index < len(record.lines):
            record.lines[index].description = line.description
            record.lines[index].amount = line.amount
        else:
            record.lines.append(InvoiceLine(position=index + 1, **line.model_dump()))
    record.amount = total


@router.get(
    "/conversion",
    summary="Convert an explicit rial or toman amount",
    responses={
        **permission_responses(FINANCE_READ),
        422: unprocessable_response("USD cannot be exchanged for another currency"),
    },
)
def conversion(
    auth: Reader,
    amount: Amount,
    source_currency: Currency,
    target_currency: Currency,
) -> ConversionRead:
    """Return exact conversion using 1 IRT (Iranian toman) = 10 IRR. USD supports identity only."""
    try:
        converted = convert_amount(amount, source_currency, target_currency)
    except ValueError as exc:
        raise unprocessable(str(exc)) from None
    return ConversionRead(
        source_currency=source_currency,
        target_currency=target_currency,
        source_amount=amount,
        converted_amount=converted,
    )


@router.get("", summary="List financial records", responses=permission_responses(FINANCE_READ))
def list_records(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    kind: RecordKind | None = None,
    status: RecordStatus | None = None,
    customer_id: uuid.UUID | None = None,
) -> Page[RecordSummary]:
    """List invoices, expenses, and income newest first. Amounts use the record's currency."""
    stmt = (
        select(FinancialRecord)
        .options(raiseload(FinancialRecord.lines))
        .order_by(FinancialRecord.created_at.desc(), FinancialRecord.id)
    )
    if kind is not None:
        stmt = stmt.where(FinancialRecord.kind == kind)
    if status is not None:
        stmt = stmt.where(FinancialRecord.status == status)
    if customer_id is not None:
        stmt = stmt.where(FinancialRecord.customer_id == customer_id)
    return paginate(session, stmt, page, RecordSummary)


@router.get(
    "/{record_id}",
    summary="Get a financial record",
    responses={**permission_responses(FINANCE_READ), 404: MISSING},
)
def get_record(record_id: uuid.UUID, auth: Reader, session: SessionDep) -> RecordRead:
    """Get the document, invoice lines when applicable, and current payment balance."""
    return RecordRead.model_validate(
        get_or_404(session, FinancialRecord, record_id, "financial record")
    )


@router.post(
    "",
    status_code=201,
    summary="Create a draft invoice, expense, or income record",
    responses={
        **permission_responses(FINANCE_MANAGE),
        422: unprocessable_response("an invoice customer is unavailable or its total is too large"),
    },
)
def create_record(
    body: RecordCreate, auth: Manager, request: Request, session: SessionDep
) -> RecordRead:
    """Create a manual record in an explicit currency. Invoice total is the sum of its lines."""
    row = FinancialRecord(
        kind=body.kind,
        currency=body.currency,
        description=body.description,
        reference=body.reference,
        created_by_id=auth.user.id,
    )
    if isinstance(body, InvoiceCreate):
        require_active_customer(session, body.customer_id)
        row.customer_id = body.customer_id
        _set_lines(row, body.lines)
    else:
        row.amount = body.amount
    session.add(row)
    session.flush()
    audit.record(
        session,
        "financial_record.created",
        actor_id=auth.user.id,
        entity_type="financial_record",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"kind": row.kind, "currency": row.currency, "amount": str(row.amount)},
    )
    return RecordRead.model_validate(row)


@router.patch(
    "/{record_id}",
    summary="Edit a draft financial record",
    responses={
        **permission_responses(FINANCE_MANAGE),
        404: MISSING,
        409: error_response("Only draft financial records can be edited."),
        422: unprocessable_response(
            "a field is invalid for this record kind or total is too large"
        ),
    },
)
def update_draft(
    record_id: uuid.UUID, body: DraftUpdate, auth: Manager, request: Request, session: SessionDep
) -> RecordRead:
    """Edit draft details, replace invoice lines, or update an expense or income amount."""
    row = get_or_404(session, FinancialRecord, record_id, "financial record", for_update=True)
    if row.status != RecordStatus.DRAFT:
        raise conflict("only draft financial records can be edited")
    data = changes(body, required=("description", "amount", "lines"))
    fields = sorted(data)
    if ("amount" in data and row.kind == RecordKind.INVOICE) or (
        "lines" in data and row.kind != RecordKind.INVOICE
    ):
        raise unprocessable("invoices use lines and other records use amount")
    if body.lines is not None:
        _set_lines(row, body.lines)
        del data["lines"]
    for field, value in data.items():
        setattr(row, field, value)
    if fields:
        row.updated_at = utcnow()
    session.flush()
    audit.record(
        session,
        "financial_record.updated",
        actor_id=auth.user.id,
        entity_type="financial_record",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"fields": fields, "amount": str(row.amount)},
    )
    return RecordRead.model_validate(row)


@router.patch(
    "/{record_id}/status",
    summary="Open or void a financial record",
    responses={
        **permission_responses(FINANCE_MANAGE),
        404: MISSING,
        409: error_response("Invalid status change or the record still has net payments."),
    },
)
def update_status(
    record_id: uuid.UUID, body: StatusUpdate, auth: Manager, request: Request, session: SessionDep
) -> RecordRead:
    """Open a draft for payment or void a record whose net payments are zero."""
    row = get_or_404(session, FinancialRecord, record_id, "financial record", for_update=True)
    if row.status == body.status:
        return RecordRead.model_validate(row)
    if not row.permits(body.status):
        raise conflict("invalid financial status transition")
    before = row.status
    row.status = body.status
    session.flush()
    audit.record(
        session,
        "financial_record.status_changed",
        actor_id=auth.user.id,
        entity_type="financial_record",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"previous_status": before, "status": row.status},
    )
    return RecordRead.model_validate(row)


@router.get(
    "/{record_id}/payments",
    summary="List payments and reversals",
    responses={**permission_responses(FINANCE_READ), 404: MISSING},
)
def list_payments(
    record_id: uuid.UUID,
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[PaymentRead]:
    """List entries newest first. A reversal carries the ID of the original payment."""
    get_or_404(session, FinancialRecord, record_id, "financial record")
    stmt = (
        select(Payment)
        .where(Payment.record_id == record_id)
        .order_by(Payment.recorded_at.desc(), Payment.id)
    )
    return paginate(session, stmt, page, PaymentRead)


def _prior_payment(
    session: SessionDep, record_id: uuid.UUID, request_id: uuid.UUID
) -> Payment | None:
    return session.scalar(
        select(Payment).where(Payment.record_id == record_id, Payment.request_id == request_id)
    )


@router.post(
    "/{record_id}/payments",
    status_code=201,
    summary="Record an incoming or outgoing payment",
    responses={
        **permission_responses(FINANCE_MANAGE),
        404: MISSING,
        409: error_response(
            "The record is closed, payment exceeds its balance, or the ID is reused."
        ),
        422: unprocessable_response(
            "currency differs from the record or effective_at is in the future"
        ),
    },
)
def record_payment(
    record_id: uuid.UUID, body: PaymentCreate, auth: Manager, request: Request, session: SessionDep
) -> PaymentRead:
    """Apply a payment in the record's currency. Retrying the same request ID returns its result.

    Invoice and income payments are incoming. Expense payments are outgoing.
    """
    row = get_or_404(session, FinancialRecord, record_id, "financial record", for_update=True)
    if body.currency != row.currency:
        raise unprocessable("payment currency must match the financial record")
    prior = _prior_payment(session, record_id, body.request_id)
    if prior is not None:
        if prior.reverses_id is not None or (prior.amount, prior.reference, prior.effective_at) != (
            body.amount,
            body.reference,
            body.effective_at,
        ):
            raise conflict("payment request ID already used")
        return PaymentRead.model_validate(prior)
    if row.status != RecordStatus.OPEN or body.amount > row.balance:
        raise conflict("payment requires an open record with sufficient balance")
    if body.effective_at is not None and body.effective_at > utcnow():
        raise unprocessable("effective_at cannot be in the future")
    row.paid_amount += body.amount
    payment = Payment(
        record_id=record_id,
        request_id=body.request_id,
        amount=body.amount,
        reference=body.reference,
        effective_at=body.effective_at,
        recorded_by_id=auth.user.id,
    )
    session.add(payment)
    session.flush()
    audit.record(
        session,
        "payment.recorded",
        actor_id=auth.user.id,
        entity_type="payment",
        entity_id=payment.id,
        ip_address=client_ip(request),
        details={
            "record_id": str(record_id),
            "amount": str(payment.amount),
            "currency": row.currency,
        },
    )
    return PaymentRead.model_validate(payment)


@router.post(
    "/{record_id}/payments/{payment_id}/reversals",
    status_code=201,
    summary="Reverse an existing payment",
    responses={
        **permission_responses(FINANCE_MANAGE),
        404: PAYMENT_MISSING,
        409: error_response("The payment cannot be reversed or the request ID is reused."),
    },
)
def reverse_payment(
    record_id: uuid.UUID,
    payment_id: uuid.UUID,
    body: PaymentReverse,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> PaymentRead:
    """Append one full reversal to a payment. Retrying the same request ID returns its result."""
    row = get_or_404(session, FinancialRecord, record_id, "financial record", for_update=True)
    payment = session.get(Payment, payment_id)
    if payment is None or payment.record_id != record_id:
        raise not_found("payment")
    prior = _prior_payment(session, record_id, body.request_id)
    if prior is not None:
        if prior.reverses_id != payment_id or prior.reason != body.reason:
            raise conflict("payment request ID already used")
        return PaymentRead.model_validate(prior)
    reversed_id = session.scalar(select(Payment.id).where(Payment.reverses_id == payment_id))
    if (
        row.status != RecordStatus.OPEN
        or payment.reverses_id is not None
        or reversed_id is not None
    ):
        raise conflict("payment cannot be reversed")
    row.paid_amount -= payment.amount
    reversal = Payment(
        record_id=record_id,
        request_id=body.request_id,
        amount=payment.amount,
        reverses_id=payment_id,
        reason=body.reason,
        recorded_by_id=auth.user.id,
    )
    session.add(reversal)
    session.flush()
    audit.record(
        session,
        "payment.reversed",
        actor_id=auth.user.id,
        entity_type="payment",
        entity_id=reversal.id,
        ip_address=client_ip(request),
        details={
            "record_id": str(record_id),
            "payment_id": str(payment_id),
            "amount": str(reversal.amount),
        },
    )
    return PaymentRead.model_validate(reversal)
