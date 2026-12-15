import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import Field, model_validator

from app.core.schemas import Description, ReadModel, WriteModel
from app.modules.sales.models import SaleStatus


class LineCreate(WriteModel):
    product_id: uuid.UUID
    quantity: Annotated[int, Field(gt=0, le=1_000_000)]


class SaleCreate(WriteModel):
    customer_id: uuid.UUID
    notes: Description | None = None
    lines: Annotated[list[LineCreate], Field(min_length=1, max_length=100)]

    @model_validator(mode="after")
    def unique_products(self) -> Self:
        if len({line.product_id for line in self.lines}) != len(self.lines):
            raise ValueError("each product can appear once per order")
        return self


class SaleUpdate(WriteModel):
    status: SaleStatus


class LineRead(ReadModel):
    product_id: uuid.UUID
    quantity: int


class SaleRead(ReadModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    notes: str | None
    status: SaleStatus
    lines: list[LineRead]
    created_at: datetime
    updated_at: datetime
