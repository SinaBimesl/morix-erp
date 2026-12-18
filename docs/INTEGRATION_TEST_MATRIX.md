# Implemented backend integration coverage

P6.1 covers Core, User Manager, catalog, and the operational modules recorded
in [BACKEND_DESIGN.md](BACKEND_DESIGN.md). The permissions in test roles are
technical fixtures. Production staff assignments are approved separately.

## Boundaries and use cases

| Owner | Interface used by another module | Current responsibility |
|---|---|---|
| Core | `SessionDep`, `audit.record()`, shared validation/CRUD helpers | One PostgreSQL transaction per request, UTC timestamps, append audit events in the same transaction, HTTP errors and request logs. |
| User Manager | `users.deps` (`require`, `Auth`), `permissions.define` | Authenticate sessions and compute current permission grants on each request. Catalog uses these interfaces; it does not write User Manager tables. |
| User Manager | `/api/v1/auth`, `/users`, `/roles`, `/departments`, `/teams` | Provision internal staff, assign roles/organisation, change passwords, revoke sessions. Organisation membership itself grants no catalog permission. |
| Core + User Manager | `/api/v1/audit-events` | Core owns persistence; User Manager exposes the permission-protected read API for events from every module. |
| Catalog | `/api/v1/catalog/*`, catalog seed CLI | Own reference trees, repair applicability, equipment/task/supply links; use shared auth, transactions and audit. All catalog foreign keys currently stay within catalog. |

The [backend design](BACKEND_DESIGN.md) records the current module boundaries.
Catalog ORM models and seeding can load independently of the router.

## Matrix

All database-backed rows below use disposable PostgreSQL with real Alembic
migrations. `tests/` paths are relative to `backend/`. New cross-module tests
live in `tests/integration/`; existing rule coverage is retained.

| Area / boundary | Verified behaviour | Executable evidence |
|---|---|---|
| Core → PostgreSQL → every model | Empty → head, base/head round trip, populated `0001` → head and downgrade, metadata/schema drift, UTC conversion and naive-time rejection | `tests/users/test_schema.py`; offline rendering of every table in `tests/test_migrations.py` |
| Core health and settings | Liveness, readiness success/unavailability, validated settings and test-target guards; real PostgreSQL readiness leaves business data/audit unchanged | `tests/test_health.py`, `tests/test_config.py`, `tests/test_database_config.py`, `tests/integration/test_rejections.py::test_readiness_uses_postgresql_without_changing_business_data` |
| Core transaction lifecycle | Commit before success; raised handler error and commit failure roll back flushed writes | `tests/test_db.py`; `tests/test_request_log.py::test_commit_failure_returns_500_with_request_id_and_rolls_back` |
| Core request logging → authenticated requests | One ID/log entry, authenticated user, secret/query exclusion, unhandled/default/debug/custom/middleware/stream errors | `tests/test_request_log.py` |
| PostgreSQL timeouts and auth locks | Actual statement/lock cancellation, concurrent login failure counts and one lock event | `tests/test_postgres.py`; connection settings in `tests/test_timeouts.py` |
| User Manager auth and administration | Login, lockout, password policy, profile/user validation, escalation, last-superuser sequential protection, session revocation | `tests/users/test_auth.py`, `test_users.py`, `test_roles.py` |
| User Manager → every protected route | All 129 permission-protected operations are tested with no grants, each of 31 permissions independently, and superuser. All 129 reject a pending password change. The independent matrix matches all 136 OpenAPI operations and the runtime inventory. | `tests/integration/test_permissions.py`; anonymous 401 guard in `tests/test_route_protection.py` |
| User Manager provisioning → organisation → catalog → audit | API-created department, team, role and staff; temporary-password gate; same session continues after password change; catalog write succeeds; unrelated users/org/audit reads denied; administrator reads catalog actor's event | `tests/integration/test_workflows.py::test_staff_onboarding_password_gate_organisation_and_catalog` |
| Role changes → live catalog access | Editing, unassigning or deleting a role removes access on the next request without logging in again; read-only regrant permits reads, then manage regrant permits writes | `tests/integration/test_workflows.py::test_catalog_access_tracks_role_changes_without_relogin` |
| Auth revocation → catalog | Logout, deactivation, password reset/change and expiry reject old-token reads and writes with 401; password-changing session remains usable | `tests/integration/test_workflows.py::test_session_revocation_reaches_catalog_reads_and_writes` |
| Administration escalation → catalog | An admin without catalog grants cannot grant them, assign a stronger role, reset/deactivate a stronger user, strip or delete the stronger role; denied requests create no success audit events | `tests/integration/test_workflows.py::test_catalog_permissions_cannot_be_gained_through_user_administration` |
| Organisation links and invariants | Department cycles/in-use deletion, user/department and team/member links, team name uniqueness and filters | `tests/users/test_org.py`; onboarding and transaction tests |
| Every catalog list → shared auth/audit/validation | CRUD and create/update/delete audit actions for product categories, repair item types/services, equipment types, maintenance tasks, supplies, contact channels and warranty categories; 403/404/409/422 cases, immutable codes, subtree ordering/inactive filtering | `tests/catalog/test_reference_api.py`; all-list permission probes in `tests/integration/test_permissions.py` |
| Catalog relationships | Repair applicability replacement/deduplication, deletion restrictions, equipment/task/supply links, task-parent equipment consistency | `tests/catalog/test_lists.py`; applicability replacement atomicity below |
| CLI seed → migrated DB → API | Confirmed organisation/catalog content, idempotency, preserves edits/deactivation/applicability and unresolved terms; session/audit retention commands | `tests/users/test_org_seed.py`, `test_audit_and_cli.py`, `tests/catalog/test_seed.py` |
| Business data + Core audit atomicity | 28 representative mutations cover the writable contexts, including customer deactivation, repair and sale lines, maintenance entries, stock and its ledger, purchase issuance, production progress and warranty intake. Each case tests success, an audit constraint failure, and a failure at commit after earlier writes flushed. Independent snapshots of all 39 tables verify rollback. | `tests/integration/test_transactions.py::test_business_changes_and_audit_are_atomic` |
| Rejected catalog requests → Core transaction/audit | 403 permission denial, 404 missing entity, 409 duplicate/in-use entity, 422 cycle/unknown link/immutable field: all 39 tables unchanged, no partial supply edit or false success event | `tests/integration/test_rejections.py::test_rejected_catalog_mutations_preserve_all_data_and_audit` |
| Catalog → persisted Core audit → read API | Actor/entity/IP/UTC/details, events survive entity deletion, actor/entity/action/time filters, pagination with total, inclusive lower/exclusive upper time bounds, audit permission isolation | `tests/integration/test_audit.py::test_catalog_audit_survives_deletion_and_filters_and_paginates` |
| Returned auth 401 → committed security evidence | Failed login commits its count and safe audit event; genuine database/audit failures still roll it back; passwords, hashes and bearer tokens absent from audit | `tests/integration/test_audit.py::test_returned_login_failure_commits_only_failure_state_and_safe_audit`; failed-login transaction cases and existing auth tests |
| Proxy trust → session and audit IP | Real login through uvicorn's proxy-header middleware, trusted/untrusted/client-prepended headers | `tests/test_proxy_headers.py` |
| Customers → catalog | Required display name, optional contact fields, paging, deactivation and historical channel references | `tests/integration/test_customers.py` |
| Repairs → customer/catalog | Intake, exact service applicability, service history after catalog edits, closed-order rules | `tests/integration/test_repairs.py` |
| Maintenance → catalog | Asset registration, type-matched tasks, UTC on create and read, historical references | `tests/integration/test_maintenance.py` |
| Inventory → catalog | Fixed unit, idempotent movements, concurrent withdrawal conflict, ledger and balance rollback | `tests/integration/test_inventory.py`, `test_transactions.py` |
| Purchasing/Production/Sales/Warranty → reference records | Request conversion and cancellation, manufacturing scope and progress, sales fulfillment, inquiry archive and restricted reference deletion | `tests/integration/test_purchasing.py`, `test_production.py`, `test_sales.py`, `test_warranty.py` |
| Reporting → order contexts | Committed status counts and independent aggregate permission | `tests/integration/test_reporting.py` |
| All HTTP mutations → audit | 64 mutation operations exercised, including actor/entity/IP, sensitive-field exclusion, and route inventory parity | `tests/users/test_audit_completeness.py` |
| Concurrent catalog and business changes | Applicability updates coexist with catalog metadata edits or a conflicting item-type delete. Concurrent reference seeds yield one set of rows. A purchase request cannot be ordered and cancelled together. A sales write rechecks customer deactivation, and concurrent replay of a stock key creates one movement and one audit event. | `tests/integration/test_readiness.py` |
| Procurement → inventory → manufacturing → sales/reporting | An account with scoped staff grants receives an order, explicitly posts stock, completes production, fulfills a sale, and independently posts the stock changes. It sees aggregate counts without the sales read grant. | `tests/integration/test_readiness.py::test_receiving_producing_and_shipping_require_explicit_stock_transactions` |
| Repairs | Diagnosis and rework notes, handover, stage attribution and preservation of historical completed and in-progress records after a populated upgrade | `tests/integration/test_repairs.py` |
| Catalog → production, purchasing and inventory | A part can use either sourcing route and a single explicit stock balance; ineligible catalog references reject | `tests/integration/test_production.py`, `tests/integration/test_purchasing.py` |
| Warranty, maintenance and finance | Competing warranty outcomes, older maintenance logs overlapping recent service, no concurrent overpayment, payment request replay and audited reversals | `tests/integration/test_warranty.py`, `test_maintenance.py`, `test_finance.py` |
| Staff defaults → role API | Starter role grants are explicit, audited, editable and preserved on rerun | `tests/users/test_audit_and_cli.py` |
| Input and migration boundaries | NUL text, an out-of-range UTC timestamp and an oversized offset return 422 with a request ID and no data changes. Revision `0012` preserves prior business rows, rejects NaN in four numeric fields and rolls back if legacy non-finite quantities exist. | `tests/integration/test_readiness.py`; quantity API checks in `test_inventory.py` and `test_purchasing.py` |

The permission probes intentionally use unknown IDs or missing bodies: allowed
requests must reach validation/lookup (200/404/422), while every unrelated
permission must yield the precise 403. Successful writes are verified by the
workflow, transaction and module tests. This is coverage of the documented
operations; P6.2 now feeds the matrix from runtime route discovery, including
hidden/nested/mounted routes. New unsupported transports require review.

Failure injection keeps normal dependencies, sessions and PostgreSQL constraints.
It does not replace the database with a mock. An SQLAlchemy error listener
verifies PostgreSQL SQLSTATE `23502` and the audit `action` column; the HTTP
response must report failure with one request ID. Catalog deletion already
translates flush integrity errors to 409, which is preserved; unhandled errors
return 500. Both paths must leave the entire committed snapshot unchanged.
Existing request-log tests also check exception propagation and ID/log matching.

## Remaining work outside this integration scope

- Local Compose and native deployment rehearsal passed. Actual release host
  and TLS verification remain in P6.5/P6.6.
- Entitlement, finance and retention policies, along with access assignments
  and rollout, are in the [owner checklist](OWNER_DECISIONS.md).
- Production proxy identity and TLS must be checked in the actual deployment.
  The loopback reference is described in [OPERATIONS.md](OPERATIONS.md).

Run the integration selection with the same explicit disposable PostgreSQL URL
as the full suite:

```sh
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest tests/integration
```

Run the full suite and lint at the integration milestone, using the documented
commands in `CLAUDE.md`. Do not run selections concurrently on one database.

Verified 2026-12-15 on PostgreSQL 17.12: **464 passed, 0 skipped** natively
and in Compose, including migration drift, concurrency and transaction
coverage. Ruff lint/format and the lockfile check passed. The
[roadmap session log](../BACKEND_ROADMAP.md#session-log) records local
deployment evidence and the existing Starlette/httpx warning.

Owner rollout coverage includes explicit IRR/IRT/USD, exact rial/toman
conversion, USD rejection across currencies, payment currency isolation,
unsupported legacy currency migration rollback, configurable warranty
coverage and archived terms retained through claim references.

## Development milestone, 2026-12-18

The final fresh PostgreSQL 17.12 run passed 465 tests, zero skipped, in
162.95 seconds. It used isolated tmpfs data after the Btrfs-backed attempt
encountered ENOSPC. The suite includes every migration predecessor round
trip, metadata drift, authorization, concurrency and transaction checks.
The only warning is the existing Starlette/httpx deprecation.

The current release images passed a separate container backup/restore and
upgrade through 0019. Nginx syntax and trusted test-certificate HTTPS passed
against the real API. OpenAPI export equals the runtime's 136 operations,
including 129 protected operations and 31 permissions. The
[frontend handoff](FRONTEND_HANDOFF.md) records the consumer contract.
