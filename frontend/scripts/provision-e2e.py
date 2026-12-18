"""Provision real API browser tests on an explicitly isolated PostgreSQL 17 DB.

Run from backend with its venv and the documented test-only POSTGRES_* values.
The script creates no schema and never deletes existing data.
"""

import json
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.core.db import get_engine, get_sessionmaker
from app.main import app  # noqa: F401 — registers module permission catalogs
from app.modules.catalog.seed import seed_catalog
from app.modules.users.cli import create_superuser
from app.modules.users.org_seed import seed_org
from app.modules.users.role_seed import seed_roles

if not os.environ.get("POSTGRES_DB", "").endswith("_test"):
    raise SystemExit("Provisioning requires an explicit disposable *_test database.")
with get_engine().connect() as connection:
    if int(connection.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10000 != 17:
        raise SystemExit("PostgreSQL 17 is required.")
credentials = {"username": "e2e_" + secrets.token_hex(5), "password": secrets.token_urlsafe(24)}
create_superuser(credentials["username"], "مدیر کارگاه آزمون", credentials["password"])
with get_sessionmaker()() as session, session.begin():
    seed_catalog(session)
    seed_org(session)
    seed_roles(session)
path = Path(os.environ["MORIX_E2E_CREDENTIALS"])
with path.open("x") as stream:
    path.chmod(0o600)
    json.dump(credentials, stream)
print("Disposable PostgreSQL 17 browser-test fixtures provisioned.")
