import uuid
from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.core.schemas import Name, NoNul, ReadModel, WriteModel
from app.modules.repairs.models import RepairStatus

Issue = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000), NoNul
]
Services = Annotated[list[uuid.UUID], Field(max_length=100)]


class RepairCreate(WriteModel):
    customer_id: uuid.UUID
    item_type_id: uuid.UUID
    item_description: Name
    reported_issue: Issue
    service_ids: Services = Field(default_factory=list)


class RepairUpdate(WriteModel):
    item_description: Name | None = None
    reported_issue: Issue | None = None
    service_ids: Services | None = None
    status: RepairStatus | None = None
    transition_note: Issue | None = Field(
        default=None, description="Required when recording diagnosis or returning for rework."
    )


class RepairStageRead(ReadModel):
    id: uuid.UUID
    order_id: uuid.UUID
    actor_id: uuid.UUID
    previous_status: RepairStatus | None
    status: RepairStatus
    note: str | None
    recorded_at: datetime


class RepairRead(ReadModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    item_type_id: uuid.UUID
    item_description: str
    reported_issue: str
    service_ids: list[uuid.UUID]
    status: RepairStatus
    created_at: datetime
    updated_at: datetime
