"""Catalog admin commands.

    docker compose run --rm backend python -m app.modules.catalog.cli seed

`seed` creates the catalog rows confirmed by the business documents that do not
exist yet. It never changes or deletes existing rows.
"""

import argparse

from app.core import db
from app.modules.catalog.seed import seed_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.modules.catalog.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="create the confirmed catalog rows that do not exist yet")
    parser.parse_args(argv)

    with db.get_sessionmaker()() as session, session.begin():
        created = seed_catalog(session)
    for name, codes in created.items():
        print(f"{name}: created {len(codes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
