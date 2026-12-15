from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, Field
from sqlalchemy import Select
from sqlalchemy.orm import Session

from app.core.crud import count


class PageParams(BaseModel):
    limit: int = 50
    offset: int = 0


def page_params(
    limit: Annotated[int, Query(ge=1, le=200, description="Maximum items to return.")] = 50,
    offset: Annotated[
        int, Query(ge=0, le=2**63 - 1, description="Number of matching items to skip.")
    ] = 0,
) -> PageParams:
    return PageParams(limit=limit, offset=offset)


class Page[T](BaseModel):
    items: list[T] = Field(description="Items on this page. May be empty.")
    total: int = Field(description="Number of rows matching the filters before pagination.")
    limit: int = Field(description="Requested maximum page size, including the default.")
    offset: int = Field(description="Requested number of matching rows to skip.")


def paginate[T: BaseModel](
    session: Session, stmt: Select, page: PageParams, schema: type[T]
) -> Page[T]:
    rows = session.scalars(stmt.limit(page.limit).offset(page.offset))
    return Page(
        items=[schema.model_validate(row) for row in rows],
        total=count(session, stmt),
        limit=page.limit,
        offset=page.offset,
    )
