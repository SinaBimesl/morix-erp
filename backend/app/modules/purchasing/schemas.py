import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import Field, StringConstraints, model_validator

from app.core.schemas import Description, Name, NoNul, ReadModel, WriteModel
from app.modules.purchasing.models import PurchaseStatus

Unit = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32), NoNul]


class LineCreate(WriteModel):
    supply_id: uuid.UUID
    quantity: Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=3, allow_inf_nan=False)]
    unit: Unit


class RequestCreate(WriteModel):
    notes: Description | None = None
    lines: Annotated[list[LineCreate], Field(min_length=1, max_length=100)]

    @model_validator(mode="after")
    def unique_supply_ids(self) -> Self:
        if len({line.supply_id for line in self.lines}) != len(self.lines):
            raise ValueError("each supply can appear once per request")
        return self


class LineRead(ReadModel):
    supply_id: uuid.UUID
    quantity: Decimal
    unit: str


class RequestRead(ReadModel):
    id: uuid.UUID
    requested_by_id: uuid.UUID
    notes: str | None
    is_cancelled: bool
    order_id: uuid.UUID | None
    lines: list[LineRead]
    created_at: datetime
    updated_at: datetime


class OrderCreate(WriteModel):
    supplier_name: Name
    supplier_reference: Name | None = None


class OrderUpdate(WriteModel):
    status: PurchaseStatus


class OrderRead(ReadModel):
    id: uuid.UUID
    request_id: uuid.UUID
    supplier_name: str
    supplier_reference: str | None
    status: PurchaseStatus
    created_at: datetime
    updated_at: datetime
