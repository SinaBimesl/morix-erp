# Implemented backend integration coverage

P6.1 covers the implemented Core, User Manager and catalog. Phase 3 business
modules do not exist yet; their workflows must extend this matrix when their
business rules are confirmed. No new role policy or department visibility rule
is assumed here. The permissions in test roles are technical test fixtures.

## Boundaries and use cases

| Owner | Interface used by another module | Current responsibility |
|---|---|---|
| Core | `SessionDep`, `audit.record()`, shared validation/CRUD helpers | One PostgreSQL transaction per request, UTC timestamps, append audit events in the same transaction, HTTP errors and request logs. |
| User Manager | `users.deps` (`require`, `Auth`), `permissions.define` | Authenticate sessions and compute current permission grants on each request. Catalog uses these interfaces; it does not write User Manager tables. |
| User Manager | `/api/v1/auth`, `/users`, `/roles`, `/departments`, `/teams` | Provision internal staff, assign roles/organisation, change passwords, revoke sessions. Organisation membership itself grants no catalog permission. |
| Core + User Manager | `/api/v1/audit-events` | Core owns persistence; User Manager exposes the permission-protected read API for events from every module. |
| Catalog | `/api/v1/catalog/*`, catalog seed CLI | Own reference trees, repair applicability, equipment/task/supply links; use shared auth, transactions and audit. All catalog foreign keys currently stay within catalog. |

These are the existing interfaces, rather than a new module design. The known
`catalog.models` → `catalog.reference` dependency still mixes persistence with
HTTP/auth imports. Separating that dependency remains a targeted architectural
follow-up; tests here do not certify import boundaries. No new cross-module
writes or production interfaces are introduced.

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
| User Manager → every protected route | All 62 permission-protected operations tested with no grants, each of 10 permissions independently, and superuser. All 62 also reject a pending password change. Exact matrix accounts for all 69 OpenAPI operations (62 permission + 4 authenticated auth + 3 public). | `tests/integration/test_permissions.py`; anonymous 401 guard in `tests/test_route_protection.py` |
| User Manager provisioning → organisation → catalog → audit | API-created department, team, role and staff; temporary-password gate; same session continues after password change; catalog write succeeds; unrelated users/org/audit reads denied; administrator reads catalog actor's event | `tests/integration/test_workflows.py::test_staff_onboarding_password_gate_organisation_and_catalog` |
| Role changes → live catalog access | Editing, unassigning or deleting a role removes access on the next request without logging in again; read-only regrant permits reads, then manage regrant permits writes | `tests/integration/test_workflows.py::test_catalog_access_tracks_role_changes_without_relogin` |
| Auth revocation → catalog | Logout, deactivation, password reset/change and expiry reject old-token reads and writes with 401; password-changing session remains usable | `tests/integration/test_workflows.py::test_session_revocation_reaches_catalog_reads_and_writes` |
| Administration escalation → catalog | An admin without catalog grants cannot grant them, assign a stronger role, reset/deactivate a stronger user, strip or delete the stronger role; denied requests create no success audit events | `tests/integration/test_workflows.py::test_catalog_permissions_cannot_be_gained_through_user_administration` |
| Organisation links and invariants | Department cycles/in-use deletion, user/department and team/member links, team name uniqueness and filters | `tests/users/test_org.py`; onboarding and transaction tests |
| Every catalog list → shared auth/audit/validation | CRUD and create/update/delete audit actions for product categories, repair item types/services, equipment types, maintenance tasks, supplies and contact channels; 403/404/409/422 cases, immutable codes, subtree ordering/inactive filtering | `tests/catalog/test_reference_api.py`; all-list permission probes in `tests/integration/test_permissions.py` |
| Catalog relationships | Repair applicability replacement/deduplication, deletion restrictions, equipment/task/supply links, task-parent equipment consistency | `tests/catalog/test_lists.py`; applicability replacement atomicity below |
| CLI seed → migrated DB → API | Confirmed organisation/catalog content, idempotency, preserves edits/deactivation/applicability and unresolved terms; session/audit retention commands | `tests/users/test_org_seed.py`, `test_audit_and_cli.py`, `tests/catalog/test_seed.py` |
| Business data + Core audit atomicity | 16 representative mutations across catalog CRUD, roles/permissions, departments, teams/members, user creation/roles/deactivation/password reset, repair applicability, password change and failed login. Each tested for success, a real PostgreSQL audit constraint failure, and a failure after flushing business data and valid audit rows during commit. Independent snapshots of all 17 tables prove complete rollback, including join rows and revoked sessions. | `tests/integration/test_transactions.py::test_business_changes_and_audit_are_atomic` |
| Rejected catalog requests → Core transaction/audit | 403 permission denial, 404 missing entity, 409 duplicate/in-use entity, 422 cycle/unknown link/immutable field: all 17 tables unchanged, no partial supply edit or false success event | `tests/integration/test_rejections.py::test_rejected_catalog_mutations_preserve_all_data_and_audit` |
| Catalog → persisted Core audit → read API | Actor/entity/IP/UTC/details, events survive entity deletion, actor/entity/action/time filters, pagination with total, inclusive lower/exclusive upper time bounds, audit permission isolation | `tests/integration/test_audit.py::test_catalog_audit_survives_deletion_and_filters_and_paginates` |
| Returned auth 401 → committed security evidence | Failed login commits its count and safe audit event; genuine database/audit failures still roll it back; passwords, hashes and bearer tokens absent from audit | `tests/integration/test_audit.py::test_returned_login_failure_commits_only_failure_state_and_safe_audit`; failed-login transaction cases and existing auth tests |
| Proxy trust → session and audit IP | Real login through uvicorn's proxy-header middleware, trusted/untrusted/client-prepended headers | `tests/test_proxy_headers.py` |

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

## Remaining work outside this completion scope

- PostgreSQL 17 and Compose runtime verification remain P1.7/P6.5/P6.6; local
  PostgreSQL 15 evidence is recorded separately in the roadmap session log.
- P6.2's findings and additional security evidence are documented in
  [SECURITY_REVIEW.md](SECURITY_REVIEW.md): concurrent last-superuser/tree-cycle
  and auth-revocation regressions, runtime route discovery, dependency audit,
  secret handling and audit completeness. Deployment risks remain open there.
- P6.3 OpenAPI error documentation and the broader P6.4 documentation review
  remain open. This task changes no API contracts or application code.
- Reverse-proxy/TLS/rate-limit rehearsal, container backup/restore and release
  procedure checks remain operational work. See `OPERATIONS.md` and P6.5.
- Future customer, repair-order, production, inventory, purchasing, warranty,
  sales, accounting and reporting flows need business answers before tests or
  implementation. Default roles, department scoping and retention periods
  remain owner decisions (Q17/Q18).

Run the integration selection with the same explicit disposable PostgreSQL URL
as the full suite:

```sh
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/merp_test uv run pytest tests/integration
```

Run the full suite and lint at the integration milestone, using the documented
commands in `CLAUDE.md`. Do not run selections concurrently on one database.

Verified 2026-12-10 on PostgreSQL 15.20: **328 passed, 0 skipped** in the full
suite, including all 76 new integration cases. Migration/drift, Ruff lint/format
and lockfile checks passed. Exact results, the existing deprecation warning
and Docker/PostgreSQL 17 blockers are recorded in the
[roadmap session log](../BACKEND_ROADMAP.md#session-log).
