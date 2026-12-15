import uuid
from datetime import datetime
from typing import Annotated

from pydantic import EmailStr, StringConstraints

from app.core.schemas import Name, ReadModel, WriteModel

Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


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
