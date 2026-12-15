"""Base request/response models and field types shared by every module."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StringConstraints,
)


def normalize(value: object) -> object:
    """Strip and lowercase strings; leave anything else for validation to reject."""
    return value.strip().lower() if isinstance(value, str) else value


def _validate_database_text(value: str) -> str:
    if "\x00" in value:
        raise ValueError("text cannot contain a NUL character")
    return value


NoNul = AfterValidator(_validate_database_text)
DatabaseText = Annotated[str, NoNul]


def _normalize_utc(value: datetime) -> datetime:
    try:
        return value.astimezone(UTC)
    except OverflowError as exc:
        raise ValueError("timestamp is outside the supported UTC range") from exc


UtcTimestamp = Annotated[AwareDatetime, AfterValidator(_normalize_utc)]


# Machine-readable identifier, e.g. a department or role code.
Code = Annotated[
    str, BeforeValidator(normalize), StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{1,49}$")
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200), NoNul]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000), NoNul]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50), NoNul]


class ReadModel(BaseModel):
    """Response body built from an ORM object."""

    model_config = ConfigDict(from_attributes=True)


class WriteModel(BaseModel):
    """Request body. Unknown fields are rejected, not silently ignored."""

    model_config = ConfigDict(extra="forbid")
