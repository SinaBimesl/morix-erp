# MERP

Guitar workshop management system. This repository currently contains only the
backend core: configuration, database infrastructure, migrations, and a health
endpoint.

## Layout

```
compose.yaml          db (PostgreSQL 17) + backend, plus the "migrate" profile
compose.test.yaml     isolated PostgreSQL 17 + backend test image
backend/
  app/main.py         create_app() factory
  app/core/           configuration (config.py) and database (db.py)
  app/api/            HTTP routes (health)
  app/modules/        future business modules
  migrations/         Alembic
  tests/              pytest (disposable PostgreSQL required for database tests)
```

## Setup

Requires Docker with the Compose plugin.

```sh
cp .env.example .env   # then set a real POSTGRES_PASSWORD
```

## Run

```sh
docker compose --profile migrate run --rm --build migrate  # apply migrations
docker compose up -d --build                               # start db + backend
curl localhost:8000/health                                 # liveness
curl localhost:8000/health/db                              # database connectivity
docker compose logs -f backend
docker compose down                                        # stop (data kept)
docker compose down -v                                     # stop and delete database data
```

API docs: http://localhost:8000/docs

## Test

```sh
docker compose -p merp-tests -f compose.test.yaml up --build --abort-on-container-exit --exit-code-from tests
docker compose -p merp-tests -f compose.test.yaml down
```

The standalone test stack needs no application `.env`. It has its own internal
network, no published database port, and PostgreSQL data on temporary storage;
it never mounts `postgres_data`. The first command returns pytest's exit code.
Run the cleanup command even when tests fail. Use a distinct Compose project
name (`-p merp-tests-<run>`) on both commands for concurrent runs.

Locally without Docker (requires [uv](https://docs.astral.sh/uv/) and a
disposable PostgreSQL database):

```sh
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest
```

Database tests reset that database's public schema and delete its rows. The URL
must be explicit, use `postgresql+psycopg`, and name a database ending in `_test`.
There is no fallback to application credentials or another database engine.
See `CLAUDE.md` for local server setup. Pure unit tests can run without a database:
`cd backend && uv run pytest tests/test_config.py tests/test_database_config.py`.

## Dependencies

Managed with uv only; `backend/uv.lock` is committed.

```sh
cd backend
uv add <package>          # runtime dependency
uv add --dev <package>    # test/dev dependency
```

## Migrations

Models subclass `app.core.db.Base`; import their modules in
`migrations/env.py` so autogenerate sees them.

```sh
# mount migrations/ so the new revision file lands in your working copy
docker compose run --rm --user "$(id -u):$(id -g)" -v ./backend/migrations:/app/migrations \
  backend alembic revision --autogenerate -m "describe change"
docker compose --profile migrate run --rm --build migrate
```

The schema is managed only by Alembic; `create_all()` is not used. The app
never migrates on startup; migrations run only through the `migrate` service.

### Production deploy

1. **Stop writes and back up** the database. Stop the backend with
   `docker compose stop backend`, then run:
   `docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > backup.dump`
2. **Build** with refreshed base images and Debian packages:
   `docker compose --profile migrate build --pull --no-cache db backend migrate`.
3. **Review** the SQL that will run:
   `docker compose --profile migrate run --rm --no-deps migrate alembic upgrade FROM_REVISION:head --sql`.
   Replace `FROM_REVISION` with the deployed revision, as reported by
   `alembic current`.
4. **Start the updated database** with `docker compose up -d --wait db`, then
   migrate with `docker compose --profile migrate run --rm migrate`.
   The whole upgrade runs in one transaction; on failure nothing is applied.
5. **Deploy** after reviewing the
   [runtime database grants](docs/OPERATIONS.md#database-runtime-credentials):
   `docker compose up -d backend`

Keep the backend stopped through the migration. V1 updates the purchase
line schema and the repair workflow together with the application.

If a migration fails with `lock timeout`, a long transaction held the table;
it rolled back cleanly, so retry later (`MIGRATION_LOCK_TIMEOUT_MS`, default
5000). To undo a release, prefer restoring the backup or shipping a forward
fix; use `alembic downgrade` only when its downgrade loses no data.
