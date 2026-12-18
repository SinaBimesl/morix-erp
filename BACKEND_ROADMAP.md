# MorixERP Backend Roadmap

Task checklist for delivering the complete backend. It is built from
`CLAUDE.md`, `docs/` (business requirements, workflows, domain model), and an
audit of the code on 2026-11-27, reconciled with `AGENTS.md` and the
implementation through 2026-12-18. `AGENTS.md` supersedes conflicting legacy
instructions; historical verification below is labelled by date.

## Developer tooling: project-scoped Graphify (2026-12-18)

- [x] **T-GRAPH-1 Persistent, scoped codebase navigation.** Owner-requested
  tooling task; independent of production release acceptance. Depends on
  existing backend/frontend source and approved documentation.
  - Acceptance: review/pin upstream before project installation, audit excluded
    paths, index both implementations locally, use bounded graph-first queries
    verified against source, exercise incremental updates/freshness/fallback,
    and document reproducible setup and context-size evidence.
  - Reviewed/pinned Graphify 0.9.131 with a separate hashed uv lock/environment.
    Adapted the Codex skill and root/frontend agent policies. The local graph
    indexes allowed source/configs, tests, migrations and Markdown structure;
    excludes agent libraries, private data/assets and generated artifacts.
  - Verified five disposable integration tests: scan/caller exclusions,
    preserved-mtime changes, rename/delete pruning, contract/policy freshness,
    graph/manifest tampering, symlinks and no-op refresh. Tooling Ruff lint/format,
    shell syntax, locked dependency check and whitespace checks passed.
  - Setup/maintenance and limitations: [GRAPHIFY.md](docs/GRAPHIFY.md).
    Graph counts and measured retrieval plus source-verification sizes:
    `graphify-out/morix-verification.json`. Extraction makes no LLM/API calls.
    Missing edges and unsupported/dynamic syntax require targeted source reads.
  - Application source, OpenAPI and owner assets were preserved. PostgreSQL/API
    and migration tests were not rerun for this tooling-only task; existing
    development and production gates below retain their original evidence.
  - Next: use `bash tools/graphify/run status` and task-scoped retrieval for the
    next authorized engineering task; frontend container/actual-host/staff
    acceptance and backend production release gates remain open.

**The owner approved the V1 backend development milestone and authorized
frontend development on 2026-12-18.** Production deployment gates are tracked separately.

## How to use this file

- Work top to bottom. Each task lists what it depends on.
- A task is checked only when all its acceptance criteria pass, together with
  `TEST_DATABASE_URL=... uv run pytest` on disposable PostgreSQL,
  `uv run ruff check .` and `uv run ruff format --check .`.
- Status values:
  - **Done**: implemented and verified.
  - **Partial**: implemented, with parts not yet verified or missing.
  - **Not started**
  - **In progress**
  - **Blocked**: cannot start; the reason is given.
- Business questions refer to [BUSINESS_REQUIREMENTS.md §6](docs/BUSINESS_REQUIREMENTS.md#6-open-questions)
  as Q1, Q2, ... Historical owner-confirmed facts are C1–C7 in §2 of the same
  file; current project instructions are recorded separately there.
- Technical decisions and reversible design assumptions are recorded in
  [Decisions and assumptions](#decisions-and-assumptions) and
  [BACKEND_DESIGN.md](docs/BACKEND_DESIGN.md). A material business policy
  blocks the step that depends on it. Independent work continues.

## Summary

| Phase | Content | Status |
|---|---|---|
| 0 | Foundation: Core and User Manager | Complete and verified on PostgreSQL 17 |
| 1 | Platform hardening and real-database verification | Complete locally on native and container PostgreSQL 17 |
| 2 | Organisation and master data from the PDF and current scope | Done for reference data |
| 3 | Business modules | Approved V1 implemented and verified on PostgreSQL 17 |
| 4 | Access control refinements | Editable templates, custom roles and workshop-wide grants verified |
| 5 | Operational readiness | Daily encrypted backups and 30-day retention implemented. Actual-host activation open |
| 6 | Development milestone and production release | V1 development verification and frontend handoff complete. Actual-host release acceptance open |

## Current audit and next work (2026-12-18)

- **V1.1 update:** U01–U08 are implemented and verified at Alembic 0023:
  484 PostgreSQL tests, 20 real-API browser workflows and 15 frontend unit tests.
  See the V1.1 task checklist at the end and docs/V1_1_WORKFLOWS.md. Next is
  owner/staff/browser/printer acceptance and the existing production gates.
  The V1 evidence below records the earlier approved baseline.

- The V1 implementation is complete through Alembic 0019. Final verification
  passed 465 tests on fresh PostgreSQL 17.12 with zero skips, alongside
  migration/schema checks, permissions, audit and the frontend API handoff.
  Ruff lint/format and the uv lockfile check passed.
- The [frontend handoff](docs/FRONTEND_HANDOFF.md) and
  [OpenAPI contract](docs/openapi.v1.json) cover 136 operations, 129 protected
  operations and 31 grants. The owner approved the backend milestone and
  authorized frontend development on 2026-12-18. Frontend execution follows
  [FRONTEND_ROADMAP.md](FRONTEND_ROADMAP.md). Production gates remain open.
- The isolated release rehearsal passed backup at 0012, SQL review, upgrade
  to 0019, restore, schema drift and restricted-runtime API access. Nginx
  passed syntax and certificate-validated HTTPS against the real API.
- ENOSPC recurred on the host's Btrfs-backed VFS store. Verification recovered
  using a separate tmpfs-backed overlay2 daemon and disposable PostgreSQL
  data. Only named obsolete task images were removed. Original persistent
  volume inventories matched before and after.
- Production gates are the real Ubuntu host, trusted domain and certificates,
  network/proxy configuration, backup endpoint and secrets, timer activation,
  monitoring, staff assignments, audit retention, recovery targets and
  CVE-2026-6653 disposition. See P6.5 and the
  [Ubuntu runbook](docs/UBUNTU_DEPLOYMENT.md).

---

## Phase 0: Foundation (existing code)

Historical baseline, 2026-11-27: 73 tests passed, lint and format clean,
lockfile matched. Current verification is in the session log.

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
  lock timeout. Status: Done on PostgreSQL 15 (P1.4); PostgreSQL 17 remains P6.5.
- [x] **P0.4 Health endpoints.** `/health` (liveness) and `/health/db`
  (readiness, 503 when the database is down). Status: Done.
- [x] **P0.5 Migrations.** Alembic, never run on startup; `migrate` Compose
  profile; PostgreSQL migration and model/migration drift tests.
  Status: Done locally; Compose execution remains P1.7/P6.5.
- [x] **P0.6 Audit log.** `AuditEvent`, `audit.record()`, read API
  `/audit-events` with filters and paging. Status: Done. Retention: P5.3.
- [x] **P0.7 User Manager.** Users, Argon2id passwords, opaque bearer
  sessions, lockout, forced password change, roles and permissions, escalation
  rules, departments tree, teams, CLI (`create-superuser`, `prune-sessions`).
  Status: Done locally, including `SELECT ... FOR UPDATE` concurrency and
  JSONB verification on PostgreSQL 15 (P1.3, P1.5).
- [x] **P0.8 Tooling.** `uv`, Ruff (E/F/UP/B/I, line length 100), pytest,
  Dockerfile (runtime and test stages, non-root), Compose.
  Status: Dockerfile builds, isolated Compose and migration tooling were
  exercised on the updated images. Ruff and the uv lockfile check passed.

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
  - Status: Done; strengthened in P6.2. `tests/test_route_protection.py` uses
    FastAPI's runtime route-context iterator and recurses into mounts, covering
    schema-hidden routes and effective router prefixes. It checks all 66
    protected operations, with an explicit public/docs allowlist and regression
    tests for hidden open/protected, nested and mounted routes. New unsupported
    transports/opaque mounts fail discovery and require review.

- [x] **P1.3 PostgreSQL test harness.**
  Depends on: none.
  - Scope: PostgreSQL is the only database for development and database-backed
    tests. Require an explicit disposable `TEST_DATABASE_URL`; document local
    setup and provide an isolated Compose test stack.
  - Outcome: the whole suite uses PostgreSQL, including transaction tests;
    pure unit tests can run without a database.
  - Acceptance:
    - `TEST_DATABASE_URL=... uv run pytest` passes on PostgreSQL;
    - missing/non-PostgreSQL URLs fail clearly before connecting; never use
      application database settings as a fallback;
    - reject database names without the `_test` suffix before reset/cleanup;
    - no database-related skips or alternative test database engines;
    - the drift test (`test_schema.py`) passes on PostgreSQL;
    - empty → head, populated previous revision → head, safe downgrade and
      model/migration drift checks run on PostgreSQL;
    - Compose declares a separate test database, temporary storage, health
      dependency and isolated network without application credentials/volumes.
  - Status: Done.
    - `tests/database.py` builds the database; the shared fixtures moved from
      `tests/users/conftest.py` to `tests/conftest.py` so every module can use
      them.
    - `tests/test_db.py` uses the migrated PostgreSQL fixture for commit,
      failed-commit and handler-error rollback checks. PostgreSQL timeout and
      concurrent-login tests are mandatory in the full suite.
    - Guard tests in `tests/test_database_config.py` run without a database;
      invalid targets cannot reach `create_engine`, and errors redact credentials.
    - `compose.test.yaml` is standalone (`merp-tests`), uses PostgreSQL 17 on
      tmpfs, no published ports or application volume, and an internal network.
      The old `test` profile was removed from application Compose.
    - Local PostgreSQL 15 verification is recorded in the current session log.
      Docker execution and PostgreSQL 17 remain unverified (P1.7/P6.5).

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
    - Historical PostgreSQL run: 208 passed in 4 min (was 12–15 min).
      Current results are in the session log.

- [x] **P1.7 Docker image and Compose verification.**
  Depends on: none.
  - Scope:
    - build both images;
    - `docker compose up`, the `migrate` profile, and standalone
      `docker compose -p merp-tests -f compose.test.yaml up --build --abort-on-container-exit --exit-code-from tests`;
    - test isolation, tmpfs lifecycle, health dependency, cleanup and pytest
      exit-code propagation, including a deliberate failing test;
    - the Postgres health check on a fresh volume;
    - backend bound to `127.0.0.1` by default.
  - Acceptance: every item in "Current limitations" in `CLAUDE.md` that
    concerns Docker is verified and removed from that list.
  - Status: **Done locally.** Rootless Docker 29.8.1 and Compose 5.5.1 ran
    the full 461-test suite on both the official PostgreSQL 17.12 image and
    the Debian-updated build. The separate failure probe propagated exit
    code 1. Verified tmpfs, no database host port, loopback-only backend
    binding, healthy startup, migration profile, non-root app and teardown.
    Registry access recovered. The local updated build used the signed
    2026-12-14 Debian snapshot because the live mirror served metadata dated
    ahead of the verification host's clock. APT signature checks stayed enabled.

---

## Phase 2: Organisation and master data

Everything here comes from the PDF, owner facts C1–C7 and the current scope in
`AGENTS.md`; no invented business rules.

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
    - flat listings traverse each subtree in depth-first preorder, roots and
      siblings ordered by `sort_order, code`;
    - inactive filtering preserves active descendants, branch order and
      original parent IDs;
    - lint clean.
  - Status: **Done**, verified on PostgreSQL 15.20 on 2026-12-06. Existing CRUD,
    validation, audit, auth and seed behaviour retained; the full suite passes.
    - `reference._tree_order()` iteratively groups the ordered query result
      into subtrees. Filtering happens during output so inactive ancestors do
      not hide or reparent active descendants. Cyclic/inconsistent components
      are emitted once after rooted trees. P6.2 added transaction locks and
      overlapping-request tests preventing cycles in all seven lists and departments.
    - API regression tests cover nested branches, sibling ties and inactive
      ancestors on all seven lists. Pure tests cover a 1,500-level tree and
      defensive cycle traversal. Existing response models/parameters unchanged.
    Changes already implemented before the ordering fix:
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
    §1.4 (`tests/catalog/test_seed.py`). `AGENTS.md` confirms amplifier/preamp
    manufacturing; Q1 now concerns only Parts and Accessories and does not
    block representing the list. Do not rebuild these implemented lists.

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

- [x] **P2.8 Warranty categories (BR-WAR-1).**
  Depends on: P2.3.
  - Scope: seed the four labels under Warranty as a separate catalog taxonomy,
    with the existing reference list's permissions and audit behavior.
  - Acceptance: seed matches PDF §1.5, is repeatable, and leaves existing
    category edits intact. Q6 and Q16 still govern eligibility and claims.
  - Verified on PostgreSQL 18.6 in 163 catalog, permission, audit and
    migration tests. Revision `0003`.

---

## Phase 3: Business modules

Implement independent, nonfinancial slices where scope is established. For
each module:

1. write the bounded-context design in `docs/` (ownership, interfaces,
   application use cases, invariants, tables and statuses), keeping PDF facts,
   project instructions and assumptions distinct; defer decisions that
   determine business policy;
2. migration with a drift test;
3. models, schemas, routes;
4. permissions defined in the module;
5. audit events for state changes;
6. API tests including 401/403/404/409/422;
7. PostgreSQL run.

- [x] **P3.1 Customers.** A directory of customers for repairs, warranty and
  sales; no customer accounts (C7).
  Acceptance: authenticated staff can list, create, update and deactivate
  customer records. Use a display name plus optional phone, email and contact
  channel as a reversible starting point (Q15).
  Verified on PostgreSQL 18.6 in 23 directory, permission, audit and
  migration tests. Revision `0004`.
- [x] **P3.2 Repair orders (C14).** Depends on P3.1 and P2.4.
  Acceptance: intake, diagnosis, approval, repair, quality control with rework,
  handover, and attributed stage history. PostgreSQL verified the full chain,
  rollback and a populated predecessor upgrade with historical work. Revision `0014`.
- [x] **P3.3 Equipment and maintenance (C15).** Depends on P2.5.
  Acceptance: configurable periodic schedules per equipment/task, due dates,
  recorded service, and immutable history. PostgreSQL verified concurrency
  and rollback while recording scheduled work. Revision `0016`.
- [x] **P3.4 Inventory (C13).** One central warehouse with one balance per
  registered reference, a fixed unit, and explicit stock movements. Existing
  inventory ledger and concurrency checks implement this model.
- [x] **P3.5 Purchasing (C12).** Depends on P2.3 and P2.6.
  Acceptance: procure supplies and catalog parts/accessories through the
  existing request and order lifecycle. PostgreSQL verified supply-row
  preservation and explicit warehouse posting. Revision `0013`.
- [x] **P3.6 Production orders (C12).** Depends on P2.3.
  Acceptance: count production progress for confirmed families and catalog
  parts/accessories. PostgreSQL verified both eligible work and rejection of
  classical and acoustic guitars. Uses the same catalog lookup as P3.5.
- [x] **P3.7 Warranty claims (C9).** Depends on P2.8 and P3.1.
  Acceptance: authorized staff submit, review, approve or reject manual claims.
  Preserve inquiries. PostgreSQL verified valid transitions, a concurrent
  decision conflict and rollback. Revision `0015`.
- [x] **P3.8 Sales.** Depends on P3.1.
  Operational orders and fulfillment; the native invoice use cases belong to
  Finance (P3.9).
- [x] **P3.9 Lightweight finance (C8).** Depends on P3.1.
  Acceptance: native invoices, expenses, income and payments; exact amounts,
  attributable changes, repeat-safe settlement and migration verification.
  PostgreSQL verified partial payments, competing overpayment rejection,
  replay, reversal, rollback, migration drift and downgrade refusal with data. Revision `0017`.
- [x] **P3.10 Management reporting.**
  Depends on the implemented operational modules. Acceptance: a separately
  permissioned aggregate of current workload counts. Q9 governs operational
  targets, financial KPIs and distribution.
  Verified on PostgreSQL 17.12. Aggregate reporting, permissions, rollback
  and migration selection passed 98 tests.

---

## Phase 4: Access control refinements

- [x] **P4.1 System users.** Eligible audience: managers, technicians,
  accounting and sales staff; customers have no accounts. Internal customer
  records are permitted.
  Status: Done at audience level, per `AGENTS.md`; User Manager already
  supports staff accounts. Actual assignments remain Q17.
- [x] **P4.2 Editable default and custom roles (C10).**
  `seed-roles` creates four editable templates by code without user assignments.
  PostgreSQL tests verify audit events, repeat safety, retained edits, grant
  isolation and existing escalation rules.
- [x] **P4.3 Workshop-wide permission visibility (C11).**
  Existing permissions apply workshop-wide. Department affiliation remains
  organisational data without record filters.

---

## Phase 5: Operational readiness

- [x] **P5.1 Structured logging and request IDs.**
  Depends on: none.
  - Scope: JSON-style log lines with a request ID (taken from
    `X-Request-ID` if it is valid, otherwise generated), method, path,
    status, duration, and user ID when known; the request ID is echoed in the
    response header. Never log tokens, passwords, or request bodies.
  - Acceptance:
    - tests check the header (including unhandled HTTP 500), ID propagation,
      and that the Authorization header never appears in logs.
  - Status: **Done**, verified on PostgreSQL 15.20 on 2026-12-06.
    `app/main.py` wraps the stack returned
    by FastAPI in `RequestLogMiddleware`, outside its server-error middleware.
    - Default/debug/custom 500 responses retain their body and other headers;
      exceptions are still re-raised. One canonical request-ID header matches
      one request log, including errors raised by middleware or during commit.
    - Request-ID validation now uses a full match, rejecting a trailing newline.
      Streaming failures after response start keep their original status and ID.
    - Regression tests reproduce the former missing-header failure before the
      fix and cover propagated/generated IDs, invalid IDs, custom/debug handlers,
      middleware failures, streaming failures and PostgreSQL commit rollback.
    - A pure ASGI middleware writes JSON lines to stderr; unhandled errors are
      logged with the sent status (500 before response start) and re-raised.
    - Uvicorn's access log is off in the image (`--no-access-log`), so there
      is one request log.
    - Historical normal-response smoke test (2026-11-27) with a real uvicorn
      server against local PostgreSQL: JSON lines, `X-Request-ID` echoed,
      no token or query string in the output. Current error-response regression
      coverage uses the complete ASGI stack through TestClient.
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
      but no restore). The Docker form was exercised in the V1 P6.5 rehearsal.

- [x] **P5.5 Scheduled maintenance jobs documented.**
  Depends on: P5.3.
  - Scope: document how to run `prune-sessions` (and `prune-audit` once Q18
    is answered) on a schedule with Compose.
  - Acceptance: documented.
  - Status: Done in `docs/OPERATIONS.md` rather than `README.md`, to keep
    `README.md` changes to corrections. `prune-audit` stays unscheduled until
    Q18 is answered. The cron form is not verified.

- [x] **P5.6 Rate limiting at the reverse proxy.**
  - Scope: login rate limiting per IP (lockout is per account today).
  - Verified the loopback [Nginx reference](docs/nginx-login.conf) with
    Nginx 1.30.9 and uvicorn. Excess login requests returned JSON 429 and a
    request ID. A separate peer could still sign in, spoofed forwarded
    headers were replaced, and liveness remained available.
  - The actual deployment's proxy placement, TLS and limits remain P6.5
    and D-OPS-1.

- [x] **P5.7 Owner-approved daily recovery automation (C19).**
  Daily systemd timer, encrypted restic upload to remote storage, wall-clock
  30-day retention, isolated tmpfs dump, overlap lock and failure propagation.
  Verified a real PostgreSQL 17 dump through an isolated SFTP service,
  encrypted repository integrity, expired-snapshot removal and restore.
  Ubuntu 24.04 unit syntax and the UTC calendar passed systemd-analyze.
  Live timer activation, remote account and restore drill remain P6.5.

---

## Phase 6: Backend completion

Reviews and integration coverage for existing modules may proceed now. Extend
them as new business modules land; only final completion needs the full scope.

- [x] **P6.1 Cross-module integration tests** on PostgreSQL for every
  implemented module, including migrations from empty to head.
  - Acceptance for current scope (Core, User Manager, catalog):
    - document module interfaces, integration scenarios, executable evidence
      and remaining gaps in an integration matrix;
    - verify permissions, live role/session changes and staff provisioning
      across modules using real API dependencies;
    - verify business data/audit atomicity on success and PostgreSQL failures,
      audit read filters/metadata/privacy and rejected-request rollback;
    - run the full PostgreSQL suite, migrations/schema drift and lint.
  - Baseline verified on PostgreSQL 15.20 on 2026-12-10. Added
    [integration matrix](docs/INTEGRATION_TEST_MATRIX.md) and 76 integration cases.
    Full suite: **328 passed, 0 skipped**; Alembic `0002 (head)`, no drift;
    Ruff lint/format and lockfile checks passed. See the session log below.
  - Extended to the Phase 3 workflows and cross-context writes. PostgreSQL
    coverage includes 24 representative mutations under success, audit
    failure and commit failure across all 32 tables, plus 64 mutation audit
    checks. Readiness coverage includes concurrent writes and the linked
    purchase, inventory, production, sale and reporting workflow.
- [x] **P6.2 Security review.** Authn/authz matrix (every route ×
  permission), escalation rules, input validation, secrets handling, audit
  coverage, dependency audit. Findings fixed or listed.
  Baseline review completed 2026-12-10 and extended to the Phase 3
  operations on 2026-12-14.
  Existing independent-grant, superuser/password-gate, live role/session,
  escalation and atomicity coverage was retained and extended.
  [SECURITY_REVIEW.md](docs/SECURITY_REVIEW.md) documents findings, authentication,
  authorization/escalation, concurrent invariants, runtime route discovery,
  all 42 HTTP mutations' audit events, CLI audit/secret handling and dependency
  evidence. Nine findings were fixed, including hidden-route guard coverage,
  last-superuser/tree-cycle/auth races, secret-bearing error logs/CLI validation,
  password/username validation and CLI/seed audit gaps. One vulnerable
  OpenTelemetry package was patched; all 44 locked external packages scan clean.
  Full PostgreSQL suite: **353 passed, 0 skipped**; Alembic `0002 (head)`, no
  schema drift; Ruff lint/format and lockfile checks passed. Deployment risks
  remain P1.7/P6.5; owner role/scoping and retention decisions remain open.
- [x] **P6.3 API documentation review.** Every route has a summary, response
  models, documented errors, and module tags in OpenAPI. Depends on the
  implemented route and permission inventory verified in P6.1/P6.2.
  - Verified all 69 operations across Core, User Manager, and catalog,
    including success bodies and empty 204 responses, public and bearer
    operations, required permission codes, password-change and escalation
    rules, validation and domain errors, and pagination and ordering.
  - The runtime route inventory and independent permission matrix verify
    OpenAPI coverage. Schema tests cover both 422 payloads and page metadata.
  - V1 covers 136 operations and 31 grants. All 114 previous HTTP operations
    retain their auth declaration and success status. Runtime discovery and
    the independent matrix agree with OpenAPI.
- [x] **P6.4 Documentation.** `CLAUDE.md`, `docs/`, and `README.md` (only
  commands and workflows) match the code.
  - Acceptance: verify documented commands and workflows against current code,
    correct stale auth and operational claims, document integration and
    deployment verification separately, and record bounded-context contracts.
  - Verified documented commands against Compose, CLI, application and test
    entry points. Updated the working guide, integration/security references
    and context contracts. Catalog persistence and seeds load independently of
    routing. 132 catalog and PostgreSQL migration tests passed on 18.6.
- [ ] **P6.5 Actual-host production deployment acceptance.**
  The development release rehearsal passed on isolated PostgreSQL 17.12
  containers using the current database, runtime and migration images.
  Verified backup from 0012, reviewed SQL, upgrade to 0019, model drift,
  restore and re-upgrade, non-root execution, loopback binding, unpublished
  database port and a restricted runtime principal.
  - The supplied Nginx configuration passed syntax checks and HTTPS tests
    against the real API with a trusted local test certificate, login,
    finance authorization and request IDs.
  - Actual-host acceptance still requires the production certificate and
    renewal, measured proxy trust and staff networks, off-host credentials,
    daily job activation and restore drill, alerting and operator ownership.
  - Debian Trixie still lists CVE-2026-6653 without a packaged fix. The image
    retains libxml2. Isolation and restricted runtime access are verified
    mitigations. The release owner must approve a risk disposition or verify
    a supported vendor fix before production release.

- [x] **P6.6 V1 development verification.**
  Fresh PostgreSQL 17.12 passed **465 tests, 0 skipped**, in 162.95 seconds.
  One existing Starlette/httpx deprecation warning remains. Migration
  integrity, permissions, transaction regression, OpenAPI, Ruff lint/format
  and uv lockfile checks passed. Alembic CLI on another empty disposable
  database reported 0019 (head) and no schema drift. Production acceptance
  remains P6.5.

- [x] **P6.7 Frontend handoff.**
  Delivered a runtime-matched OpenAPI snapshot and guidance covering
  authentication, effective grants, workflows, data formats, pagination,
  exact money, replay keys, transaction behavior and errors. The handoff
  records same-origin integration and pending owner approval for frontend
  implementation.

---

## Session log

- **2026-12-18. V1 backend development milestone.**
  - Reviewed the clean worktree at ab47c7a. Preserved project data and
    original Docker stores and volume inventories.
  - Diagnosed ENOSPC on Btrfs during VFS rootfs copies and directory renames.
    The device was fully allocated, with separate data/metadata capacity.
    Current readings began at 19.11 GiB estimated free and 85.25% metadata
    use. Historical peak metadata reservations were not captured.
  - Removed only four named obsolete task images. A smoke container passed,
    but VFS allocation and the first native test run later hit ENOSPC again.
    The failed run is excluded from successful verification.
  - Moved disposable PostgreSQL data, temporary files and a separate overlay2
    Docker store to tmpfs. Exported the current built images through a
    temporary export-directory bind inside the original daemon namespace.
    This recovered release and actual-API HTTPS verification without
    filesystem repair, project-data deletion or persistent-volume deletion.
  - Final full suite passed 465 tests on PostgreSQL 17.12 with zero skips.
    The existing Starlette/httpx warning is recorded. Ruff lint/format and
    uv lock checks passed. Empty-database Alembic CLI upgrade/current/check
    reported 0019 (head) and no upgrade operations.
  - Release rehearsal passed backup, migration to 0019, restore, schema
    drift, runtime database grants, API access and Nginx TLS with a local
    trusted test certificate.
  - OpenAPI snapshot equals the live app contract. It has 136 operations,
    129 permission-protected operations and 31 permissions. The handoff
    documents frontend-facing contracts and workflow assumptions.
  - Development verification and actual-host production gates are now
    separate. Frontend implementation still requires owner approval.

- **2026-12-15. Owner rollout decisions C16–C20.**
  - Added explicit IRR, IRT and USD validation, exact rial/toman conversion,
    and migration 0018. Unknown historical currencies abort for reconciliation.
    Payment currencies remain bound to the document. No mixed total is exposed.
  - Added immutable staff-configured coverage, UTC validity periods, optional
    claim links, warranty.configure and migration 0019. Archive and replace
    terms to preserve the original claim reference. Modular grant delegation
    retains security locking and escalation checks.
  - Full native PostgreSQL 17.12 suite passed **464 tests**. The official
    Compose suite also passed **464 tests**. Both emitted the existing
    Starlette/httpx warning. Schema/drift and predecessor round trips passed.
  - Ubuntu daily job and timer delivered with encrypted off-host backup,
    30-day retention and restore steps. An isolated SFTP PostgreSQL
    backup/restore and expired-snapshot removal passed. Ubuntu systemd unit
    verification and calendar calculation passed.
  - The additional release replay encountered host Btrfs ENOSPC during OCI
    creation and rename. Task-owned image/cache cleanup recovered a smoke
    container, but subsequent creation again failed despite df reporting
    8.2 GB available. The fresh TLS proxy replay also encountered ENOSPC.
    These additional rehearsals remain blocked by the verification host.
    The completed 464-test Compose run remains valid.
  - Retention boundary and invalid-input checks passed. A failed-dump probe
    returned its original error, removed the temporary dump and skipped
    retention. The Ubuntu timer validation used a fixture Docker dependency.
    Ruff lint/format (including the backup helper), shell syntax, uv lock
    and git whitespace checks passed. Changes remain unstaged.
  - Confirmed Debian Trixie still lacks a packaged CVE-2026-6653 fix.
    Preserve the isolated DB and restricted runtime access, and obtain a
    release risk decision. Actual-host TLS, scheduler activation and
    restoration with the production endpoint remain operator acceptance.

- **2026-12-15. Owner-approved V1 implementation and release rehearsal.**
  - Recorded C8–C15. Delivered repair history and handover, configurable
    maintenance and history, dual parts sourcing through the central
    warehouse, manual warranty decisions, native finance and editable staff
    role templates. Kept stock and finance posting explicit across modules.
  - Added revisions `0013`–`0017`. Verified empty upgrades, predecessor
    round trips, legacy rows, guarded populated downgrades and schema drift.
  - **461 passed, 0 skipped** on PostgreSQL 17.12 natively and in Compose
    with Debian updates. One existing Starlette/httpx warning. Authorization
    checks cover 124 protected operations and 30 grants. Audit checks cover
    73 HTTP mutations. The integration suite tests real PostgreSQL locking,
    concurrent decisions, overpayment, retries, and rollback.
  - Ruff lint/format, uv lock check, signed image updates, controlled failure
    exit propagation and the disposable Compose release rehearsal passed.
    Grype reported zero matches for the 44 locked Python packages. Direct
    pip-audit could not reach its feeds successfully.
  - **Next:** actual release host verification and owner approval. Staff
    assignments, retention and recovery targets, and residual image risk
    are listed in the [owner checklist](docs/OWNER_DECISIONS.md).

- **2026-12-15. Backend readiness review.**
  - Reviewed Phase 3 routes, ownership, permissions, transaction handling,
    concurrency, and migrations. Fixed the repair applicability/delete race
    and stale applicability in related catalog responses. Catalog and
    organisation seeds now coordinate with their tree writers.
  - Repair updates can retain and remove existing service links after catalog
    changes. New links require active, applicable records. Production now
    owns manufacturing eligibility and reads active codes from Catalog.
  - Values outside PostgreSQL or UTC bounds return 422. Revision `0012`
    rejects NaN stock and purchasing quantities. Verified empty databases,
    predecessor and downgrade paths, unchanged populated rows, and rollback
    when the upgrade encounters a legacy NaN. Alembic reported `0012 (head)`
    with no schema drift.
  - Extended independent-grant, workflow and rollback coverage. Reviewed all
    114 OpenAPI operations against the baseline. The offset bound and
    repair selection description account for the differences.
  - Final full suite on isolated PostgreSQL **17.12**: **437 passed,
    0 skipped** in 131.96 seconds, with the existing Starlette/httpx warning.
    Ruff lint, format, and lockfile checks passed. The native backup, offline
    SQL, migration, restore and Nginx rehearsals passed through `0012`.
  - **Next:** finish P1.7/P6.5 once the release images are available, then
    complete final sign-off. The [owner checklist](docs/OWNER_DECISIONS.md)
    groups outstanding access, deployment, retention, warranty, financial,
    and operating decisions by priority.

- **2026-12-14. Operational modules, boundaries, and PostgreSQL 17 release checks.**
  - Completed P6.4 and separated catalog models and seeding from routing.
    Added warranty taxonomy, customers, repair intake, equipment and logs,
    inventory movements, purchasing, production, operational sales,
    warranty inquiries and workload reporting. Decisions and policy
    boundaries are in [BACKEND_DESIGN.md](docs/BACKEND_DESIGN.md).
  - Added nine additive revisions, `0003` through `0011`. Tested empty
    upgrades, each new predecessor/upgrade/downgrade edge, offline SQL
    and model drift. Alembic reported `0011 (head)` and no new upgrade
    operations.
  - Full suite on disposable PostgreSQL **17.12**: **410 passed, 0 skipped**
    in 128.20 seconds, with the existing Starlette/httpx deprecation warning.
    Eight migration tests reran successfully after formatting the new
    revision files. Ruff lint and format, lockfile, and whitespace passed.
  - Compared OpenAPI with the starting revision. All 69 existing operations,
    their schema components and the bearer scheme matched exactly.
    Fresh Linux and all-lock pip-audit 2.10.1 scans reported no known
    vulnerabilities across the 44 locked external packages.
  - A local PostgreSQL 17 backup/restore and migration rehearsal verified
    real API startup and restored authentication. The local Nginx reference
    passed per-IP login throttling and trusted-IP checks.
  - Rootless Compose configuration, Buildx checks and an orchestration
    probe passed. Official container verification is blocked by repeated
    PostgreSQL image pull authorization failures. The temporary databases
    and daemon were stopped.
  - **Next:** P1.7 on a host with reliable access to the release images,
    then P6.5 and final owner sign-off. Q6/Q16, Q9/Q14, Q17 and Q18 govern
    outstanding warranty, accounting, access and retention policy.

- **2026-12-13. P6.3 API documentation review for implemented modules.**
  - Added OpenAPI descriptions and error metadata alongside the existing
    routes and in the catalog router factory. Documented applicable
    400/401/403/404/409/422/503 responses, the bearer challenge, health
    payloads, and both shapes of 422 `detail`. Documented pagination for
    users and audit events, audit time bounds, and catalog tree ordering.
  - Compared OpenAPI before and after the edit. All 69 paths and methods,
    operation IDs, parameter and request schemas, success status codes and
    schemas, security requirements, and module tags matched after removing
    descriptive metadata. All schema references resolved.
  - Full suite on disposable PostgreSQL **18.6**: **355 passed, 0 skipped**
    in 71.73 seconds with the existing Starlette/httpx deprecation warning.
    The suite includes migration round trips and offline SQL rendering.
    Alembic reported `0002 (head)` and no schema drift. Six focused OpenAPI
    tests passed after the final wording edits. Ruff lint/format (79 files),
    lockfile, and whitespace checks passed.
  - **Next:** P6.4. Docker CLI and PostgreSQL 17 binaries were unavailable on
    this host. Compose and PostgreSQL 17 deployment verification remain
    P1.7/P6.5/P6.6.

- **2026-12-10. P6.2 security review and fixes for implemented modules.**
  - Completed the review of Core, User Manager and catalog. Findings, severity,
    interfaces, concurrency contract, audit inventory and remaining risks are
    in `docs/SECURITY_REVIEW.md`. Dependency evidence is preserved in
    `docs/DEPENDENCY_AUDIT_2026-12-10.json`, bound to the lockfile SHA-256.
  - Before fixes, **15 regressions failed** on isolated PostgreSQL: the route
    guard missed hidden/mounted routes, exception logging leaked its message,
    HTTP creation accepted a username-equivalent password, oversized login
    names were audited, session pruning had no event, both last-superuser
    races succeeded twice, and all eight trees admitted concurrent cycles.
  - Added stable PostgreSQL transaction advisory locks: security writes lock
    before auth state is loaded; authenticated work/logins share the lock;
    tree writers lock per table and refresh ancestry. Added overlap tests for
    revoked roles/tokens and login during password reset. SessionDep's commit
    before response and rollback semantics remain intact; no manual commits.
  - Runtime route discovery covers hidden, included and mounted routes and
    requires review for new unsupported transports. All 66 protected
    operations reject anonymous callers; the existing 62-operation permission
    matrix remains green. No hidden unprotected business route was found.
  - Error logs retain exception types without secret-bearing messages/traces;
    uvicorn's second ASGI error log is sanitized too. A real uvicorn regression
    verifies both outputs. CLI validation no longer prints input passwords.
    Username/password policy gaps and missing pruning/seed applicability audit
    events were fixed. A runtime inventory test exercises all 42 mutating HTTP
    operations and validates their committed actor/entity/IP events.
  - Dependency scan: `pip-audit` **2.10.1**, Python 3.13, strict pinned-version
    scan. Initial 42-package Linux scan found CVE-2026-126360 /
    GHSA-mf5v-w3w3-f6cg in OpenTelemetry API 1.45.1. Upgraded only that package
    to **1.45.2**, with a uv minimum-version constraint. Final Linux and full
    **44-package** lock scans: **0 known vulnerabilities, 0 skipped packages**.
    Container/OS/native-library scans remain deployment work.
  - Final full suite on fresh isolated PostgreSQL **15.20**:
    **353 passed, 0 skipped**, 1 existing Starlette/httpx deprecation warning,
    **527.64 seconds**. Includes 25 new security cases and all prior integration,
    timeout/lock, migration/UTC, transaction and schema-drift tests.
    CLI `alembic current`: `0002 (head)`; `alembic check`:
    `No new upgrade operations detected.` Temporary server stopped afterward.
    Focused verification also passed (60 tests), plus standalone uvicorn and
    CLI redaction checks. An earlier partial full run was intentionally stopped
    to add the CLI redaction fix; only the final complete run closes acceptance.
  - Ruff check passed; Ruff format check passed (78 Python files);
    `uv lock --check --offline` and `git diff --check` passed.
    Changed Core locking/logging, User Manager auth/handlers/validation/CLI,
    catalog tree/seed audit, regression tests, dependency lock/constraint and
    relevant documentation. No schema/revision or README changes. No staging
    or commits by the agent; the earlier P6.1 work was committed externally as
    `3a342b6` during this session and was preserved.
  - **Remaining risks/blockers:** Docker/PostgreSQL 17 and image/OS scans are
    unavailable locally; proxy/TLS/per-IP rate limiting and release rehearsal
    remain open. Global role/scoping policy (Q17), retention (Q18), backup policy
    and Phase 3 business questions remain owner decisions. Audit storage trusts
    DB operators; no tamper-proof external archive is implemented. No production
    penetration/load test or constant-time proof was claimed.
    **Next:** P6.3 API documentation review; deployment gates remain open.

- **2026-12-10. P6.1 implemented-module integration coverage.**
  - Completed P6.1 for Core, User Manager and catalog. Added
    `docs/INTEGRATION_TEST_MATRIX.md`: existing ownership/interfaces, use cases,
    test evidence for every implemented module, and explicit remaining gaps.
    No Phase 3 business rules or production interfaces were introduced.
  - Added 76 cases in `backend/tests/integration/`. The independent permission
    matrix covers all 62 permission-protected operations with no grants, each
    of 10 grants alone, and superuser, plus the pending-password gate. Exact
    discovery accounts for all 69 documented operations; hidden-route
    discovery remains P6.2.
  - API-created staff/roles/organisation exercise catalog access and Core
    audit end to end. Tests verify immediate role edit/removal/deletion and
    regrant, logout/deactivation/reset/password-change/expiry, the surviving
    password-change session, and cross-module escalation denial.
  - Sixteen mutations each cover success, a real PostgreSQL audit constraint
    failure and a failure after flushing business data and valid audit rows
    during commit. SQLSTATE/column assertions prove the database failure;
    independent snapshots of all 17 tables prove full rollback, including
    joins, session revocations, login counts and audit events. Success checks
    verify changed tables and persisted audit actor/entity/IP/UTC metadata.
  - Preserved the existing catalog-deletion 409 translation of flush integrity
    errors; other injected failures return 500 with a request ID. Rejected
    403/404/409/422 mutations leave all tables unchanged. Additional audit API
    tests cover deletion history, filters, time boundaries, totals/pagination
    and secret exclusion. The intended returned-login-401 commit is covered.
  - Full suite on a fresh isolated PostgreSQL **15.20** cluster:
    **328 passed, 0 skipped**, 1 existing Starlette/httpx deprecation warning,
    **615.05 seconds**. Migration tests passed: empty → head, base/head round
    trip, populated `0001` → head and downgrade, UTC and schema drift.
    CLI `alembic current`: `0002 (head)`; `alembic check`:
    `No new upgrade operations detected.` The temporary server was stopped.
  - Ruff check passed; Ruff format check passed (73 Python files);
    `uv lock --check --offline` and `git diff --check` passed.
    Changed only the new integration tests/matrix, `CLAUDE.md` and this roadmap.
    Application code, API contracts, schemas, migration revisions and README
    are unchanged. Nothing staged or committed.
  - **Remaining gaps / next:** P6.2 security review, including hidden routes,
    concurrent last-superuser/tree-cycle invariants, dependency audit and
    audit-action completeness; P6.3/P6.4 reviews and the documented catalog
    persistence/HTTP coupling remain open. Extend P6.1 as future modules land.
  - **Blockers:** Compose config command exits 127 (`docker: command not found`);
    only PostgreSQL 15 binaries are available. PostgreSQL 17/container/release
    rehearsal remains P1.7/P6.5/P6.6. Phase 3 business questions, role/scoping
    policy (Q17), retention (Q18) and reverse-proxy selection remain unresolved.

- **2026-12-06. Catalog tree ordering and unhandled-error request IDs.**
  - Completed P2.2 and P5.1. Before changing application code, the new
    product-category traversal test and unhandled-500 header test both failed
    on the old implementation (2 expected failures on disposable PostgreSQL).
  - Catalog listings keep their flat response shape and original parent IDs,
    with depth-first preorder and sibling ordering by `sort_order, code`.
    Filtering occurs after traversing the whole hierarchy: active descendants
    of inactive ancestors remain visible in branch order. All seven lists
    have API regression coverage; pure tests cover 1,500-level depth and
    defensive cycle traversal without missing or duplicated rows.
  - Request logging wraps FastAPI's whole middleware stack, including server
    error handling. Generated/default/debug/custom error responses receive
    exactly one canonical request ID matching the single log entry. Existing
    response bodies/other headers, exception propagation and function-scoped
    transaction semantics are preserved. Tests cover endpoint/middleware/commit
    failures, unsafe/generated/propagated IDs and errors after streaming starts.
  - Full suite on fresh isolated PostgreSQL **15.20**: **252 passed, 0 skipped**,
    1 existing Starlette/httpx deprecation warning, 343.82 seconds. No failures.
    The temporary server was stopped afterward.
  - Migration/UTC/lock/transaction/schema-drift tests passed, including empty
    → head, base/head round trip, populated `0001` → head and downgrade.
    CLI `alembic current`: `0002 (head)`; `alembic check`:
    `No new upgrade operations detected.` No schema or migration revision changes.
  - Normalized OpenAPI JSON compared before/after: identical (69 operations).
    Ruff check passed, Ruff format check passed (66 Python files), lockfile
    check passed, and `git diff --check` passed.
  - Changed: catalog traversal, request middleware/application factory, three
    regression test files, this roadmap, `CLAUDE.md` and `docs/OPERATIONS.md`.
    README untouched; no staging or commit.
  - **Blockers:** Docker is still unavailable and only PostgreSQL 15 binaries
    are installed; container execution and PostgreSQL 17 remain unverified
    under P1.7/P6.5. Business and reverse-proxy decisions remain open.
    **Next:** P6.1 integration matrix and remaining coverage for implemented
    modules, followed by the security/API reviews. No Phase 3 policy inferred.

- **2026-12-06. PostgreSQL-only testing and audit reconciliation.**
  - P1.3 complete locally: removed the alternative database engine and
    fallback, ported both transaction tests, added handler-error rollback and
    test-target guards, and made timeout/concurrent-login tests mandatory.
  - Full suite on a fresh isolated PostgreSQL **15.20** cluster:
    **225 passed, 0 skipped**, 1 existing Starlette/httpx deprecation warning,
    319.47 seconds. The temporary server was stopped afterward.
  - Migration checks passed: empty → `0002`, head → base → head, populated
    `0001` → head and downgrade to `0001` preserving the sentinel audit row,
    PostgreSQL offline SQL rendering, and model/schema drift.
    CLI `alembic current`: `0002 (head)`; `alembic check`:
    `No new upgrade operations detected.` No schema changes or migration
    revision edits were needed.
  - Without a database: config and test-target guard selection **28 passed**.
    Ruff check passed, Ruff format check passed (65 Python files),
    `uv lock --check --offline` passed, and `git diff --check` passed.
  - Added standalone `compose.test.yaml`; corrected README/CLAUDE test
    commands. Both Compose YAML files parse; static checks verified a separate
    project/network, temporary database storage, health dependency and no
    application volume, environment file or published port. Commands use
    explicit `-p merp-tests` to override application project-name settings.
  - **Blocker:** `docker compose -p merp-tests -f compose.test.yaml config --quiet`
    returned exit 127: `docker: command not found`. Container builds, runtime
    isolation/cleanup, test exit-code propagation, and PostgreSQL 17 have not
    been verified. P1.7/P6.5 remain open; the production stack is still 17.
  - Reopened P2.2 (tree ordering), P5.1 (missing request ID on unhandled 500)
    and P0.8 (Docker tooling verification). Corrected stale P0 PostgreSQL
    caveats; narrowed Q1, resolved the audience-level Q5/P4.1 via `AGENTS.md`,
    and recorded architectural/API/security review gaps. Current project scope
    is separately attributed in the business documents, preserving C1–C7.
  - **Next:** finish P2.2 tree ordering with regression coverage, then P5.1.
    Business-module decisions, role policy, audit retention and reverse-proxy
    selection remain open. No application behaviour changed; no commit made.

- **2026-11-27.** Done: P1.1–P1.6, P1.8, P2.1–P2.7, P5.1–P5.5.
  - Defect fixed: timestamps were not returned in UTC on PostgreSQL (P0.2).
  - Final checks: SQLite 203 passed, 5 skipped (PostgreSQL-only); PostgreSQL
    15: 208 passed; Ruff check and format clean; `uv lock --check` passes.
  - Historical conclusion that all remaining work was blocked is superseded
    by the 2026-12-06 audit: P2.2, P5.1 and reviews of existing modules are actionable.

## Decisions and assumptions

Technical decisions made for this roadmap; none is a business rule.

| ID | Decision | Reason |
|---|---|---|
| D-ARCH-1 | Master data (P2.3–P2.7) lives in one `catalog` module with permissions `catalog.read` and `catalog.manage`. | The lists share one shape and one owner (workshop managers, C7). Later modules reference them. |
| D-ARCH-2 | Master-data tables store an English `name` (glossary term) and an optional `name_fa` (the PDF text). | The glossary rule says English in code and API. Keeping the source text costs one column and avoids losing it. |
| D-ARCH-3 | Reference data is seeded by idempotent CLI commands, not data migrations. | Managers may edit or deactivate seeded rows; a re-run must never overwrite their changes. |
| D-ARCH-4 | Seed commands never remove existing rows. API deletion is refused while referenced (409); deactivate in-use rows instead. | Existing catalog and department behaviour; users are only deactivated. |
| D-TEST-1 | All database-backed tests require explicit disposable PostgreSQL via `TEST_DATABASE_URL`; no fallback or database-related skips. | `AGENTS.md`; real locks, JSONB, constraints and transaction semantics must be tested. Supersedes the original opt-in policy on 2026-12-06. |
| D-TEST-2 | Test URLs use `postgresql+psycopg` and a database name ending in `_test`. | Reject common accidental application targets before connecting/resetting; callers still provision an isolated disposable database. |
| D-TEST-3 | Standalone `compose.test.yaml` uses a separate project/network and tmpfs PostgreSQL, without application credentials or volumes. | Keep test cleanup independent of development/production data. Verified using Docker Compose. |
| D-OPS-1 | Reverse proxy choice and TLS are a deployment decision for the owner. | Not specified anywhere. |

## New business questions raised by this roadmap

Added to [BUSINESS_REQUIREMENTS.md §6](docs/BUSINESS_REQUIREMENTS.md#6-open-questions):

- Q15: What customer data is recorded (name, phone, other)?
- Q16: Are the four warranty categories the same as the Production
  categories?
- Q17: Which approved grants should each staff member receive?
- Q18: How long must audit events be kept?

## Authorized frontend integration evidence, 2026-12-18

The V1 backend development milestone has owner approval. Frontend work follows
FRONTEND_ROADMAP.md and docs/FRONTEND_VERIFICATION.md. No backend implementation
or API contract changed. The full regression suite passed 465 tests on isolated
PostgreSQL 17.12, zero skips; Alembic current/check remained 0019 with no drift.
The built frontend passed local real-API Nginx TLS desktop/mobile smoke checks.
The new frontend container export is blocked by the local rootless Docker version
endpoint failure; this does not supersede earlier successful backend rehearsals.
Actual-host deployment, backup activation and existing owner/CVE gates remain open.

## Persistent local V1 owner review, 2026-12-18

- [x] **Local workshop review setup** (development only; depends on the approved
  V1 milestone and F8). Isolated PostgreSQL 17.12 cluster/database, restricted
  API DB role, Vite and real API fixtures, private random staff passwords,
  persistent start/stop and interactive confirmed reset are implemented.
  Acceptance/evidence: [docs/LOCAL_REVIEW.md](docs/LOCAL_REVIEW.md), F9 in
  FRONTEND_ROADMAP.md. Full regression on a separate disposable PostgreSQL 17
  database: **465 passed, zero skips**, one existing warning, 184.06 seconds.
  Alembic **0019 (head)** and no drift; Ruff passed, 149 files formatted.
  Browser permission checks and unchanged content across all 36 business tables
  after stop/start passed. No backend behavior, schema, production gate,
  business policy, owner asset or ignore rule changed. Review services are left
  running locally. No staging or commit. Next: owner usability/staff acceptance
  and the existing actual-host/container/production release tasks; no local
  review blocker remains.

## V1.1 workshop usability (owner request, 2026-12-18)

Owner feedback U01–U08 authorizes incremental backend and frontend changes.
This extends V1 development; all existing production release gates remain open.
Implementation details and verification are recorded in docs/V1_1_WORKFLOWS.md.

- [x] **U01 Persian copy convention.** First dependency. Replace the ezafe
  hamza form in application-owned copy with plain heh; enforce in source checks.
  Acceptance: generated Persian copy passes the guard; user-supplied names,
  notes, template text and historical records round-trip without rewriting.
- [x] **U04 Persian permissions.** Depends on U01. Complete Persian module,
  title and description metadata for every grant; group role choices and catalog
  by module. Acceptance: catalog coverage, delegation and permission tests pass.
- [x] **U05 Staff names.** Depends on U01. Minimal authenticated staff directory
  (no account/security/contact fields); resolve all staff references including
  inactive staff. Acceptance: ordinary staff see names without users.read;
  password-change restriction and account API permissions remain enforced.
- [x] **U02 Safe removal.** Depends on U04. Inventory of manageable resources;
  explicit permission-aware delete/deactivate/archive/cancel/void controls.
  Acceptance: history and FK references survive; paid records cannot be voided;
  closed records cannot be reopened; denied actions and audit rollback tested.
- [x] **U03 Inline reference management.** Depends on U02, U05. Add, edit,
  delete or deactivate configurable reference options from applicable forms.
  Acceptance: return to original form with data retained and new choice selected;
  contextual applicability, in-use conflicts and independent grants respected.
- [x] **U08 Internal tasks.** Depends on U04, U05. Tasks with multiple assignees,
  priority, deadline, status, append-only notes and optional business links;
  personal dashboard and separate manager oversight grant. Acceptance: real API
  and browser flows, assignment authorization, audit, UTC, migration round trips.
- [x] **U06 Workshop details.** Depends on U02, U05, U08. Repair and production
  timelines, assignment, append-only notes, material/labor and exact costs.
  Acceptance: permitted transitions only, currency-separated internal totals,
  customer charges remain in Finance, no implicit stock/financial posting;
  new schema, permission, audit and browser regressions pass.
- [x] **U07 Invoice layout builder.** Depends on U01, U02, U04. Versioned reusable
  layouts, RTL drag/reorder plus keyboard controls, editable presentation text,
  components/custom fields, A4 preview and browser print/PDF.
  Acceptance: authoritative amounts/customer/lines come from Finance; template
  edits cannot mutate ledger, money or payments; persistent real API templates,
  permissions, audit and printed RTL/A4 output tested.
- [x] **V1.1 integration closure.** Depends on all above. Full PostgreSQL backend
  regression, migration predecessor/empty upgrade and reversible downgrade,
  schema drift, Ruff, frontend lint/format/type/build/unit and real API browser
  workflows; review-data preservation, owner asset preflight and fresh Graphify.

Development implementation U01–U08 is complete. Evidence:
[docs/V1_1_WORKFLOWS.md](docs/V1_1_WORKFLOWS.md#verification-2026-12-18).
Full PostgreSQL 17.12 suite: **484 passed, zero skips**, 291.05 seconds;
full real-API Chromium suite: **20 passed**, 1.7 minutes; Vitest: **15 passed**.
Alembic **0023 (head)**, empty/predecessor upgrades, base/head and predecessor
round trips, UTC and schema drift passed. Ruff, TypeScript, ESLint, Prettier,
asset preflight, build, lock and generated/live contract parity passed.
Ten launcher safety tests passed, including live-listener rejection and safe
reuse after TIME_WAIT. All captured original columns in 48 review business/
account tables and all 12 owner assets matched across the review restart.
Five existing review accounts retained allowed/denied API access; the runtime
role still has no schema CREATE or audit mutation privilege. No reset, staging,
commit, asset or ignore-rule change. Graphify was refreshed and rechecked.

Next: owner/workshop usability acceptance with explicit staff grants, target
browser and printer acceptance, followed by existing production release gates.
No critical new business decision blocks development. Browser Save as PDF is
the PDF output path; stock, customer charges and internal costs remain explicit
separate workflows. New grants are not silently added to existing editable roles.
Existing deployment/container, TLS, backups, retention, recovery and CVE gates
remain open; V1.1 is not a production release approval.
