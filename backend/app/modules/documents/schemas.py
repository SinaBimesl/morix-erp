import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from app.core.schemas import DatabaseText, Name, ReadModel, WriteModel


class LayoutBlock(WriteModel):
    id: uuid.UUID
    kind: Literal["heading", "text", "custom_field", "divider", "customer", "lines", "totals"]
    label: Annotated[DatabaseText, Field(max_length=200)] = ""
    text: Annotated[DatabaseText, Field(max_length=2000)] = ""


def valid_layout(blocks: list[LayoutBlock]) -> list[LayoutBlock]:
    if len({b.id for b in blocks}) != len(blocks):
        raise ValueError("layout block IDs must be unique")
    for mandatory in ("customer", "lines", "totals"):
        if sum(b.kind == mandatory for b in blocks) != 1:
            raise ValueError(f"layout requires exactly one {mandatory} block")
    if any(b.text for b in blocks if b.kind in {"customer", "lines", "totals", "divider"}):
        raise ValueError("financial data blocks cannot carry replacement values")
    return blocks


Layout = Annotated[
    list[LayoutBlock], Field(min_length=3, max_length=50), AfterValidator(valid_layout)
]


class TemplateCreate(WriteModel):
    name: Name
    layout: Layout


class TemplateUpdate(WriteModel):
    expected_version: Annotated[int, Field(ge=1)]
    name: Name
    layout: Layout
    is_archived: bool = False


class TemplateRead(ReadModel):
    id: uuid.UUID
    name: str
    version: int
    version_id: uuid.UUID
    layout: list[LayoutBlock]
    is_archived: bool


class PresentationSave(WriteModel):
    expected_revision: Annotated[int, Field(ge=0)]
    template_version_id: uuid.UUID | None = None
    layout: Layout


class PresentationRead(ReadModel):
    id: uuid.UUID
    record_id: uuid.UUID
    revision: int
    template_version_id: uuid.UUID | None
    layout: list[LayoutBlock]
    updated_at: datetime
