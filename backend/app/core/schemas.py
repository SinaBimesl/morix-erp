"""Base request/response models and field types shared by every module."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, StringConstraints


def normalize(value: object) -> object:
    """Strip and lowercase strings; leave anything else for validation to reject."""
    return value.strip().lower() if isinstance(value, str) else value


# Machine-readable identifier, e.g. a department or role code.
Code = Annotated[
    str, BeforeValidator(normalize), StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{1,49}$")
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]


class ReadModel(BaseModel):
    """Response body built from an ORM object."""

    model_config = ConfigDict(from_attributes=True)


class WriteModel(BaseModel):
    """Request body. Unknown fields are rejected, not silently ignored."""

    model_config = ConfigDict(extra="forbid")
