import uuid
from datetime import datetime

from pydantic import AwareDatetime

from app.core.schemas import Code, Description, Name, ReadModel, WriteModel


class EquipmentCreate(WriteModel):
    code: Code
    name: Name
    equipment_type_id: uuid.UUID


class EquipmentUpdate(WriteModel):
    name: Name | None = None
    is_active: bool | None = None


class EquipmentRead(ReadModel):
    id: uuid.UUID
    code: str
    name: str
    equipment_type_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


class EntryCreate(WriteModel):
    task_id: uuid.UUID
    performed_at: AwareDatetime | None = None
    notes: Description | None = None


class EntryRead(ReadModel):
    id: uuid.UUID
    equipment_id: uuid.UUID
    task_id: uuid.UUID
    recorded_by_id: uuid.UUID
    performed_at: datetime
    recorded_at: datetime
    notes: str | None
