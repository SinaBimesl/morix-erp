import uuid
from datetime import datetime

from app.core.schemas import Description, Name, ReadModel, WriteModel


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
