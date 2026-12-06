# MorixERP Backend Roadmap

Task checklist for delivering the complete backend. It is built from
`CLAUDE.md`, `docs/` (business requirements, workflows, domain model), and an
audit of the code on 2026-11-27.

**Frontend is out of scope.** It starts only after this roadmap is complete
and reviewed.

## How to use this file

- Work top to bottom. Each task lists what it depends on.
- A task is checked only when all its acceptance criteria pass, together with
  `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`.
- Status values:
  - **Done**: implemented and verified.
  - **Partial**: implemented, with parts not yet verified or missing.
  - **Not started**
  - **In progress**
  - **Blocked**: cannot start; the reason is given.
- Business questions refer to [BUSINESS_REQUIREMENTS.md §6](docs/BUSINESS_REQUIREMENTS.md#6-open-questions)
  as Q1, Q2, ... Owner-confirmed facts are C1–C7 in §2 of the same file.
- Technical decisions made without the business are listed in
  [Decisions and assumptions](#decisions-and-assumptions) at the end. No
  business rule is invented. Where a rule is unknown, the task is Blocked.

## Summary

| Phase | Content | Status |
|---|---|---|
| 0 | Foundation: Core and User Manager | Done; verified on PostgreSQL 15; Docker checks open (P1.7) |
| 1 | Platform hardening and real-database verification | Done except P1.7 (Docker, blocked) |
| 2 | Organisation and master data from the PDF and owner facts | Done except P2.8 (blocked) |
| 3 | Business modules | Blocked on business questions |
| 4 | Access control refinements | Blocked on business questions |
| 5 | Operational readiness | Done except P5.6 (blocked) |
| 6 | Backend completion and sign-off | Not started |

---

## Phase 0: Foundation (existing code)

Audited 2026-11-27: 73 tests pass, lint and format clean, lockfile matches.

- [x] **P0.1 Core configuration.** `Settings` from environment, validated;
  `database_url` built with `URL.create`; password is a `SecretStr`.
  Status: Done (`tests/test_config.py`).
- [x] **P0.2 Database layer.** Lazy cached engine with `pool_pre_ping`; one
  transaction per request through `SessionDep` (commit before response);
  `UTCDateTime`; constraint naming convention.
  Status: Done (`tests/test_db.py`).
  - Defect found 2026-11-27 by the first PostgreSQL run: timestamps were
    returned in the database server's time zone (for example `+03:30`), not
    UTC, on any server whose TimeZone is not UTC.
  - Fixed in `UTCDateTime.process_result_value`.
  - Regression test `test_timestamps_are_returned_in_utc_whatever_the_server_time_zone`
    fails on the old code and passes now.
- [x] **P0.3 Timeouts.** Connect timeout, app statement timeout, migration
  lock timeout. Status: Partial: configuration is tested, but enforcement by
  real PostgreSQL is not verified (P1.4).
- [x] **P0.4 Health endpoints.** `/health` (liveness) and `/health/db`
  (readiness, 503 when the database is down). Status: Done.
- [x] **P0.5 Migrations.** Alembic, never run on startup; `migrate` Compose
  profile; tests migrate SQLite; model/migration drift test.
  Status: Partial: never run on PostgreSQL (P1.3).
- [x] **P0.6 Audit log.** `AuditEvent`, `audit.record()`, read API
  `/audit-events` with filters and paging. Status: Done. Retention: P5.3.
- [x] **P0.7 User Manager.** Users, Argon2id passwords, opaque bearer
  sessions, lockout, forced password change, roles and permissions, escalation
  rules, departments tree, teams, CLI (`create-superuser`, `prune-sessions`).
  Status: Partial: the `SELECT ... FOR UPDATE` lockout path and JSONB are
  unverified on PostgreSQL (P1.3, P1.5).
- [x] **P0.8 Tooling.** `uv`, Ruff (E/F/UP/B/I, line length 100), pytest,
  Dockerfile (runtime and test stages, non-root), Compose.
  Status: Partial: images and Compose never built or run (P1.7).

---

## Phase 1: Platform hardening and real-database verification

No business input needed.

- [x] **P1.1 Shared module toolkit in Core.**
  Depends on: none.
  - Scope: move the generic helpers that every module needs out of
    `app/modules/users` into `app/core`:
    - error helpers (`not_found`, `conflict`, `forbidden`, `unprocessable`);
    - `get_or_404`, `flush_or_conflict`, `changes`, `client_ip`, `count`;
    - base request/response models (`WriteModel`, `ReadModel`) and field types
      (`Code`, `Name`, `Description`).

    User Manager imports them from Core. Behaviour is unchanged.
  - Outcome: business modules depend on Core, not on User Manager internals.
    Only auth (`require`, `CurrentAuth`) and `permissions.define` stay in
    `users`.
  - Acceptance:
    - all existing tests pass unchanged;
    - no module other than `users` imports `app.modules.users.service` or
      `app.modules.users.schemas`;
    - the conventions section of `CLAUDE.md` names the new locations.
  - Status: Done. Added `app/core/errors.py`, `crud.py` and `schemas.py`;
    User Manager imports them; 73 tests pass unchanged.

- [x] **P1.2 Route protection guard test.**
  Depends on: none.
  - Scope: a test that walks every registered route and calls it without a
    token.
  - Outcome: a new module cannot ship an unprotected route by mistake.
  - Acceptance:
    - every route except an explicit allowlist (`/health`, `/health/db`,
      `POST /api/v1/auth/login`, OpenAPI/docs) returns 401 without a token;
    - adding an unprotected route makes the test fail.
  - Status: Done. `tests/test_route_protection.py` checks all 30 non-public
    routes. Routes come from the OpenAPI schema, because FastAPI 0.162 nests
    included routers and `app.routes` does not show them. A separate test
    fails if discovery finds too few routes, so the guard cannot pass
    vacuously.

- [x] **P1.3 PostgreSQL test harness.**
  Depends on: none.
  - Scope: opt-in test mode. When `TEST_DATABASE_URL` is set, the migrated
    test database is PostgreSQL instead of SQLite, with a fresh schema per
    test. Document how to start a throwaway local server.
  - Outcome: the whole suite can run on real PostgreSQL.
  - Acceptance:
    - `TEST_DATABASE_URL=... uv run pytest` passes on PostgreSQL;
    - without the variable, behaviour is unchanged (SQLite);
    - the drift test (`test_schema.py`) passes on PostgreSQL;
    - upgrade and downgrade both run on PostgreSQL.
  - Status: Done.
    - `tests/database.py` builds the database; the shared fixtures moved from
      `tests/users/conftest.py` to `tests/conftest.py` so every module can use
      them.
    - The full suite passes on local PostgreSQL 15.
    - The downgrade test is now a full round trip (down to base, back to head).
    - Production uses PostgreSQL 17; re-run there in P6.5.

- [x] **P1.4 Timeout enforcement on PostgreSQL.**
  Depends on: P1.3.
  - Scope: PostgreSQL-only tests for the configured timeouts.
  - Acceptance:
    - a query longer than `DB_STATEMENT_TIMEOUT_MS` is cancelled on an app
      connection;
    - a migration connection waiting on a lock fails after
      `MIGRATION_LOCK_TIMEOUT_MS`;
    - migration connections have no statement timeout.
  - Status: Done (`tests/test_postgres.py`). The lock test runs the real
    `alembic upgrade head` against a held lock.

- [x] **P1.5 Login lockout under concurrency on PostgreSQL.**
  Depends on: P1.3.
  - Scope: concurrent failed logins against one account.
  - Acceptance: N concurrent wrong-password attempts leave
    `failed_login_count == N` (capped by the lockout rule), and the account is
    locked. This proves the `FOR UPDATE` row lock.
  - Status: Done. Eight concurrent failures are all counted. With a limit of
    5: exactly 5 failures, 3 locked rejections, 1 lock event. Validated by
    temporarily removing the row lock: the count dropped to 1 and both tests
    failed. Code restored.

- [x] **P1.6 Offline migration SQL.**
  Depends on: none.
  - Scope: `alembic upgrade head --sql` (documented in `CLAUDE.md` for
    production review) works without a database.
  - Acceptance: a test renders the SQL for PostgreSQL and checks it creates
    every table.
  - Status: Done (`tests/test_migrations.py`).

- [x] **P1.8 Faster PostgreSQL test runs.**
  Depends on: P1.3.
  - Scope: on PostgreSQL, migrate once and empty the tables between tests,
    instead of running every migration for every test (about 15 minutes per
    run). Migration tests keep building fresh schemas.
  - Acceptance:
    - the full suite passes on PostgreSQL in a fraction of the time;
    - if the schema is missing or not at head, it is rebuilt automatically.
  - Status: Done (`clean_engine()` in `tests/database.py`).
    - Migrates once, then deletes rows children-first before each test.
    - `TRUNCATE` was tried first; it took about 3 s per test on PostgreSQL.
    - Full PostgreSQL run: 208 passed in 4 min (was 12–15 min).

- [ ] **P1.7 Docker image and Compose verification.**
  Depends on: none.
  - Scope:
    - build both images;
    - `docker compose up`, the `migrate` and `tests` profiles;
    - the Postgres health check on a fresh volume;
    - backend bound to `127.0.0.1` by default.
  - Acceptance: every item in "Current limitations" in `CLAUDE.md` that
    concerns Docker is verified and removed from that list.
  - Status: **Blocked**: Docker is not available in this development
    environment. Needs a machine with Docker; carried into P6.5.

---

## Phase 2: Organisation and master data

Everything here comes from the PDF and owner facts C1–C7; no invented rules.

- [x] **P2.1 Seed the organisation structure.**
  Depends on: none.
  - Scope: an idempotent CLI command that creates the eleven areas
    (BR-ORG-1) as departments, and the Paint sub-units (Equipment maintenance,
    Resource supply, Management) as children of Paint. Codes and names come
    from the glossary.
  - Outcome: an empty database can be given the confirmed structure with one
    command.
  - Acceptance:
    - running it twice creates nothing the second time;
    - existing departments with the same code are not modified;
    - each creation is audit-logged;
    - covered by tests.
  - Status: Done. `python -m app.modules.users.cli seed-org`; data in
    `app/modules/users/org_seed.py`; tests in
    `tests/users/test_org_seed.py`.

- [x] **P2.2 Master-data toolkit.**
  Depends on: P1.1.
  - Scope: shared building blocks for tree-shaped reference lists:
    - a model mixin: code, English name, optional Persian name, parent,
      sort order, active flag, timestamps;
    - read/create/update schemas;
    - a CRUD router factory: list (tree order, include inactive), get,
      create, patch, delete-if-unused-else-409, with cycle checks, audit
      events and permission checks;
    - an idempotent seeding helper.
  - Outcome: P2.3–P2.7 are mostly data, not code.
  - Acceptance:
    - API tests cover every route, cycle rejection, code uniqueness (409),
      unknown parent (422), the in-use delete conflict (409), audit events,
      and 401/403;
    - lint clean.
  - Status: Done. Changes from the plan:
    - the toolkit lives in `app/modules/catalog/reference.py`, not Core,
      because only the catalog uses it;
    - two generic pieces did move to Core: `TimestampMixin` (from User
      Manager) and `check_parent` (from the department routes, which now use
      it; error text unchanged);
    - instead of a test-only table, the shared behaviour is tested on every
      real list (`tests/catalog/test_reference_api.py`, parametrized over all
      seven lists).

- [x] **P2.3 Product catalogue (BR-PRD-1, BR-PRD-2, BR-PRD-3).**
  Depends on: P2.2.
  - Scope: `catalog` module, table `product_categories` (tree). The seed holds
    exactly the PDF Production tree, with C1–C4 terminology:
    - Guitar Parts and Accessories (one category, C2);
    - Guitar: Electric (6/7/8 string); Bass Guitar (4/5/6 string);
    - Amplifier: RG10, an amplifier model (C4);
    - Guitar preamp: Bass Guitar → passive → Bartolini, a preamp type (C3);
      Electric Guitar → active.
  - Acceptance:
    - the API serves the tree;
    - the seed is idempotent;
    - a test asserts the seeded tree matches §1.4 of the business
      requirements;
    - permissions `catalog.read` and `catalog.manage` are enforced.
  - Status: Done. 18 rows; tested against an independent transcription of
    §1.4 (`tests/catalog/test_seed.py`). Q1 (whether amp/preamp/parts are
    manufactured) does not block representing the list.

- [x] **P2.4 Repair catalogue (BR-REP-1, BR-REP-2).**
  Depends on: P2.2.
  - Scope:
    - `repair_item_types` tree: Guitar (Electric, Bass Guitar, Classical,
      Acoustic), Amplifier, Accessory equipment (Effects and units);
    - `repair_services`: the six services;
    - service ↔ item-type applicability: all six × all four guitar types.
  - Acceptance:
    - the API lists services with their applicable types;
    - the applicability matrix can be edited;
    - the seed matches §1.1;
    - tests cover all of this.
  - Status: Done. Applicability is changed with
    `PUT /catalog/repair-services/{id}/item-types`. An item type used by a
    service cannot be deleted (409). Prices and processes are not included
    (Q7).

- [x] **P2.5 Paint equipment types and maintenance task templates (BR-PNT-1).**
  Depends on: P2.2.
  - Scope:
    - `equipment_types`: Compressor, Spray gun, Ventilation system;
    - `maintenance_task_templates`: tree per equipment type, including the
      spray gun's sub-tasks.
  - Acceptance:
    - the seed matches §1.2;
    - templates nest under their equipment type;
    - tests cover this.
  - Status: Done. A sub-task must share its parent's equipment type, and a
    task's equipment type never changes. Intervals and recording are not
    included (Q11).

- [x] **P2.6 Supply categories and items (BR-PNT-2, BR-PNT-3).**
  Depends on: P2.5.
  - Scope:
    - `supply_categories` and `supply_items`, seeded from §1.2;
    - an item may link to an equipment type, which makes Spray gun one thing
      in both places (BR-PNT-3).
  - Acceptance:
    - the seed matches §1.2;
    - the Spray gun item links to the Spray gun equipment type;
    - "موشتابا دسین" is not seeded while it is unresolved (§7);
    - tests cover this.
  - Status: Done. Categories are top-level rows and items are their
    children, in one `supplies` tree. No stock quantities (Q13).

- [x] **P2.7 Contact channels (BR-CUS-1).**
  Depends on: P2.2.
  - Scope: `contact_channels` tree: Third party; In person; Phone (Call,
    SMS); Online (Website, Telegram, Instagram, Rubika, Bale). These are
    reference data only; per C7 they are not customer access points.
  - Acceptance:
    - the seed matches §1.3;
    - tests cover this.
  - Status: Done.

  P2.2–P2.7 together:
  - migration `0002`, generated against PostgreSQL and checked by the drift
    test;
  - seeded with `python -m app.modules.catalog.cli seed`;
  - routes documented in `CLAUDE.md`.

- [ ] **P2.8 Warranty coverage (BR-WAR-1).**
  Depends on: P2.3.
  - Scope: record which categories warranty covers.
  - Status: **Blocked**: Q16, whether the four warranty categories are the
    same records as the Production categories. Q6, warranty terms, also
    affects the design.

---

## Phase 3: Business modules

Each module below needs business answers before its design. For each one,
once unblocked:

1. write the module design (tables, statuses, rules) in `docs/` and get it
   confirmed;
2. migration with a drift test;
3. models, schemas, routes;
4. permissions defined in the module;
5. audit events for state changes;
6. API tests including 401/403/404/409/422;
7. PostgreSQL run.

- [ ] **P3.1 Customers.** A directory of customers for repairs, warranty and
  sales; no customer accounts (C7).
  Status: **Blocked**: Q15 (which customer data is recorded).
- [ ] **P3.2 Repair orders.** Repair jobs against repair item types and
  services.
  Status: **Blocked**: Q7 (process, statuses, pricing), Q8 (services for
  non-guitar items); needs P3.1.
- [ ] **P3.3 Paint equipment register and maintenance log.** Individual
  equipment and completed maintenance tasks.
  Status: **Blocked**: Q11 (intervals, whether results are recorded).
- [ ] **P3.4 Inventory.** Stock of supply items and products.
  Status: **Blocked**: Q13 (warehouse, stocked items).
- [ ] **P3.5 Purchasing.** Requests and orders for supplies.
  Status: **Blocked**: Q9 (what Purchasing does), Q10 (Paint vs Purchasing).
- [ ] **P3.6 Production orders.** Building electric and bass guitars (C6).
  Status: **Blocked**: Q1 (scope), Q2 (process: Carpentry/CNC/Paint order),
  Q3 (catalogue).
- [ ] **P3.7 Warranty.** Warranty records and claims.
  Status: **Blocked**: Q6 (terms, claims), Q16.
- [ ] **P3.8 Sales.**
  Status: **Blocked**: Q9 (Sales is a placeholder), Q14 (money).
- [ ] **P3.9 Accounting.**
  Status: **Blocked**: Q9, Q14 (currency, tax, invoicing, accounting
  software).
- [ ] **P3.10 Management reporting.**
  Status: **Blocked**: Q9 (Management is a placeholder); depends on the
  modules it reports on.

---

## Phase 4: Access control refinements

- [ ] **P4.1 System users.** Confirm who logs in. Today only workshop
  managers are confirmed (C7). User Manager supports any staff account.
  Status: **Blocked**: Q5.
- [ ] **P4.2 Default roles.** Seed standard roles (for example a workshop
  manager role) with permission sets.
  Status: **Blocked**: Q17 (which roles exist and what each may do).
- [ ] **P4.3 Department-scoped permissions.** Limit data visibility by
  department.
  Status: **Blocked**: Q5, Q17; no business rule says data is scoped today.

---

## Phase 5: Operational readiness

- [x] **P5.1 Structured logging and request IDs.**
  Depends on: none.
  - Scope: JSON-style log lines with a request ID (taken from
    `X-Request-ID` if it is valid, otherwise generated), method, path,
    status, duration, and user ID when known; the request ID is echoed in the
    response header. Never log tokens, passwords, or request bodies.
  - Acceptance:
    - tests check the header, ID propagation, and that the Authorization
      header never appears in logs.
  - Status: Done (`app/core/request_log.py`, `tests/test_request_log.py`).
    - A pure ASGI middleware writes JSON lines to stderr; unhandled errors are
      logged as 500 and re-raised.
    - Uvicorn's access log is off in the image (`--no-access-log`), so there
      is one request log.
    - Smoke-tested with a real uvicorn server against local PostgreSQL: JSON
      lines, `X-Request-ID` echoed, no token or query string in the output.
    - Found and fixed on the way: Alembic's `fileConfig()` disabled every
      existing logger whenever migrations ran in-process.
      `migrations/env.py` now passes `disable_existing_loggers=False`.

- [x] **P5.2 Trusted proxy setting for client IPs.**
  Depends on: P1.1.
  - Scope: client IPs in audit and session records come from
    `X-Forwarded-For` only when the direct peer is a trusted proxy.
  - Acceptance:
    - tests: spoofed header ignored by default; honoured from a trusted
      proxy;
    - `CLAUDE.md` limitation updated.
  - Status: Done, with a different implementation than planned. Uvicorn
    already does this:
    - it applies `ProxyHeadersMiddleware` with `FORWARDED_ALLOW_IPS` (IPs or
      CIDR; default loopback only), and proxy headers are on by default;
    - so there is no new app setting; `client_ip()` reads `request.client`,
      which uvicorn rewrites;
    - `tests/test_proxy_headers.py` runs a real login through that middleware:
      trusted, untrusted (spoofing ignored), and a client-prepended address;
    - documented in `.env.example` and `CLAUDE.md` (`.env` reaches the
      backend container through `env_file`).

- [x] **P5.3 Audit log retention command.**
  Depends on: none.
  - Scope: CLI `prune-audit --older-than-days N` (N required, no default),
    which records its own audit event.
  - Acceptance: tests cover deletion boundary and the required argument.
  - Status: Done (`tests/users/test_audit_and_cli.py`). N must be at least 1.
    The retention period itself is **Blocked** on Q18; the command does
    nothing unless run with an explicit N.

- [x] **P5.4 Backup and restore check.**
  Depends on: P1.3.
  - Scope: verify the `pg_dump` command in `README.md` and a restore into an
    empty database, on local PostgreSQL.
  - Acceptance: a migrated database with sample data survives dump → restore
    → `alembic current` shows head → API reads the data.
  - Status: Done locally (PostgreSQL 15, 2026-11-27).
    - A seeded database (14 departments, catalog, superuser, 87 audit
      events) was dumped with the `README.md` flags (`-Fc`) and restored with
      `pg_restore --no-owner --exit-on-error` into an empty database.
    - `alembic current` reported `0002 (head)`.
    - A real API server on the restored database logged in and read
      everything back.
    - Restore steps written in `docs/OPERATIONS.md` (`README.md` has backup
      but no restore). The Docker form is verified in P6.5.

- [x] **P5.5 Scheduled maintenance jobs documented.**
  Depends on: P5.3.
  - Scope: document how to run `prune-sessions` (and `prune-audit` once Q18
    is answered) on a schedule with Compose.
  - Acceptance: documented.
  - Status: Done in `docs/OPERATIONS.md` rather than `README.md`, to keep
    `README.md` changes to corrections. `prune-audit` stays unscheduled until
    Q18 is answered. The cron form is not verified.

- [ ] **P5.6 Rate limiting at the reverse proxy.**
  - Scope: login rate limiting per IP (lockout is per account today).
  - Status: **Blocked**: the deployment's reverse proxy is not chosen
    (decision D-OPS-1).

---

## Phase 6: Backend completion

- [ ] **P6.1 Cross-module integration tests** on PostgreSQL for every
  implemented module, including migrations from empty to head.
- [ ] **P6.2 Security review.** Authn/authz matrix (every route ×
  permission), escalation rules, input validation, secrets handling, audit
  coverage, dependency audit. Findings fixed or listed.
- [ ] **P6.3 API documentation review.** Every route has a summary, response
  models, and documented error codes in OpenAPI; tags per module.
- [ ] **P6.4 Documentation.** `CLAUDE.md`, `docs/`, and `README.md` (only
  commands and workflows) match the code.
- [ ] **P6.5 Deployment readiness.** P1.7 completed on a Docker host with
  PostgreSQL 17; production order from `README.md` rehearsed (backup →
  build → review SQL → migrate → start).
- [ ] **P6.6 Final verification and sign-off.** All non-blocked tasks done;
  remaining blocked items listed with their questions; full test suite on
  SQLite and PostgreSQL; lint clean.

---

## Session log

- **2026-11-27.** Done: P1.1–P1.6, P1.8, P2.1–P2.7, P5.1–P5.5.
  - Defect fixed: timestamps were not returned in UTC on PostgreSQL (P0.2).
  - Final checks: SQLite 203 passed, 5 skipped (PostgreSQL-only); PostgreSQL
    15: 208 passed; Ruff check and format clean; `uv lock --check` passes.
  - Remaining work is blocked on business questions (Q1–Q18), Docker
    (P1.7), or the reverse-proxy choice (P5.6). Phase 6 runs once Phase 3
    modules exist.

## Decisions and assumptions

Technical decisions made for this roadmap; none is a business rule.

| ID | Decision | Reason |
|---|---|---|
| D-ARCH-1 | Master data (P2.3–P2.7) lives in one `catalog` module with permissions `catalog.read` and `catalog.manage`. | The lists share one shape and one owner (workshop managers, C7). Later modules reference them. |
| D-ARCH-2 | Master-data tables store an English `name` (glossary term) and an optional `name_fa` (the PDF text). | The glossary rule says English in code and API. Keeping the source text costs one column and avoids losing it. |
| D-ARCH-3 | Reference data is seeded by idempotent CLI commands, not data migrations. | Managers may edit or deactivate seeded rows; a re-run must never overwrite their changes. |
| D-ARCH-4 | Seeded rows are never deleted by code; delete is refused while referenced (409). Deactivate instead. | Same rule as departments and users. |
| D-TEST-1 | PostgreSQL tests run when `TEST_DATABASE_URL` is set; SQLite stays the default. | No external database needed for the normal suite (`CLAUDE.md`). |
| D-OPS-1 | Reverse proxy choice and TLS are a deployment decision for the owner. | Not specified anywhere. |

## New business questions raised by this roadmap

Added to [BUSINESS_REQUIREMENTS.md §6](docs/BUSINESS_REQUIREMENTS.md#6-open-questions):

- Q15: What customer data is recorded (name, phone, other)?
- Q16: Are the four warranty categories the same as the Production
  categories?
- Q17: Which staff roles exist, and what may each do?
- Q18: How long must audit events be kept?
