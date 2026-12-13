from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import SessionDep
from app.core.openapi import error_response

router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "",
    summary="Check liveness",
    responses={200: {"content": {"application/json": {"example": {"status": "ok"}}}}},
)
def health() -> dict[str, str]:
    """Check that the API process is running without querying the database."""
    return {"status": "ok"}


@router.get(
    "/db",
    summary="Check database readiness",
    responses={
        200: {"content": {"application/json": {"example": {"status": "ok", "database": "ok"}}}},
        503: error_response("The database readiness query failed."),
    },
)
def health_db(session: SessionDep) -> dict[str, str]:
    """Check database connectivity by running a read-only query."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from None
    return {"status": "ok", "database": "ok"}
