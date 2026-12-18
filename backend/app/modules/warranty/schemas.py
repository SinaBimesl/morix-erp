import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import StringConstraints, model_validator

from app.core.schemas import Description, Name, NoNul, ReadModel, UtcTimestamp, WriteModel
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
    coverage_id: uuid.UUID | None = None
    inquiry_id: uuid.UUID | None = None


class ClaimAdvance(WriteModel):
    status: Literal[ClaimStatus.IN_REVIEW, ClaimStatus.APPROVED, ClaimStatus.REJECTED]
    decision_reason: Name | None = None


class ClaimRead(ReadModel):
    is_archived: bool
    coverage_id: uuid.UUID | None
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


NameCoverage = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000), NoNul
]


class CoverageCreate(WriteModel):
    customer_id: uuid.UUID
    category_id: uuid.UUID
    item_reference: Name
    coverage: NameCoverage
    valid_from: UtcTimestamp
    valid_until: UtcTimestamp

    @model_validator(mode="after")
    def ordered_period(self) -> Self:
        if self.valid_until <= self.valid_from:
            raise ValueError("valid_until must be after valid_from")
        return self


class CoverageArchive(WriteModel):
    is_archived: bool


class CoverageRead(ReadModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    category_id: uuid.UUID
    item_reference: str
    coverage: str
    valid_from: datetime
    valid_until: datetime
    configured_by_id: uuid.UUID
    is_archived: bool
    created_at: datetime
    updated_at: datetime
