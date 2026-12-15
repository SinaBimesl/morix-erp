import uuid
from datetime import datetime

from pydantic import EmailStr

from app.core.schemas import Name, Phone, ReadModel, WriteModel


class CustomerCreate(WriteModel):
    display_name: Name
    phone: Phone | None = None
    email: EmailStr | None = None
    contact_channel_id: uuid.UUID | None = None


class CustomerUpdate(CustomerCreate):
    display_name: Name | None = None
    is_active: bool | None = None


class CustomerRead(ReadModel):
    id: uuid.UUID
    display_name: str
    phone: str | None
    email: str | None
    contact_channel_id: uuid.UUID | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
