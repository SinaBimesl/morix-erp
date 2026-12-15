import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, PlainSerializer

from app.core.schemas import Name, ReadModel, UtcTimestamp, WriteModel
from app.modules.finance.models import MAX_AMOUNT, RecordKind, RecordStatus
from app.modules.finance.money import Currency

Amount = Annotated[
    Decimal, Field(gt=0, le=MAX_AMOUNT, max_digits=18, decimal_places=4, allow_inf_nan=False)
]
ReadAmount = Annotated[
    Decimal, PlainSerializer(lambda value: format(value, ".4f"), return_type=str, when_used="json")
]


class LineWrite(WriteModel):
    description: Name
    amount: Amount


Lines = Annotated[list[LineWrite], Field(min_length=1, max_length=100)]


class RecordCreateBase(WriteModel):
    currency: Currency
    description: Name
    reference: Name | None = None


class InvoiceCreate(RecordCreateBase):
    kind: Literal[RecordKind.INVOICE]
    customer_id: uuid.UUID
    lines: Lines


class CashRecordCreate(RecordCreateBase):
    kind: Literal[RecordKind.EXPENSE, RecordKind.INCOME]
    amount: Amount


RecordCreate = Annotated[InvoiceCreate | CashRecordCreate, Field(discriminator="kind")]


class DraftUpdate(WriteModel):
    description: Name | None = None
    reference: Name | None = None
    amount: Amount | None = None
    lines: Lines | None = None


class StatusUpdate(WriteModel):
    status: Literal[RecordStatus.OPEN, RecordStatus.VOID]


class LineRead(ReadModel):
    position: int
    description: str
    amount: ReadAmount


class RecordSummary(ReadModel):
    id: uuid.UUID
    kind: RecordKind
    status: RecordStatus
    customer_id: uuid.UUID | None
    currency: str
    description: str
    reference: str | None
    amount: ReadAmount
    paid_amount: ReadAmount
    balance: ReadAmount
    created_by_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class RecordRead(RecordSummary):
    lines: list[LineRead]


class PaymentCreate(WriteModel):
    request_id: uuid.UUID = Field(
        description="Client-generated ID for retrying the same operation."
    )
    amount: Amount
    currency: Currency
    reference: Name | None = None
    effective_at: UtcTimestamp | None = None


class PaymentReverse(WriteModel):
    request_id: uuid.UUID = Field(
        description="Client-generated ID for retrying the same operation."
    )
    reason: Name


class PaymentRead(ReadModel):
    id: uuid.UUID
    record_id: uuid.UUID
    request_id: uuid.UUID
    amount: ReadAmount
    reverses_id: uuid.UUID | None
    reason: str | None
    reference: str | None
    effective_at: datetime | None
    recorded_at: datetime
    recorded_by_id: uuid.UUID


class ConversionRead(ReadModel):
    source_currency: Currency
    target_currency: Currency
    source_amount: Decimal
    converted_amount: Decimal
