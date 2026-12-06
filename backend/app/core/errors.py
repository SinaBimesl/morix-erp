"""HTTP errors with the status codes every module uses (see CLAUDE.md)."""

from fastapi import HTTPException, status


def not_found(what: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"{what} not found")


def conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def forbidden(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, detail)


def unprocessable(detail: str) -> HTTPException:
    """Invalid input or an unknown reference (for example an id that does not exist)."""
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)
