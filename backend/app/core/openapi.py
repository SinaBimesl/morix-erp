"""OpenAPI metadata for the errors returned by the existing handlers."""

from typing import Any

from pydantic import BaseModel


class DetailError(BaseModel):
    detail: str


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str
    input: Any = None
    ctx: dict[str, Any] | None = None


class UnprocessableError(BaseModel):
    detail: str | list[ValidationIssue]


def error_response(description: str) -> dict[str, Any]:
    return {"model": DetailError, "description": description}


def unprocessable_response(reason: str) -> dict[str, Any]:
    return {
        "model": UnprocessableError,
        "description": f"Request validation failed or {reason}.",
    }


def bearer_error(description: str) -> dict[str, Any]:
    return {
        **error_response(description),
        "headers": {
            "WWW-Authenticate": {
                "description": "Bearer authentication challenge.",
                "schema": {"type": "string", "const": "Bearer"},
            },
        },
    }
