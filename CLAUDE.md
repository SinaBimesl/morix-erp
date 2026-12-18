# MorixERP

The owner approved the V1 backend development milestone and frontend work on
2026-12-18. Current frontend instructions are in AGENTS.md and FRONTEND_ROADMAP.md.
Backend production release gates remain in force. Older frontend approval notes
below describe the earlier backend-first phase.

Backend-first workshop management system for a guitar business: manufacturing,
sales, repairs, and related departments. The API title is "MorixERP"; the repo
and README still say "MERP".

It is an internal system for managers, technicians, accounting and sales staff
(`AGENTS.md`, which supersedes conflicting legacy instructions). Customers do
not access it; internal customer records are permitted.

## Working rules

- Read this file before planning or changing architecture.
- The architecture below is approved. Do not re-audit or redesign it unless
  there is a concrete defect or a new requirement.
- Do not modify `README.md` unless asked, or unless a command or workflow it
  documents becomes incorrect.
- Frontend work requires owner approval. Backend scope and task sequence
  follow `AGENTS.md` and `BACKEND_ROADMAP.md`.
- Do not introduce customer-facing portals, public interfaces, or customer
  accounts as requirements. The system is internal (C7).
- Work one coherent task at a time. Run the relevant tests and report anything
  you could not verify.
- Do not commit unless explicitly asked.
- Before planning or building any business module, consult the business
  documents in `docs/` (below).

## Business documentation

The business source is `morix-erp.pdf` (repo root): a one-page Figma diagram,
mostly in Persian, of the business areas and their items. It has no processes
or data fields. It replaces `morix-comp-1.pdf`, which was the wrong file;
do not use that file or anything derived from it.

These documents transcribe the PDF and record the business owner's
clarifications (C1–C7):

- `docs/BUSINESS_REQUIREMENTS.md`: full transcription, owner-confirmed
  clarifications (§2), areas, products and services, scope requirements with
  stable IDs (`BR-*`), open questions, and ambiguous terms.
- `docs/WORKFLOWS.md`: the process elements the PDF shows, such as maintenance
  tasks, repair services, and warranty coverage, with questions per area. No
  workflows are assumed.
- `docs/DOMAIN_MODEL.md`: Persian-English glossary, and the concepts and
  relationships the PDF shows. No entities or modules are proposed.

Current scope (`AGENTS.md`; historical owner clarifications remain in `docs/`):

- Eligible users include managers, technicians, accounting and sales staff.
  Editable role templates and workshop-wide grants are approved (C10/C11).
  Actual staff assignments remain Q17. Customers have no accounts or portals.
- Manufactured guitars are electric and bass guitars; classical and acoustic
  guitars are not manufactured, but may be repaired. Amplifiers (including
  RG10) and guitar preamps are manufactured too. Guitar Parts and Accessories
  may be produced or purchased (C12).
- Terminology: "Bass Guitar" for both باس and بیس (C1); "Guitar Parts and
  Accessories" is one category (C2); Bartolini is a preamp type (C3); RG10 is
  an amplifier model (C4).

Rules:

- Statements are labelled **[PDF]** (source fact), **[Owner]** (confirmed by
  the business owner, with a C-ID), **[Project instruction]** (current scope
  from `AGENTS.md`), or **[Interpretation]** (minimum reading of the diagram).
  Keep the sources distinct; the documents hold no assumptions.
- Record context boundaries, reversible design assumptions, and policy blockers
  in [BACKEND_DESIGN.md](docs/BACKEND_DESIGN.md) and the roadmap.
- Use the glossary's English terms in code and the API.
- When the business answers an open question, add it to §2 of
  `docs/BUSINESS_REQUIREMENTS.md` with the next C-ID and the date, update
  every affected document, and retain the resolved question number when older
  roadmap entries reference it.

## Architecture

DDD and modular monolith, deployed with Docker Compose. Define bounded contexts,
domain invariants and application use cases as business workflows are designed;
keep module internals private and avoid dependency cycles. No frontend for now.

- Python 3.13, dependencies managed only with `uv` (`backend/uv.lock` is committed)
- FastAPI
- SQLAlchemy 2.x, synchronous (`psycopg` 3 driver)
- Pydantic Settings for configuration
- PostgreSQL 17
- Alembic for all schema changes; `create_all()` is never used

## Layout

```
compose.yaml            db, backend; "migrate" profile
compose.test.yaml       standalone PostgreSQL 17 + tests, isolated temporary data/network
.env.example            template for .env
morix-erp.pdf           business source diagram (Persian)
docs/                   business requirements, workflows, domain model,
                        OPERATIONS.md (backup, restore, scheduled jobs, logs)
BACKEND_ROADMAP.md      backend task checklist; work follows it
backend/
  Dockerfile            base -> runtime / test stages, non-root "app" user
  alembic.ini
  app/main.py           create_app() factory
  app/core/config.py    Settings, get_settings()
  app/core/db.py        Base, TimestampMixin, UTCDateTime, utcnow, engine, SessionDep
  app/core/audit.py     AuditEvent model, audit.record()
  app/core/pagination.py  Page[T], page_params
  app/core/errors.py    not_found, conflict, forbidden, unprocessable (HTTP errors)
  app/core/crud.py      get_or_404, flush_or_conflict, changes, count, client_ip,
                        check_parent (tree parent/cycle check)
  app/core/schemas.py   WriteModel, ReadModel, Code, Name, Description
  app/core/request_log.py  request IDs, one JSON log line per request
  app/api/health.py     /health, /health/db
  app/modules/users/    User Manager (see below)
    models.py           tables
    permissions.py      permission catalog, define()
    security.py         Argon2 hashing, session tokens
    deps.py             CurrentAuth, require(): auth for every module's routes
    service.py          User Manager rules (permissions, escalation checks)
    schemas.py          request and response bodies
    routes_*.py, api.py HTTP routes, mounted under /api/v1
    cli.py              create-superuser, prune-sessions, seed-org, prune-audit
    org_seed.py         confirmed departments (docs/BUSINESS_REQUIREMENTS.md §1)
  app/modules/catalog/  Catalog: reference lists (see below)
    reference.py        shared reference schemas and route factory
    models.py           reference tables and persistence mixin
    schemas.py, api.py  list-specific schemas and routes under /api/v1/catalog
    seed.py, cli.py     tree traversal and confirmed content; `python -m app.modules.catalog.cli seed`
  migrations/           Alembic env and versions
  tests/                pytest; database-backed tests require disposable PostgreSQL
  tests/database.py     explicit TEST_DATABASE_URL, real migrations, row cleanup
  tests/users/, tests/catalog/   module tests
```

## Implemented (Core)

- Settings from environment variables with validation; `database_url` built with
  `URL.create`, so special characters in credentials are escaped.
- Engine and sessionmaker created lazily and cached. `pool_pre_ping=True`.
- `Base` with a fixed constraint naming convention so migrations stay stable.
- `GET /health` (liveness, no DB) and `GET /health/db` (readiness: `SELECT 1`,
  returns 503 if the database is unavailable).
- Database timeouts: connect timeout, app statement timeout, migration lock timeout.
- Request log (`app/core/request_log.py`): every HTTP response, including an
  unhandled HTTP 500, carries
  `X-Request-ID` (a caller's value is kept if it matches `[A-Za-z0-9._-]{1,128}`,
  otherwise one is generated). One JSON line per request on stderr (logger
  `morix.request`): request id, method, path without query string, status,
  duration, user id. Headers, bodies and query strings are never logged.
  Uvicorn's access log is off in the image (`--no-access-log`).
  The application factory wraps FastAPI's entire middleware stack, including
  its server-error middleware, in this logger. Default/debug/custom error
  responses keep their bodies and other headers; one canonical request ID
  matches the single request log. Exceptions still propagate after the
  response. Streaming failures after headers retain their already-sent status.
  Error logs retain exception types but omit exception messages/tracebacks,
  which can contain secrets. A filter also sanitizes uvicorn's re-raised ASGI
  errors; application database engines hide bound parameters. See the security
  review for scope and regression evidence.
- Compose: Postgres health check runs a real query over TCP; Postgres has no host
  port; backend binds to `127.0.0.1` by default.

## User Manager (implemented)

API under `/api/v1`; interactive docs at `/docs`.

- **Users** (`/users`): username login (lowercase, 3-64 chars of `a-z0-9._-`);
  email optional and unique, because shop-floor staff may have none. Profile
  fields, primary department, active flag, superuser flag. Users are never
  deleted, only deactivated, so history keeps its references.
- **Authentication** (`/auth`): `login`, `logout`, `me` (GET/PATCH own
  profile), `change-password`.
  - Passwords: Argon2id (`argon2-cffi` defaults), 12-128 characters, not equal
    to the username, no composition rules. Hashes are upgraded on login when
    the parameters change.
  - Sessions: opaque random bearer tokens (`Authorization: Bearer ...`). Only a
    SHA-256 hash is stored in `auth_sessions`. Chosen over JWT so logout,
    deactivation and password changes revoke access immediately.
  - Sessions expire after `AUTH_SESSION_HOURS`. Changing a password revokes the
    user's other sessions; an admin password reset or deactivation revokes all.
  - `AUTH_MAX_FAILED_LOGINS` consecutive failures lock the account for
    `AUTH_LOCKOUT_MINUTES`. Unknown user, wrong password, locked, and inactive
    all return the same 401. Dummy hash verification reduces timing differences.
  - Login failures are returned, not raised, so the failure count and audit
    event commit. This is the one intended exception to "errors roll back".
  - New users and admin resets set `must_change_password` by default; until
    changed, only `/auth/*` routes work.
- **Roles and permissions** (`/roles`, `/permissions`): RBAC. Permission codes
  are defined in code (`permissions.py`) and stored on roles as strings, so
  there is no permissions table to keep in sync. Unknown codes are rejected;
  codes later removed from code are ignored. Superusers hold every permission.
  Roles are global; department-scoped permissions are not implemented yet.
- **Escalation rules** (`service.py`), for anyone who is not a superuser:
  - only grant or remove permissions you hold (role edits, role assignment,
    role deletion);
  - only manage users whose permissions you hold, so a password reset cannot
    be used to take over a stronger account;
  - never create, manage or promote superusers.
  The last active superuser cannot be demoted or deactivated, and nobody can
  deactivate their own account.
  PostgreSQL transaction locks serialize security writers before authentication;
  other authenticated requests/logins hold a shared lock through commit.
  Concurrent revocation waits for already-authorized work; later requests
  read the new state. New security writers must use `SecurityAuth` or
  `require(..., security_write=True)` to avoid stale authorization.
- **Organisation** (`/departments`, `/teams`): departments form a tree via
  `parent_id`, with cycle checks. A department in use cannot be deleted;
  deactivate it instead. Teams belong to a department (name unique within it)
  and have members with an optional lead flag.
- **Audit log** (`/audit-events`, read-only): security and admin actions with
  actor, entity, IP and details. Kept in Core for all modules. Never store
  secrets in `details`.
- **Bootstrap**: create the first superuser with the CLI (password prompted):
  `docker compose run --rm backend python -m app.modules.users.cli create-superuser --username admin --full-name "Workshop Admin"`
  Prune old sessions periodically with `... cli prune-sessions` (default: older
  than 30 days). Create the confirmed departments with `... cli seed-org`; it
  only adds missing codes and never changes existing departments.

Permissions: `users.read`, `users.manage`, `users.assign_roles`, `roles.read`,
`roles.manage`, `org.read`, `org.manage`, `audit.read`.

## Catalog (implemented)

Reference lists (master data) under `/api/v1/catalog`, with content taken only
from `docs/BUSINESS_REQUIREMENTS.md`:

| Path | Content | Requirement |
|---|---|---|
| `/product-categories` | Production categories and variants (tree) | BR-PRD-1..3 |
| `/repair-item-types` | What is repaired (tree) | BR-REP-1 |
| `/repair-services` | The six guitar services; `PUT .../{id}/item-types` sets where each applies | BR-REP-2 |
| `/equipment-types` | Paint equipment | BR-PNT-1 |
| `/maintenance-tasks` | Task templates per equipment type (tree) | BR-PNT-1 |
| `/supplies` | Paint supply categories and items (tree); an item may link to an equipment type | BR-PNT-2, BR-PNT-3 |
| `/contact-channels` | Customer contact channels (tree); not customer access (C7) | BR-CUS-1 |
| `/warranty-categories` | Category names from the Warranty section | BR-WAR-1 |

- Every list shares one shape (`models.py`, `reference.py`): English `code` and `name`
  (glossary terms), `name_fa` (the PDF label), optional `parent_id`,
  `sort_order`, `is_active`. Codes are unique per list and never change.
  Parents must exist and cannot form cycles (422).
- Rows that have children or are referenced elsewhere cannot be deleted (409);
  deactivate them instead. Every change is audit-logged as `<entity>.<action>`.
  Tree writes serialize with a transaction lock per table and refresh ancestry;
  concurrent opposite parent updates cannot introduce cycles. Departments use
  the same protection. Locks release with the request transaction.
- A maintenance sub-task has the same equipment type as its parent; a task's
  equipment type never changes.
- Listings stay flat, in depth-first preorder: parent, then its descendants;
  roots and siblings are ordered by `sort_order, code`. `include_inactive`
  changes which rows are returned, not the traversal. Active descendants of
  inactive ancestors remain visible in their branch position with unchanged
  `parent_id` values. Traversal is iterative; inconsistent components are
  returned once each after the rooted trees, rather than omitted or looped.
- `python -m app.modules.catalog.cli seed` creates the confirmed rows that do
  not exist yet and never changes existing rows (or an existing service's
  applicability). Unresolved terms (`موشتابا دسین`) are not seeded.
- Permissions: `catalog.read`, `catalog.manage`.
- Catalog owns reference data. Inventory owns stock and Maintenance owns
  service history. Pricing, maintenance intervals, and warranty coverage
  remain policy decisions.

## Workshop modules

The internal API includes customers, repairs, maintenance, inventory,
purchasing, production, sales, warranty inquiries and claims, finance and
workload reporting.
Their HTTP paths, permission boundaries, and assumptions are in
[BACKEND_DESIGN.md](docs/BACKEND_DESIGN.md). OpenAPI is available at
`/openapi.json` and `/docs`. Each context owns its writes and reads reference
data through the owning module's interface.

Tax and statutory invoice policy, actual warranty terms, staff assignments,
audit retention and recovery targets remain owner decisions. C16–C20 approve
IRR/IRT/USD, manual warranty configuration, manager delegation, daily
encrypted off-host backups retained 30 days, and Ubuntu/Nginx/TLS deployment. Seed editable staff roles with
`python -m app.modules.users.cli seed-roles`. The command preserves existing
roles and does not assign accounts.

## Conventions for modules

- One package per module under `app/modules/<name>/`; mount its router in
  `app/main.py` under `/api/v1`, and import its models in `migrations/env.py`.
- Protect every route with `Depends(require(<permission>))` from
  `app.modules.users.deps`; define the module's permissions in its own
  `permissions.py` with `define()`.
- UUID primary keys. Annotate timestamps as `datetime`: `Base` maps them to
  `UTCDateTime`, which stores UTC and rejects naive values. Use `utcnow()`.
- Use the shared helpers in `app/core` (`errors.py`, `crud.py`, `schemas.py`);
  use another module's public interface for cross-context reads. From User
  Manager, use `deps` (auth) and `permissions.define`.
- Request bodies subclass `WriteModel` (`extra="forbid"`), responses
  `ReadModel`. PATCH bodies apply only the fields sent (`crud.changes()`), and
  `null` clears optional fields.
- Errors: 404 missing, 409 conflict or in-use, 422 invalid input or unknown
  reference, 403 missing permission. Check uniqueness first, then
  `crud.flush_or_conflict()` to cover races.
- Record admin and security actions with `audit.record()`.
- Document permission requirements and applicable errors in OpenAPI. Extend
  the route/permission matrix and audit completeness tests with new operations.
- Build response bodies inside the handler (`Read.model_validate(obj)`), while
  the session is open.

## Database sessions and transactions

- Endpoints get a session only through `SessionDep` from `app.core.db`.
- One session and one transaction per request: commit when the handler succeeds,
  roll back on any exception.
- `SessionDep` uses `Depends(get_session, scope="function")`, so the commit
  happens before the response is sent. A failed commit returns an error, never
  a success. Do not use plain `Depends(get_session)`.
- Handlers do not call `commit()` themselves.
- Sessions use `autoflush=False` and `expire_on_commit=False`.

## Configuration and secrets

- All configuration comes from environment variables via `Settings`; Compose
  loads them from `.env`.
- `.env` is never committed. `.env.example` holds placeholders only.
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` are required.
- Optional: `ENVIRONMENT` (development/test/production), `POSTGRES_HOST`,
  `POSTGRES_PORT`, `DB_CONNECT_TIMEOUT` (5 s), `DB_STATEMENT_TIMEOUT_MS` (30000),
  `MIGRATION_LOCK_TIMEOUT_MS` (5000), `AUTH_SESSION_HOURS` (12),
  `AUTH_MAX_FAILED_LOGINS` (5), `AUTH_LOCKOUT_MINUTES` (15),
  `BACKEND_BIND_ADDRESS` (127.0.0.1), `BACKEND_PORT` (8000).
- `FORWARDED_ALLOW_IPS` is read by uvicorn, not `Settings`: the reverse proxy
  addresses (IPs or CIDR) whose `X-Forwarded-For` is trusted for client IPs.
  Default: loopback only, so the header is ignored. Invalid entries are
  silently treated as names and never match.
- `ENVIRONMENT` is validated and exposed through `Settings.environment`.
- The password is a `SecretStr` and must never appear in logs, reprs, or URLs
  rendered as strings.
- The backend, migrate, and tests containers (built from `backend/Dockerfile`)
  run as the non-root `app` user. The `db` container applies Debian updates to the official
  PostgreSQL image and its own `postgres` user.

## Migrations

- Never run on app startup. Run only through the one-shot `migrate` service:
  `docker compose --profile migrate run --rm --build migrate`
- Models subclass `app.core.db.Base`; import their modules in
  `migrations/env.py` so autogenerate sees them.
- Create a revision with `migrations/` mounted and your own user, so the new
  file is written to the local working tree instead of being lost with the
  container:

  ```sh
  docker compose run --rm --user "$(id -u):$(id -g)" -v ./backend/migrations:/app/migrations \
    backend alembic revision --autogenerate -m "describe change"
  ```
- Generated revisions (`migrations/versions/`) are linted for real errors only
  (E/F/B; no line-length, UP or import-order rules) and are not formatted, so
  Alembic's template output passes as generated. Fix any finding before committing.
- Migrations must not import app code. `env.py` renders `UTCDateTime` as
  `sa.DateTime(timezone=True)`; check generated files for other app types.
- Online migrations use a lock timeout and no statement timeout. The whole
  upgrade runs in one transaction.
- `env.py` uses a connection passed in `config.attributes["connection"]` when
  present; tests use their isolated PostgreSQL connection.
- Production order: back up -> build -> review SQL -> migrate -> start the new
  app. Full steps are in `README.md`. Review the SQL with:
  `docker compose --profile migrate run --rm migrate alembic upgrade head --sql`
- Migrations must work with both the old and new app versions: add first,
  remove in a later release (expand, then contract).
- Prefer restoring a backup or a forward fix over `alembic downgrade`; use a
  downgrade only when it loses no data.

## Testing

```sh
docker compose -p merp-tests -f compose.test.yaml up --build --abort-on-container-exit --exit-code-from tests
docker compose -p merp-tests -f compose.test.yaml down             # cleanup, also after failures
(cd backend && uv lock --check)                      # lockfile matches pyproject
(cd backend && uv run ruff check . && uv run ruff format --check .)  # lint, format
# Local full suite (only against a disposable database):
(cd backend && TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest)
# Pure unit tests need no database:
(cd backend && uv run pytest tests/test_config.py tests/test_database_config.py)
```

Ruff is a dev dependency and is configured in `backend/pyproject.toml`: line
length 100, rules E, F, UP, B, I. Run `uv run ruff format .` and
`uv run ruff check --fix .` before finishing a change.

All database-backed tests require `TEST_DATABASE_URL`: the driver must be
`postgresql+psycopg`, and the database name must end in `_test`. Missing or
invalid targets fail before connecting; no application credentials are used
as a fallback. The name check catches common mistakes, but the caller must
still provision an isolated disposable database. Do not run concurrent suites
against the same database. Pure unit tests and mocked health checks need no DB.

Tests isolate application settings in `tests/conftest.py`. The `sm` fixture
runs the real migrations, then deletes rows children-first between tests.
Migration tests reset the public schema and check empty → head, base/head
round trips, populated `0001` → head, downgrade to `0001`, and schema drift.
Transaction tests use the same PostgreSQL fixture and verify commit before
success, rollback on commit failure, and rollback after a handler has flushed.
The fixtures `make_user`, `login` and `admin` give
signed-in clients for any module; Argon2 uses cheap parameters.
`test_schema.py` fails if models and migrations drift apart.
`test_route_protection.py` fails if any route other than health and login
and explicitly allowed docs answers without a token, including hidden routes,
nested routers and mounted apps. Runtime discovery is independent of OpenAPI;
new unsupported protocols require review. `test_postgres.py` (timeouts, login row lock) runs in
the full suite with no database-related skips. Add a regression test with each bug fix.

`tests/integration/` exercises User Manager → catalog → Core audit through
the real API dependencies. It covers the documented route/permission matrix,
staff provisioning, immediate role/session changes, audit reads and atomicity
of business/audit writes under PostgreSQL failures. The coverage matrix and
remaining security/deployment gaps are in
[`docs/INTEGRATION_TEST_MATRIX.md`](docs/INTEGRATION_TEST_MATRIX.md).
Extend that matrix when a new module or cross-module use case is implemented.

The implemented-module security findings, locking contract, complete HTTP/CLI
audit inventory, dependency scan evidence and remaining risks are in
[`docs/SECURITY_REVIEW.md`](docs/SECURITY_REVIEW.md). Security tests include
overlapping PostgreSQL requests and a real uvicorn error-log regression.
Session pruning now records `auth.sessions_pruned`; catalog seeding records
new services' applicability with `repair_service.item_types_set`. Invalid CLI
password validation reports messages without echoing input.

A throwaway local server works for `TEST_DATABASE_URL` (no system changes).
Use the PostgreSQL 17 binaries on PATH, as a non-root user:

```sh
test_pg_dir=$(mktemp -d /tmp/merp-pg-test.XXXXXX)
initdb -D "$test_pg_dir/data" -U postgres --auth=trust
pg_ctl -D "$test_pg_dir/data" -l "$test_pg_dir/server.log" \
  -o "-p 55432 -k $test_pg_dir -c listen_addresses=127.0.0.1" start
createdb -h 127.0.0.1 -p 55432 -U postgres merp_test
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest
pg_ctl -D "$test_pg_dir/data" -m fast stop
```

This temporary cluster uses trust authentication on the local host only; use
it on a private development host. Stop it even after a failed test run.

The standalone Compose test stack needs no application `.env` and has its own
internal network, no published ports, and a tmpfs database without application
volumes. Run the exact `-f compose.test.yaml` commands above; do not merge it
into `compose.yaml`. For concurrent runs, use a unique `-p merp-tests-<run>`
project name for both startup and cleanup. The explicit `-p` also prevents an
application `COMPOSE_PROJECT_NAME` from selecting the application project.

## Current limitations

Verified on local PostgreSQL 15 (2026-11-27, full suite plus
`test_postgres.py`): migrations up and down, model/migration drift, `JSONB`,
`statement_timeout` and `lock_timeout` enforcement (including a real
`alembic upgrade` that gives up on a held lock), and the login row lock
(`SELECT ... FOR UPDATE`) under concurrent attempts.

Reverified 2026-12-10 on PostgreSQL 15.20: the PostgreSQL-only full suite
passed all 353 tests with no skips (one existing Starlette/httpx deprecation
warning). This includes 76 P6.1 integration cases for module permissions,
live role/session changes, staff provisioning, audit queries/privacy and
business/audit atomicity under real PostgreSQL failures, alongside catalog
ordering, request IDs, migration round trips and schema drift, plus 25 security
regressions for concurrency, runtime routes, audit completeness and secret
handling. The locked dependency scan found no known vulnerabilities in all 44
external packages after the OpenTelemetry patch. Alembic CLI
reported `0002 (head)` and no new upgrade operations. The isolated temporary
server was stopped. Ruff lint/format and lockfile checks passed.

On 2026-12-15, the V1 suite passed **461 tests** on disposable PostgreSQL
17.12 natively and in Compose, with one pre-existing Starlette/httpx warning.
The current V1 API has 136 operations, 31 defined permissions and 75 audited
HTTP mutations. The C16–C20 verification passed 464 tests natively and in
Compose, with Alembic through revision 0019.

The isolated Compose rehearsal verified the updated database and backend
images, DB health, deliberate test failure propagation, non-root application
execution, loopback binding, migration profile and backup/restore. The
release host, TLS edge, approved retention and the residual image findings
are tracked in the [roadmap](BACKEND_ROADMAP.md) and
[owner checklist](docs/OWNER_DECISIONS.md).

User Manager limits (deliberate, for later):

- Lockout is per account. The loopback login rate-limit example and the
  conditions for deployment are in [OPERATIONS.md](docs/OPERATIONS.md).
- Audit and session IPs are the direct peer; behind a proxy they are the
  proxy's address until `FORWARDED_ALLOW_IPS` lists the proxy.
- No MFA, no email-based password reset, no API keys for machines.
- Role grants apply workshop-wide as approved in C11.
- No retention policy for the audit log; it grows with every login attempt.
  `... cli prune-audit --older-than-days N` deletes older events (N is
  required; the period is a business decision, Q18) and logs `audit.pruned`.

## Roadmap

Backend work follows `BACKEND_ROADMAP.md`: phases, tasks with acceptance
criteria, statuses, blocked items with the business question that blocks
them, and the technical decisions made so far. Update it as tasks progress.
Frontend starts only after the backend roadmap is complete and reviewed.

Ubuntu release procedures and executable backup scheduling are in
[UBUNTU_DEPLOYMENT.md](docs/UBUNTU_DEPLOYMENT.md).

The V1 development milestone and actual-host production gates are separate
in BACKEND_ROADMAP.md. Frontend integration contracts are in
[FRONTEND_HANDOFF.md](docs/FRONTEND_HANDOFF.md), with a runtime-matched
[OpenAPI snapshot](docs/openapi.v1.json). Implementation of the frontend
requires owner approval.

Final development verification on 2026-12-18 passed 465 tests on fresh
PostgreSQL 17.12 with zero skips and the existing Starlette/httpx warning.
Current release and real-API Nginx HTTPS rehearsals passed using isolated
tmpfs-backed PostgreSQL and overlay2 storage after Btrfs ENOSPC. Alembic
current/check reported 0019 (head) and no schema drift. Production host
acceptance and owner authorization for frontend work remain separate.
