import uuid
from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.core.schemas import Description, ReadModel, WriteModel
from app.modules.production.models import ProductionStatus


class ProductionCreate(WriteModel):
    product_id: uuid.UUID
    quantity: Annotated[int, Field(gt=0, le=1_000_000)]
    notes: Description | None = None


class ProgressUpdate(WriteModel):
    status: ProductionStatus
    completed_quantity: Annotated[int, Field(ge=0, le=1_000_000)]


class ProductionRead(ReadModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: int
    completed_quantity: int
    status: ProductionStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ProductionStageRead(ReadModel):
    id: uuid.UUID
    actor_id: uuid.UUID
    previous_status: str | None
    status: str
    completed_quantity: int
    recorded_at: datetime
