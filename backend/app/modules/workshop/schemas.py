import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from app.core.schemas import Description, Name, ReadModel, UtcTimestamp, WriteModel


class AssignStaff(WriteModel):
    assignee_ids: list[uuid.UUID] = Field(max_length=100)


class WorkEntryCreate(WriteModel):
    request_id: uuid.UUID
    kind: Literal["note", "material", "labor"]
    note: Description = Field(min_length=1)
    quantity: (
        Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=3, allow_inf_nan=False)] | None
    ) = None
    unit: Name | None = Field(default=None, max_length=32)
    stock_item_id: uuid.UUID | None = None
    staff_id: uuid.UUID | None = None
    performed_at: UtcTimestamp

    @model_validator(mode="after")
    def valid_entry(self) -> Self:
        if self.kind in {"material", "labor"} and (self.quantity is None or self.unit is None):
            raise ValueError("material and labor require a quantity and unit")
        if self.kind != "material" and self.stock_item_id is not None:
            raise ValueError("only material entries can reference stock")
        if self.kind == "labor" and self.staff_id is None:
            raise ValueError("labor requires a staff member")
        if self.kind == "note" and any(
            v is not None for v in (self.quantity, self.unit, self.staff_id)
        ):
            raise ValueError("notes cannot carry quantities or staff")
        return self


class WorkEntryRead(ReadModel):
    id: uuid.UUID
    kind: str
    note: str
    quantity: Decimal | None
    unit: str | None
    stock_item_id: uuid.UUID | None
    staff_id: uuid.UUID | None
    actor_id: uuid.UUID
    performed_at: datetime
    recorded_at: datetime


class CostCreate(WriteModel):
    request_id: uuid.UUID
    description: Description = Field(min_length=1)
    amount: Annotated[Decimal, Field(max_digits=18, decimal_places=4, allow_inf_nan=False)]
    currency: Literal["IRR", "IRT", "USD"]

    @model_validator(mode="after")
    def nonzero(self) -> Self:
        if self.amount == 0:
            raise ValueError("cost must be nonzero")
        return self


class CostRead(ReadModel):
    id: uuid.UUID
    description: str
    amount: Decimal
    currency: str
    actor_id: uuid.UUID
    recorded_at: datetime
