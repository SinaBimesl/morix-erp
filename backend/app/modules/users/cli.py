"""User Manager admin commands.

    docker compose run --rm backend python -m app.modules.users.cli create-superuser \\
        --username admin --full-name "Workshop Admin"
    docker compose run --rm backend python -m app.modules.users.cli prune-sessions
    docker compose run --rm backend python -m app.modules.users.cli seed-org
    docker compose run --rm backend python -m app.modules.users.cli prune-audit \\
        --older-than-days N

prune-audit has no default age: how long audit events are kept is a business
decision (docs/BUSINESS_REQUIREMENTS.md §6, Q18).

create-superuser reads the password from a prompt, or from stdin when it is
not a terminal.
"""

import argparse
import getpass
import sys
from datetime import timedelta

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import delete, or_, select

from app.core import audit, db
from app.core.audit import AuditEvent
from app.core.db import utcnow
from app.core.locks import transaction_lock
from app.core.schemas import Name
from app.modules.users.models import AuthSession, User
from app.modules.users.org_seed import seed_org
from app.modules.users.role_seed import seed_roles
from app.modules.users.schemas import Password, Username
from app.modules.users.security import hash_password


def _read_password() -> str:
    if not sys.stdin.isatty():
        return sys.stdin.readline().rstrip("\n")
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords do not match.")
    return password


def create_superuser(username: str, full_name: str, password: str) -> User:
    username = TypeAdapter(Username).validate_python(username)
    full_name = TypeAdapter(Name).validate_python(full_name)
    password = TypeAdapter(Password).validate_python(password)
    if password.lower() == username:
        raise ValueError("password must not equal the username")
    with db.get_sessionmaker()() as session, session.begin():
        transaction_lock(session, "users.security")
        if session.scalar(select(User.id).where(User.username == username)):
            raise ValueError(f"user {username!r} already exists")
        user = User(
            username=username,
            full_name=full_name,
            password_hash=hash_password(password),
            is_superuser=True,
            roles=[],
        )
        session.add(user)
        session.flush()
        audit.record(
            session,
            "user.created",
            entity_type="user",
            entity_id=user.id,
            details={"username": username, "is_superuser": True, "via": "cli"},
        )
    return user


def prune_sessions(older_than_days: int) -> int:
    """Delete sessions that expired or were revoked more than N days ago."""
    cutoff = utcnow() - timedelta(days=older_than_days)
    with db.get_sessionmaker()() as session, session.begin():
        transaction_lock(session, "users.security")
        result = session.execute(
            delete(AuthSession).where(
                or_(AuthSession.expires_at < cutoff, AuthSession.revoked_at < cutoff)
            )
        )
        audit.record(
            session,
            "auth.sessions_pruned",
            details={
                "older_than_days": older_than_days,
                "cutoff": cutoff.isoformat(),
                "deleted": result.rowcount,
                "via": "cli",
            },
        )
    return result.rowcount


def prune_audit(older_than_days: int) -> int:
    """Delete audit events older than N days, and record that it happened."""
    cutoff = utcnow() - timedelta(days=older_than_days)
    with db.get_sessionmaker()() as session, session.begin():
        result = session.execute(delete(AuditEvent).where(AuditEvent.occurred_at < cutoff))
        deleted = result.rowcount
        audit.record(
            session,
            "audit.pruned",
            details={
                "older_than_days": older_than_days,
                "cutoff": cutoff.isoformat(),
                "deleted": deleted,
                "via": "cli",
            },
        )
    return deleted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.modules.users.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create-superuser", help="create a superuser account")
    create.add_argument("--username", required=True)
    create.add_argument("--full-name", required=True)
    prune = commands.add_parser("prune-sessions", help="delete old expired or revoked sessions")
    prune.add_argument("--older-than-days", type=int, default=30)
    commands.add_parser("seed-org", help="create the confirmed departments that do not exist yet")
    commands.add_parser("seed-roles", help="create absent editable staff role templates")
    prune_events = commands.add_parser("prune-audit", help="delete audit events older than N days")
    prune_events.add_argument("--older-than-days", type=int, required=True)
    args = parser.parse_args(argv)

    if args.command == "prune-audit":
        if args.older_than_days < 1:
            parser.error("--older-than-days must be at least 1")
        print(f"Deleted {prune_audit(args.older_than_days)} audit events")
        return 0

    if args.command == "seed-org":
        with db.get_sessionmaker()() as session, session.begin():
            created = seed_org(session)
        listed = f": {', '.join(created)}" if created else ""
        print(f"Created {len(created)} departments{listed}")
        return 0

    if args.command == "seed-roles":
        import app.main  # noqa: F401  # Register all application permissions.

        with db.get_sessionmaker()() as session, session.begin():
            created = seed_roles(session)
        listed = f": {', '.join(created)}" if created else ""
        print(f"Created {len(created)} roles{listed}")
        return 0

    if args.command == "prune-sessions":
        if args.older_than_days < 0:
            parser.error("--older-than-days must not be negative")
        print(f"Deleted {prune_sessions(args.older_than_days)} sessions")
        return 0

    try:
        user = create_superuser(args.username, args.full_name, _read_password())
    except ValidationError as exc:
        # TypeAdapter errors include the raw password in their default repr.
        messages = "; ".join(error["msg"] for error in exc.errors(include_input=False))
        print(f"error: {messages}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Created superuser {user.username} ({user.id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
