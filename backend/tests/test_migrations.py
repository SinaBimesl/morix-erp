import subprocess
import sys
from pathlib import Path

import app.core.audit  # noqa: F401  (register models, as migrations/env.py does)
import app.modules.catalog.models  # noqa: F401
import app.modules.users.models  # noqa: F401
from app.core.db import Base

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def test_alembic_runs_from_any_directory(tmp_path: Path) -> None:
    """Offline migration render must not depend on the current directory."""
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(ALEMBIC_INI), "upgrade", "head", "--sql"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "COMMIT;" in result.stdout


def test_offline_sql_creates_every_table(tmp_path: Path) -> None:
    """The SQL reviewed before a production migration covers the whole schema."""
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(ALEMBIC_INI), "upgrade", "head", "--sql"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    for table in Base.metadata.tables:
        assert f"CREATE TABLE {table} (" in result.stdout, table
    # Rendered for PostgreSQL, not a generic dialect.
    assert "JSONB" in result.stdout
