from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.core.db import SessionDep


def _write_app(*, fail_handler: bool = False) -> FastAPI:
    app = FastAPI()

    @app.post("/items")
    def create_item(session: SessionDep) -> dict[str, bool]:
        session.add(AuditEvent(action="transaction.test"))
        session.flush()
        if fail_handler:
            raise HTTPException(409, "handler failed after writing")
        return {"saved": True}

    return app


def _count(factory: sessionmaker[Session]) -> int:
    with factory() as session:
        return session.scalar(select(func.count()).select_from(AuditEvent)) or 0


def test_session_commits_on_success(sm: sessionmaker[Session]) -> None:
    response = TestClient(_write_app()).post("/items")

    assert response.status_code == 200
    assert _count(sm) == 1


def test_failed_commit_is_not_reported_as_success(
    sm: sessionmaker[Session],
) -> None:
    def fail_commit(session: Session) -> None:
        raise RuntimeError("commit failed")

    event.listen(sm, "before_commit", fail_commit)
    try:
        client = TestClient(_write_app(), raise_server_exceptions=False)
        response = client.post("/items")
    finally:
        event.remove(sm, "before_commit", fail_commit)

    assert response.status_code == 500
    assert _count(sm) == 0


def test_handler_failure_rolls_back_flushed_writes(sm: sessionmaker[Session]) -> None:
    response = TestClient(_write_app(fail_handler=True)).post("/items")

    assert response.status_code == 409
    assert _count(sm) == 0
