"""Review verification. Run with backend/.venv/bin/python from the repository root."""

import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review
from seed import api, login


def api_checks():
    import urllib.error
    import urllib.request

    accounts = json.loads((review.STATE / "accounts.json").read_text())
    matrix = {
        "admin": (
            ["/users", "/roles", "/audit-events", "/finance/records", "/reports/workload"],
            [],
        ),
        "manager": (
            ["/repair-orders", "/inventory/items", "/reports/workload"],
            ["/finance/records", "/users", "/audit-events"],
        ),
        "technician": (
            ["/repair-orders", "/production-orders", "/inventory/items"],
            ["/finance/records", "/sales-orders", "/users"],
        ),
        "sales": (
            ["/customers", "/sales-orders", "/warranty-claims"],
            ["/production-orders", "/finance/records", "/users"],
        ),
        "accounting": (
            ["/customers", "/finance/records"],
            ["/repair-orders", "/sales-orders", "/users"],
        ),
    }
    for key, (allowed, denied) in matrix.items():
        auth = login(accounts[key])
        assert auth["user"]["must_change_password"] is False
        token = auth["access_token"]
        for path in allowed:
            api("GET", path, token=token, expected=200)
        for path in denied:
            request = urllib.request.Request(
                "http://127.0.0.1:5173/api/v1" + path, headers={"Authorization": "Bearer " + token}
            )
            try:
                urllib.request.urlopen(request).close()
            except urllib.error.HTTPError as error:
                assert error.code == 403, (key, path, error.code)
            else:
                raise AssertionError((key, path, "unexpected access"))
        api("POST", "/auth/logout", token=token, expected=204)
        request = urllib.request.Request(
            "http://127.0.0.1:5173/api/v1/auth/me", headers={"Authorization": "Bearer " + token}
        )
        try:
            urllib.request.urlopen(request).close()
        except urllib.error.HTTPError as error:
            assert error.code == 401
        else:
            raise AssertionError("Logout did not revoke the session")
        print(f"Verified {key}: login, allowed reads, denied reads and logout revocation.")
    config = review.configuration()
    with review.connect(config, review.DB_NAME) as connection:
        grants = connection.execute("""
            SELECT has_schema_privilege('morix_review_app','public','CREATE'),
                   has_table_privilege('morix_review_app','audit_events','DELETE'),
                   has_table_privilege('morix_review_app','alembic_version','UPDATE'),
                   has_table_privilege('morix_review_app','repair_orders','INSERT')
        """).fetchone()
        assert grants == (False, False, False, True), grants
        activity = connection.execute(
            "SELECT count(*) FROM pg_stat_activity WHERE usename='morix_review_app' AND datname=%s",
            (review.DB_NAME,),
        ).fetchone()[0]
        assert activity > 0, "No real runtime-role API connection"
    print(
        "Runtime DB role: live API connections, business DML, no schema/audit/migration mutation."
    )


def snapshot(check=False):
    from psycopg import sql

    config = review.configuration()
    result = {}
    with review.connect(config, review.DB_NAME) as connection:
        tables = connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
        ).fetchall()
        for (table,) in tables:
            if table in {"audit_events", "auth_sessions", "users", "alembic_version"}:
                continue
            rows = connection.execute(
                sql.SQL(
                    "SELECT row_to_json(t)::text FROM {} t ORDER BY row_to_json(t)::text"
                ).format(sql.Identifier(table))
            ).fetchall()
            result[table] = {
                "count": len(rows),
                "sha256": hashlib.sha256("\n".join(row[0] for row in rows).encode()).hexdigest(),
            }
    target = review.STATE / "persistence-snapshot.json"
    if check:
        assert result == json.loads(target.read_text()), "Business data changed across restart"
        print(f"Persistence verified: identical content for {len(result)} business tables.")
    else:
        review.save(target.name, result)
        print(f"Saved persistence baseline for {len(result)} business tables.")


def backend():
    from psycopg import sql
    from sqlalchemy import URL

    config = review.configuration()
    database = "morix_review_verification_" + secrets.token_hex(4) + "_test"
    with review.connect(config) as connection:
        connection.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(database))
        )
    env = review.environment(config, owner=True)
    env["UV_CACHE_DIR"] = "/tmp/morix-review-uv-cache"
    env["TEST_DATABASE_URL"] = URL.create(
        "postgresql+psycopg",
        username="morix_review_owner",
        password=config["owner_password"],
        host="127.0.0.1",
        port=review.PG_PORT,
        database=database,
    ).render_as_string(hide_password=False)
    # The test suite's migration/cleanup helpers can only touch this unique *_test database.
    try:
        subprocess.run(
            ["uv", "run", "--locked", "--offline", "pytest", "-q"],
            cwd=review.ROOT / "backend",
            env=env,
            check=True,
        )
    finally:
        with review.connect(config) as connection:
            connection.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database))
            )


def migrations():
    config = review.configuration()
    for command in (("current",), ("check",)):
        review.run(
            [str(review.PYTHON), "-m", "alembic", *command],
            env=review.environment(config, owner=True),
            cwd=review.ROOT / "backend",
        )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("api", "snapshot", "check-snapshot", "backend", "migrations")
    )
    command = parser.parse_args().command
    {
        "api": api_checks,
        "snapshot": snapshot,
        "check-snapshot": lambda: snapshot(True),
        "backend": backend,
        "migrations": migrations,
    }[command]()
