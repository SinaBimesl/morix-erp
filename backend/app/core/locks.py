"""PostgreSQL transaction locks for invariants spanning multiple rows.

Locks are released by SessionDep's commit/rollback. Names are hashed stably
across processes; Python's randomized hash must never identify a DB lock.
"""

import hashlib

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def transaction_lock(session: Session, name: str, *, shared: bool = False) -> None:
    key = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], signed=True)
    lock = func.pg_advisory_xact_lock_shared if shared else func.pg_advisory_xact_lock
    session.execute(select(lock(key)))
