import uuid
from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.core.schemas import Code, Description, Name, ReadModel, UtcTimestamp, WriteModel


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
    performed_at: UtcTimestamp | None = None
    notes: Description | None = None


class EntryRead(ReadModel):
    id: uuid.UUID
    equipment_id: uuid.UUID
    task_id: uuid.UUID
    recorded_by_id: uuid.UUID
    performed_at: datetime
    recorded_at: datetime
    notes: str | None


Interval = Annotated[int, Field(ge=1, le=3650, strict=True)]


class ScheduleCreate(WriteModel):
    task_id: uuid.UUID
    interval_days: Interval
    next_due_at: UtcTimestamp


class ScheduleUpdate(WriteModel):
    interval_days: Interval | None = None
    next_due_at: UtcTimestamp | None = None
    is_active: bool | None = None


class ScheduleRead(ReadModel):
    id: uuid.UUID
    equipment_id: uuid.UUID
    task_id: uuid.UUID
    interval_days: int
    next_due_at: datetime
    last_performed_at: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
