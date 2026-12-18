import uuid
from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core.schemas import Description, Name, ReadModel, UtcTimestamp, WriteModel

TaskStatus = Literal["pending", "in_progress", "completed", "cancelled"]
TaskPriority = Literal["low", "normal", "high", "urgent"]
LinkedModule = Literal["repairs", "production", "customers", "sales", "finance"]


class TaskCreate(WriteModel):
    title: Name
    description: Description | None = None
    priority: TaskPriority = "normal"
    deadline: UtcTimestamp | None = None
    assignee_ids: list[uuid.UUID] = Field(default_factory=list, max_length=100)
    linked_module: LinkedModule | None = None
    linked_record_id: uuid.UUID | None = None


class TaskUpdate(WriteModel):
    title: Name | None = None
    description: Description | None = None
    priority: TaskPriority | None = None
    deadline: UtcTimestamp | None = None
    status: TaskStatus | None = None
    assignee_ids: list[uuid.UUID] | None = Field(default=None, max_length=100)
    linked_module: LinkedModule | None = None
    linked_record_id: uuid.UUID | None = None
    is_archived: bool | None = None


class TaskRead(ReadModel):
    id: uuid.UUID
    title: str
    description: str | None
    priority: TaskPriority
    status: TaskStatus
    deadline: datetime | None
    assignee_ids: list[uuid.UUID]
    linked_module: str | None
    linked_record_id: uuid.UUID | None
    created_by_id: uuid.UUID
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class TaskNoteCreate(WriteModel):
    note: Description = Field(min_length=1)


class TaskNoteRead(ReadModel):
    id: uuid.UUID
    actor_id: uuid.UUID
    note: str
    recorded_at: datetime
