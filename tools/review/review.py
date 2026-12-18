#!/usr/bin/env python3
"""Private persistent native PostgreSQL 17 + API + Vite workshop review launcher."""

import argparse
import fcntl
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".env.review"
DB_NAME = "morix_review_v1"
PG_PORT, API_PORT, WEB_PORT = 55441, 8011, 5173
WEB_URL = f"http://127.0.0.1:{WEB_PORT}"
PYTHON = ROOT / "backend/.venv/bin/python"
MARKER = "morix-local-v1-review-1"


def save(name, value):
    path = STATE / name
    temporary = path.with_suffix(path.suffix + ".new")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temporary.chmod(0o600)
    temporary.replace(path)


def configuration():
    path = STATE / "config.json"
    if path.exists():
        config = json.loads(path.read_text())
        if config.get("marker") != MARKER or config.get("root") != str(ROOT):
            raise RuntimeError("Review ownership marker/root mismatch; refusing to operate.")
        return config
    # The command lock is the only expected file before initial setup.
    if {p.name for p in STATE.iterdir()} - {"command.lock"}:
        raise RuntimeError("Unrecognized review directory; refusing to overwrite it.")
    candidates = [os.environ.get("MORIX_REVIEW_PG_BIN"), shutil.which("postgres")]
    candidates += ["/tmp/morix-pg17-build/install/bin/postgres"]
    for candidate in filter(None, candidates):
        source = Path(candidate)
        if source.is_dir():
            source /= "postgres"
        if not source.exists():
            continue
        version = subprocess.check_output([source, "--version"], text=True)
        if "(PostgreSQL) 17." in version:
            break
    else:
        raise RuntimeError("Set MORIX_REVIEW_PG_BIN to an existing PostgreSQL 17 bin directory.")
    # Keep the existing locally built installation beyond /tmp cleanup/reboot.
    if str(source).startswith("/tmp/"):
        destination = STATE / "pgsql"
        shutil.copytree(source.parent.parent, destination)
        source = destination / "bin/postgres"
    config = {
        "marker": MARKER,
        "root": str(ROOT),
        "pg_bin": str(source.parent.resolve()),
        "owner_password": secrets.token_urlsafe(32),
        "runtime_password": secrets.token_urlsafe(32),
    }
    save("config.json", config)
    return config


def environment(config, owner=False):
    env = os.environ.copy()
    # Do not inherit application/test database or libpq configuration.
    for key in list(env):
        if key.startswith(("POSTGRES_", "PG")) or key in {
            "TEST_DATABASE_URL",
            "DATABASE_URL",
        }:
            del env[key]
    env.update(
        ENVIRONMENT="development",
        POSTGRES_HOST="127.0.0.1",
        POSTGRES_PORT=str(PG_PORT),
        POSTGRES_DB=DB_NAME,
        POSTGRES_USER="morix_review_owner" if owner else "morix_review_app",
        POSTGRES_PASSWORD=config["owner_password" if owner else "runtime_password"],
        MORIX_API_TARGET=f"http://127.0.0.1:{API_PORT}",
        MORIX_REVIEW_STATE=str(STATE),
        MORIX_VITE_CACHE_DIR=str(STATE / "vite-cache"),
    )
    return env


def run(command, *, env=None, cwd=ROOT, **kwargs):
    return subprocess.run(command, env=env, cwd=cwd, check=True, **kwargs)


def available(port):
    with socket.socket() as sock:
        # Match the servers: a recently closed connection in TIME_WAIT is not
        # a live conflicting service. listen() still rejects a live listener.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
            sock.listen(1)
        except OSError as exc:
            raise RuntimeError(
                f"Loopback port {port} is occupied; no existing service was changed."
            ) from exc


def pg(config, *args, **kwargs):
    return run(
        [str(Path(config["pg_bin"]) / "pg_ctl"), "-D", str(STATE / "pgdata"), *args],
        **kwargs,
    )


def namespace_record():
    return {
        "namespace": os.readlink("/proc/self/ns/pid"),
        "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    }


def check_namespace(record):
    current = namespace_record()
    if (
        record.get("boot_id") == current["boot_id"]
        and record.get("namespace") != current["namespace"]
    ):
        raise RuntimeError("Run the launcher in the host process namespace used at startup.")


def pg_running(config):
    record = STATE / "postgres-process.json"
    if record.exists():
        check_namespace(json.loads(record.read_text()))
    return (
        subprocess.run(
            [
                str(Path(config["pg_bin"]) / "pg_ctl"),
                "-D",
                str(STATE / "pgdata"),
                "status",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )


def start_pg(config):
    data = STATE / "pgdata"
    if not (data / "PG_VERSION").exists():
        if data.exists():
            raise RuntimeError(
                "Incomplete PostgreSQL initialization; preserving it for inspection."
            )
        password_file = STATE / "init-password"
        password_file.write_text(config["owner_password"] + "\n")
        password_file.chmod(0o600)
        try:
            run(
                [
                    str(Path(config["pg_bin"]) / "initdb"),
                    "-D",
                    str(data),
                    "-U",
                    "morix_review_owner",
                    "--auth=scram-sha-256",
                    "--encoding=UTF8",
                    "--locale=C.UTF-8",
                    "--pwfile",
                    str(password_file),
                ],
                stdout=subprocess.DEVNULL,
            )
        finally:
            password_file.unlink(missing_ok=True)
    if (data / "PG_VERSION").read_text().strip() != "17":
        raise RuntimeError("Review data is not PostgreSQL 17; refusing to start it.")
    if not pg_running(config):
        available(PG_PORT)
        save("postgres-process.json", namespace_record())
        # No Unix socket: only authenticated TCP on loopback. A short socket path is unnecessary.
        pg(
            config,
            "-l",
            str(STATE / "postgres.log"),
            "-o",
            f"-h 127.0.0.1 -p {PG_PORT} -k ''",
            "-w",
            "start",
            stdout=subprocess.DEVNULL,
        )


def connect(config, database="postgres"):
    import psycopg

    connection = psycopg.connect(
        host="127.0.0.1",
        port=PG_PORT,
        user="morix_review_owner",
        password=config["owner_password"],
        dbname=database,
        autocommit=True,
    )
    location, version = connection.execute(
        "SELECT current_setting('data_directory'), current_setting('server_version_num')"
    ).fetchone()
    if Path(location).resolve() != (STATE / "pgdata").resolve() or int(version) // 10000 != 17:
        connection.close()
        raise RuntimeError("Connected server is not the owned PostgreSQL 17 review cluster.")
    return connection


def database_setup(config):
    from psycopg import sql

    with connect(config) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname=%s", (DB_NAME,)
        ).fetchone()
        if not exists:
            connection.execute(
                sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(
                    sql.Identifier(DB_NAME)
                )
            )
        role = connection.execute(
            "SELECT 1 FROM pg_roles WHERE rolname='morix_review_app'"
        ).fetchone()
        if not role:
            connection.execute(
                sql.SQL(
                    "CREATE ROLE morix_review_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                    "NOREPLICATION PASSWORD {}"
                ).format(sql.Literal(config["runtime_password"]))
            )
    # No seed is silently resumed if an interrupted setup left partial workshop records.
    if not (STATE / "seed-complete.json").exists() and (STATE / "seed-started.json").exists():
        raise RuntimeError(
            "An earlier seed was interrupted. Inspect logs; reset requires confirmation."
        )
    env = environment(config, owner=True)
    run([str(PYTHON), "-m", "alembic", "upgrade", "head"], env=env, cwd=ROOT / "backend")
    with connect(config, DB_NAME) as connection:
        for statement in (
            "REVOKE CREATE ON SCHEMA public FROM PUBLIC",
            "GRANT USAGE ON SCHEMA public TO morix_review_app",
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES "
            "IN SCHEMA public TO morix_review_app",
            "REVOKE INSERT, UPDATE, DELETE ON alembic_version FROM morix_review_app",
            "REVOKE UPDATE, DELETE ON audit_events FROM morix_review_app",
        ):
            connection.execute(statement)


def identity(pid):
    """Linux start time prevents signaling a recycled PID after a restart."""
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return None if fields[0] == "Z" else fields[19]
    except (OSError, IndexError):
        return None


def process(name):
    path = STATE / f"{name}.pid.json"
    if not path.exists():
        return None
    record = json.loads(path.read_text())
    check_namespace(record)
    if record.get("boot_id") != namespace_record()["boot_id"]:
        return None
    pid = record["pid"]
    try:
        if record["identity"] and identity(pid) == record["identity"] and os.getpgid(pid) == pid:
            return pid
    except ProcessLookupError:
        pass
    return None


def launch(name, command, cwd, env):
    if process(name):
        return
    port = API_PORT if name == "backend" else WEB_PORT
    available(port)
    with (STATE / f"{name}.log").open("ab") as log:
        child = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    save(
        f"{name}.pid.json",
        {"pid": child.pid, "identity": identity(child.pid), **namespace_record()},
    )


def wait_url(url):
    for _ in range(120):
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Readiness failed for {url}; inspect private review logs.")


def start(config):
    # Fail before touching the database when a conflicting web/API service exists.
    for name, port in (("backend", API_PORT), ("frontend", WEB_PORT)):
        if not process(name):
            available(port)
    run(["node", "scripts/assets.mjs"], cwd=ROOT / "frontend")
    if not (ROOT / "frontend/node_modules/.bin/vite").exists():
        raise RuntimeError("Run npm ci in frontend before starting the review.")
    start_pg(config)
    database_setup(config)
    if not (STATE / "seed-complete.json").exists():
        save("seed-started.json", {"database": DB_NAME})
        run(
            [str(PYTHON), str(ROOT / "tools/review/seed.py"), "bootstrap"],
            env=environment(config, owner=True),
        )
    launch(
        "backend",
        [
            str(PYTHON),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(API_PORT),
            "--no-access-log",
        ],
        ROOT / "backend",
        environment(config),
    )
    wait_url(f"http://127.0.0.1:{API_PORT}/health/db")
    launch(
        "frontend",
        [
            str(ROOT / "frontend/node_modules/.bin/vite"),
            "--host",
            "127.0.0.1",
            "--port",
            str(WEB_PORT),
            "--strictPort",
        ],
        ROOT / "frontend",
        environment(config),
    )
    wait_url(WEB_URL)
    if not (STATE / "seed-complete.json").exists():
        run(
            [str(PYTHON), str(ROOT / "tools/review/seed.py"), "seed"],
            env=environment(config),
        )
    print(f"Workshop review ready: {WEB_URL}\nPrivate accounts: {STATE / 'accounts.json'}")


def stop(config):
    for name in ("frontend", "backend"):
        pid = process(name)
        if pid:
            os.killpg(pid, signal.SIGTERM)
            for _ in range(100):
                if not process(name):
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError(f"{name} did not stop; database was left running.")
        (STATE / f"{name}.pid.json").unlink(missing_ok=True)
    if pg_running(config):
        pg(config, "-m", "fast", "-w", "stop", stdout=subprocess.DEVNULL)
    print("Review services stopped. All review data and credentials are preserved.")


def reset(config):
    # Interactive only: no force flag, environment switch, or piped confirmation.
    if not sys.stdin.isatty():
        raise RuntimeError(
            "Reset requires an interactive terminal and explicit typed confirmation."
        )
    print(f"This replaces ONLY {DB_NAME} in {STATE}. Other project databases are untouched.")
    if input(f"Type RESET {DB_NAME} to confirm: ") != f"RESET {DB_NAME}":
        print("Reset cancelled; nothing changed.")
        return
    stop(config)
    start_pg(config)
    stamp = time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)
    backup = STATE / f"before-reset-{stamp}"
    backup.mkdir(mode=0o700)
    with connect(config) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname=%s", (DB_NAME,)
        ).fetchone()
    if exists:
        env = environment(config, owner=True)
        env["PGPASSWORD"] = config["owner_password"]
        run(
            [
                str(Path(config["pg_bin"]) / "pg_dump"),
                "-h",
                "127.0.0.1",
                "-p",
                str(PG_PORT),
                "-U",
                "morix_review_owner",
                "-Fc",
                "-f",
                str(backup / "review.dump"),
                DB_NAME,
            ],
            env=env,
        )
    for name in ("accounts.json", "seed-started.json", "seed-complete.json"):
        if (STATE / name).exists():
            shutil.copy2(STATE / name, backup / name)
    if exists:
        with connect(config) as connection:
            from psycopg import sql

            connection.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(DB_NAME))
            )
    for name in ("accounts.json", "seed-started.json", "seed-complete.json"):
        (STATE / name).unlink(missing_ok=True)
    print(f"Previous review snapshot: {backup}")
    start(config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "stop", "status", "accounts", "reset"))
    args = parser.parse_args()
    os.umask(0o077)
    if STATE.is_symlink():
        raise RuntimeError("Refusing a symlinked review state directory.")
    STATE.mkdir(mode=0o700, exist_ok=True)
    STATE.chmod(0o700)
    with (STATE / "command.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.command != "start" and not (STATE / "config.json").exists():
            raise RuntimeError("Review is not initialized. Run start first.")
        config = configuration()
        if args.command == "start":
            start(config)
        elif args.command == "stop":
            stop(config)
        elif args.command == "reset":
            reset(config)
        elif args.command == "accounts":
            # Reveal credentials only on an explicit local terminal request.
            if not sys.stdout.isatty():
                raise RuntimeError("Open accounts.json privately or run accounts in a terminal.")
            print((STATE / "accounts.json").read_text())
        else:
            print(
                json.dumps(
                    {
                        "url": WEB_URL,
                        "postgres": pg_running(config),
                        "backend": bool(process("backend")),
                        "frontend": bool(process("frontend")),
                        "seed_complete": (STATE / "seed-complete.json").exists(),
                    }
                )
            )


if __name__ == "__main__":
    if Path(sys.prefix).resolve() != (ROOT / "backend/.venv").resolve():
        if not PYTHON.exists():
            raise SystemExit("Run cd backend && uv sync --locked before using the review launcher.")
        os.execv(str(PYTHON), [str(PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError, BlockingIOError) as error:
        raise SystemExit(str(error)) from None
