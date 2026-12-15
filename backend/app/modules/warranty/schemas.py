import uuid
from datetime import datetime
from typing import Literal

from app.core.schemas import Description, Name, ReadModel, WriteModel
from app.modules.warranty.models import ClaimStatus


class InquiryCreate(WriteModel):
    customer_id: uuid.UUID
    category_id: uuid.UUID
    summary: Name
    details: Description | None = None


class InquiryUpdate(WriteModel):
    summary: Name | None = None
    details: Description | None = None
    is_archived: bool | None = None


class InquiryRead(ReadModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    category_id: uuid.UUID
    summary: str
    details: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class ClaimCreate(InquiryCreate):
    inquiry_id: uuid.UUID | None = None


class ClaimAdvance(WriteModel):
    status: Literal[ClaimStatus.IN_REVIEW, ClaimStatus.APPROVED, ClaimStatus.REJECTED]
    decision_reason: Name | None = None


class ClaimRead(ReadModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    category_id: uuid.UUID
    inquiry_id: uuid.UUID | None
    summary: str
    details: str | None
    status: ClaimStatus
    submitted_by_id: uuid.UUID
    reviewed_by_id: uuid.UUID | None
    reviewed_at: datetime | None
    decided_by_id: uuid.UUID | None
    decided_at: datetime | None
    decision_reason: str | None
    created_at: datetime
    updated_at: datetime
