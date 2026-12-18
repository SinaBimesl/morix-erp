import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.modules.documents.models import InvoicePresentation, InvoiceTemplate, TemplateVersion
from app.modules.documents.permissions import DOCUMENTS_MANAGE, DOCUMENTS_READ
from app.modules.documents.schemas import (
    PresentationRead,
    PresentationSave,
    TemplateCreate,
    TemplateRead,
    TemplateUpdate,
)
from app.modules.finance.links import lock_invoice
from app.modules.finance.permissions import FINANCE_MANAGE, FINANCE_READ
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(tags=["invoice layouts"])
Reader = Annotated[Auth, Depends(require(DOCUMENTS_READ))]
Manager = Annotated[Auth, Depends(require(DOCUMENTS_MANAGE))]
FinanceReader = Annotated[Auth, Depends(require(FINANCE_READ))]
FinanceManager = Annotated[Auth, Depends(require(FINANCE_MANAGE))]
ERRORS = {
    404: error_response("Template or invoice not found."),
    409: error_response("Revision conflict or record is not an invoice."),
    422: unprocessable_response("the layout or template version is invalid"),
}


def read_template(session, row):
    version = session.scalar(
        select(TemplateVersion).where(
            TemplateVersion.template_id == row.id, TemplateVersion.version == row.version
        )
    )
    return TemplateRead(
        id=row.id,
        name=row.name,
        version=row.version,
        version_id=version.id,
        layout=version.layout,
        is_archived=row.is_archived,
    )


def record(session, request, auth, action, entity, row):
    audit.record(
        session,
        action,
        actor_id=auth.user.id,
        entity_type=entity,
        entity_id=row.id,
        ip_address=client_ip(request),
    )


@router.get(
    "/invoice-templates",
    summary="List invoice layout templates",
    responses=permission_responses(DOCUMENTS_READ),
)
def list_templates(
    auth: Reader, session: SessionDep, include_archived: bool = False
) -> list[TemplateRead]:
    """List reusable layout heads. Archived templates keep all prior version references."""
    stmt = select(InvoiceTemplate).order_by(InvoiceTemplate.name, InvoiceTemplate.id)
    if not include_archived:
        stmt = stmt.where(InvoiceTemplate.is_archived.is_(False))
    return [read_template(session, row) for row in session.scalars(stmt)]


@router.get(
    "/invoice-templates/{template_id}",
    summary="Get an invoice layout template",
    responses={**ERRORS, **permission_responses(DOCUMENTS_READ)},
)
def get_template(template_id: uuid.UUID, auth: Reader, session: SessionDep) -> TemplateRead:
    """Get current template and immutable version ID, including archived templates."""
    return read_template(
        session, get_or_404(session, InvoiceTemplate, template_id, "invoice template")
    )


@router.post(
    "/invoice-templates",
    status_code=201,
    summary="Create an invoice layout template",
    responses={**ERRORS, **permission_responses(DOCUMENTS_MANAGE)},
)
def create_template(
    body: TemplateCreate, auth: Manager, request: Request, session: SessionDep
) -> TemplateRead:
    """Save plain text layout components. Financial blocks are mandatory and data-bound."""
    row = InvoiceTemplate(name=body.name)
    session.add(row)
    session.flush()
    session.add(
        TemplateVersion(
            template_id=row.id,
            version=1,
            layout=[b.model_dump(mode="json") for b in body.layout],
            actor_id=auth.user.id,
        )
    )
    session.flush()
    record(session, request, auth, "invoice_template.created", "invoice_template", row)
    return read_template(session, row)


@router.patch(
    "/invoice-templates/{template_id}",
    summary="Version or archive an invoice layout",
    responses={**ERRORS, **permission_responses(DOCUMENTS_MANAGE)},
)
def update_template(
    template_id: uuid.UUID,
    body: TemplateUpdate,
    auth: Manager,
    request: Request,
    session: SessionDep,
) -> TemplateRead:
    """Compare expected_version under a lock, append a version, and retain every previous layout."""
    row = get_or_404(session, InvoiceTemplate, template_id, "invoice template", for_update=True)
    if row.version != body.expected_version:
        raise conflict("template version changed; reload before saving")
    row.name, row.is_archived = body.name, body.is_archived
    row.version += 1
    session.add(
        TemplateVersion(
            template_id=row.id,
            version=row.version,
            layout=[b.model_dump(mode="json") for b in body.layout],
            actor_id=auth.user.id,
        )
    )
    session.flush()
    record(session, request, auth, "invoice_template.versioned", "invoice_template", row)
    return read_template(session, row)


@router.get(
    "/finance/records/{record_id}/presentation",
    summary="Get saved invoice presentation",
    responses={**ERRORS, **permission_responses(FINANCE_READ)},
)
def get_presentation(
    record_id: uuid.UUID, auth: FinanceReader, session: SessionDep
) -> PresentationRead | None:
    """Read presentation text without altering financial data; null means use a default layout."""
    lock_invoice(session, record_id)
    row = session.scalar(
        select(InvoicePresentation).where(InvoicePresentation.record_id == record_id)
    )
    return PresentationRead.model_validate(row) if row else None


@router.put(
    "/finance/records/{record_id}/presentation",
    summary="Save invoice presentation",
    responses={**ERRORS, **permission_responses(FINANCE_MANAGE)},
)
def save_presentation(
    record_id: uuid.UUID,
    body: PresentationSave,
    auth: FinanceManager,
    request: Request,
    session: SessionDep,
) -> PresentationRead:
    """Save layout/plain text only. Authoritative financial values always come from Finance.

    This API never updates the invoice, amounts, customer, lines, status or ledger.
    Presentation is editable even for opened documents and does not change their financial record.
    """
    lock_invoice(session, record_id)
    row = session.scalar(
        select(InvoicePresentation).where(InvoicePresentation.record_id == record_id)
    )
    if (row.revision if row else 0) != body.expected_revision:
        raise conflict("presentation revision changed; reload before saving")
    if body.template_version_id and session.get(TemplateVersion, body.template_version_id) is None:
        raise unprocessable("unknown template version")
    data = {
        "layout": [b.model_dump(mode="json") for b in body.layout],
        "template_version_id": body.template_version_id,
    }
    if row is None:
        row = InvoicePresentation(record_id=record_id, revision=1, **data)
        session.add(row)
    else:
        row.revision += 1
        row.layout, row.template_version_id = data["layout"], body.template_version_id
    session.flush()
    record(session, request, auth, "invoice_presentation.saved", "invoice_presentation", row)
    return PresentationRead.model_validate(row)
