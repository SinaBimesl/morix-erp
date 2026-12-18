import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import Field, StringConstraints, field_validator, model_validator

from app.core.schemas import Name, NoNul, ReadModel, WriteModel


class StockItemCreate(WriteModel):
    """Select exactly one catalog reference and a fixed stockkeeping unit."""

    supply_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    unit: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32), NoNul
    ]

    @model_validator(mode="after")
    def one_reference(self) -> Self:
        if (self.supply_id is None) == (self.product_id is None):
            raise ValueError("provide exactly one of supply_id or product_id")
        return self


class StockItemState(WriteModel):
    is_active: bool


class StockItemRead(ReadModel):
    is_active: bool
    id: uuid.UUID
    supply_id: uuid.UUID | None
    product_id: uuid.UUID | None
    unit: str
    balance: Decimal
    created_at: datetime
    updated_at: datetime


class MovementCreate(WriteModel):
    request_id: uuid.UUID = Field(description="Replay key scoped to the stock item.")
    delta: Annotated[Decimal, Field(max_digits=18, decimal_places=3, allow_inf_nan=False)]
    reason: Name

    @field_validator("delta")
    @classmethod
    def nonzero(cls, value: Decimal) -> Decimal:
        if value == 0:
            raise ValueError("movement delta must be nonzero")
        return value


class MovementRead(ReadModel):
    id: uuid.UUID
    item_id: uuid.UUID
    request_id: uuid.UUID
    delta: Decimal
    balance_after: Decimal
    reason: str
    recorded_by_id: uuid.UUID
    recorded_at: datetime
