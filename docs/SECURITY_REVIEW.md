# Security review — implemented backend

The 2026-12-10 P6.2 findings cover Core, User Manager and catalog, including
their HTTP routes, CLI commands, shared transaction and audit infrastructure,
and locked Python dependencies. The Phase 3 review extends that baseline.

## Phase 3 extension, 2026-12-14

- Runtime route discovery, the independent permission matrix, and OpenAPI agree
  on 114 application operations. The 107 permission-protected operations enforce
  27 individual grants and the pending-password gate.
- All 64 HTTP mutations have a committed, attributed audit event in the success
  coverage. Customer contacts and business notes are excluded from audit
  details. Feature-specific read grants control access to those records.
- Foreign keys preserve historical references. Shared locks protect active
  cross-context selections during writes. Order and ledger row locks serialize
  transitions. Inventory tests cover duplicate retries and concurrent overdraw.
- The rollback suite now covers repair and sales lines, purchase issuance, and
  stock balance/ledger changes under real PostgreSQL audit and commit failures.
  Management reporting exposes grouped counts through a separate read grant.
- A loopback Nginx rehearsal verified login throttling, isolation between peer
  IPs, and forwarded-header replacement. Production TLS, proxy topology, and
  owner-approved visibility and retention remain deployment decisions.
- Strict pip-audit 2.10.1 refreshes for Linux and all 44 locked external
  packages reported no known vulnerabilities.

## V1 extension, 2026-12-15

- OpenAPI and runtime discovery cover 136 application operations, 129
  permission-protected operations, 31 grants and 75 audited mutations.
- `warranty.review` controls claim outcomes. Finance uses `finance.read` and
  `finance.manage`. Editable starter roles require explicit assignment and
  carry no role administration or audit access by default.
- Repair and warranty rows serialize stage changes. The equipment row
  serializes schedule changes and service entries. The financial record row
  serializes payment balance updates, request replay and reversals. These
  writes share the request transaction with audit.
- Claim details, reasons, stage notes and payment references stay out of
  audit details. Financial amounts are audited and the audit log requires
  a dedicated grant.

## Findings and fixes

Severity below is a project assessment, except the dependency advisory's
published severity. Regression tests use disposable PostgreSQL migrations.

The 2026-12-15 readiness review verified the Phase 3 routes, permission
boundaries and transaction behavior. Text containing a NUL, timestamps
outside the supported UTC range and offsets outside PostgreSQL's integer
range now reject at validation. The applicability update locks its
referenced keys through commit, closing a delete-and-replace race.
The inventory and purchasing schema rejects direct SQL writes of NaN
quantities with revision `0012`. Cross-context tests cover live deactivation,
conflicting purchase decisions, audit rollback and inventory replay.
The [owner checklist](OWNER_DECISIONS.md) carries the remaining
least-privilege, retention and deployment decisions.

| ID | Finding and impact | Resolution / evidence |
|---|---|---|
| SEC-1 — High | Two concurrent requests could demote both remaining superusers or deactivate each other, leaving zero active superusers. Sequential checks did not protect the invariant. | User/role/security mutations obtain an exclusive transaction lock **before authentication**. Overlapping demotions now yield 200/409; overlapping deactivations yield 200/401, retaining one active superuser. `tests/test_security_concurrency.py::test_last_active_superuser_survives_overlapping_changes`. |
| SEC-2 — Medium | Opposite parent changes could both pass validation and form a cycle in departments or any of the seven catalog trees. | Tree writers serialize with a transaction lock per table; validation reads fresh ancestry after locking. All eight trees have overlapping-request regressions: `test_overlapping_parent_updates_cannot_create_cycles`. |
| SEC-3 — High | Authorization and login could inspect old grants, user flags or credentials while security changes were uncommitted. In particular, a login during password reset could create a session after the reset's revocation query using the old password. | Authenticated operations and logins take a shared security lock; user/role/session/password writers take it exclusively before loading auth state. Requests recheck committed state after waiting. Role removal, old-token catalog writes and login during reset are covered by `test_authorization_and_login_wait_for_security_changes`. |
| SEC-4 — Medium | Request exception tracebacks could include sensitive SQL parameters or arbitrary exception messages. Uvicorn logs re-raised exceptions separately. Bootstrap CLI validation errors also echoed invalid password input. | Request errors log exception type only; a `uvicorn.error` filter removes exception text/tracebacks; app engines hide bound parameters. CLI validation prints messages without input values. Unit regressions plus a real uvicorn subprocess verify both HTTP log paths; CLI has a password-output regression. |
| SEC-5 — Medium | HTTP user creation accepted a password equal to its normalized username, bypassing the documented rule applied by password change/reset and CLI bootstrap. | `UserCreate` validates the existing rule (422); regression checks mixed case. No new composition policy introduced. |
| SEC-6 — Low | Login usernames had no length bound and were persisted in failed-login audit JSON, allowing oversized audit payloads. | Login input is limited to the stored username's 64-character maximum. Oversized input returns 422 and creates no audit row. General body/rate limits remain deployment work. |
| SEC-7 — Low | Session pruning deleted security records without an audit event; catalog seeding initialized repair applicability without recording that relationship change. | `auth.sessions_pruned` records age/cutoff/count/CLI origin in the deletion transaction; audit failure restores deleted sessions. New services seeded with defaults get `repair_service.item_types_set`, with IDs and seed origin. Rerunning the seed produces no extra events. |
| SEC-8 — Coverage gap | The authentication guard used OpenAPI and silently missed schema-hidden or mounted routes. No unprotected business route was found in the current app. | Guard walks registered route contexts, nested routers and mounts, preserving effective prefixes. Tests cover hidden open/protected routes and mounted routes. New WebSocket/Host/opaque mounts fail discovery and require explicit review. |
| SEC-9 — Moderate advisory | Locked `opentelemetry-api` 1.45.1 matched CVE-2026-126360 / GHSA-mf5v-w3w3-f6cg. | Upgraded only that package to 1.45.2; a uv constraint prevents resolving affected older versions. All 44 locked external packages were rescanned with no known vulnerabilities or skipped packages. |

Fifteen new regressions failed on the old implementation before fixes,
including both last-superuser races and every tree-cycle race. The dependency
finding was obtained from a live vulnerability scan and checked against the
[reviewed advisory](https://github.com/advisories/GHSA-mf5v-w3w3-f6cg).
The advisory concerns CPU exhaustion in malformed trace-context extraction;
this review did not demonstrate that carrier reaching this application's
normal HTTP routes. The affected dependency was patched regardless.

## Locking contract

`app/core/locks.py` uses PostgreSQL advisory **transaction** locks with stable
SHA-256-derived 64-bit keys. They are released by the existing function-scoped
`SessionDep` commit/rollback. There are no handler commits or manual unlocks,
no alternate database path, and no schema/migration change. PostgreSQL
documents their transaction lifetime in its
[locking reference](https://www.postgresql.org/docs/17/explicit-locking.html#ADVISORY-LOCKS).

- `users.security`: shared for authenticated requests and login; exclusive
  for user/role mutation, profile/password/session changes, CLI bootstrap and
  session pruning. Logins retain per-user `FOR UPDATE`, so failure counting
  and lockout remain correct while logins for different users can overlap.
- Security locking occurs before querying sessions, account flags or grants.
  No shared-to-exclusive upgrade is attempted. New User Manager writers
  must use `require(..., security_write=True)` or `SecurityAuth`.
- Security locks precede `tree:<table>` locks. Tree-changing routes lock
  before loading the target; ancestry is refreshed during cycle validation.
- A request already holding shared authorization can finish before a
  concurrent revocation commits. Later requests wait and see the new state.
  This orders in-flight work; it does not retroactively cancel completed work.
- The security writer lock is deliberately coarse for this internal workshop
  backend. Slow security writes can queue authenticated requests; app statement
  timeout bounds individual lock waits. Monitor contention before scaling.
- These locks protect cooperating application paths. Database administrators
  can bypass them; direct SQL writes remain privileged operations.

The overlap regressions pause one request after validation and start a second
until it finishes or PostgreSQL reports an advisory-lock waiter. They assert
final database state, rather than relying on a sleep to make a race likely.

## Authentication, authorization and input review

The baseline runtime inventory contained 77 HTTP operations: 69 application operations
and eight methods on four generated documentation routes. Health, login and
the explicit root docs/OpenAPI allowlist are public by design. All other
66 reject anonymous requests; 62 require a code-defined permission and four
authenticated auth operations remain available during mandatory password change.
No additional hidden business, WebSocket or host-based route is implemented.

The P6.1 permission matrix now consumes the runtime inventory too. It tests
all ten grants independently, no grants, superuser and password-change gates.
Role edits/assignment/deletion and user management retain escalation checks:
non-superusers can grant/remove only held permissions, cannot manage stronger
users or promote/manage superusers. Sequential and concurrent revocation,
password changes, deactivation and expiry have PostgreSQL coverage.

Reviewed controls: Argon2id defaults, 256-bit random bearer tokens with only
SHA-256 hashes stored, expiry/revocation, generic login rejection, dummy hash
verification, lockout row locking, DTOs excluding password/session hashes,
extra-field rejection and immutable codes, typed UUIDs, bounded inputs and
bound SQLAlchemy parameters. Profile updates cannot mass-assign privileged
fields. Public user/role schemas and permission codes are unchanged apart
from the intentional login username length bound and password-rule rejection.
Dummy verification reduces timing differences; it is not a constant-time
proof across different stored Argon2 parameters or account states.

No tracked `.env`, `*.pem` or `*.key` path was found. This was
an inspection of tracked files and data handling, not a forensic scan of Git
history or external secret stores. Settings redact the database password;
production debug error responses are disabled by the application factory.

## Audit completeness

`tests/users/test_audit_completeness.py` exercised 42 registered
mutating HTTP operations at the 2026-12-10 baseline. It asserts one committed success event with matching
actor, entity, entity ID and client IP. Its executed operation set must equal
the runtime mutation set; a new mutation cannot silently escape this check.

| Surface | Count | Success actions |
|---|---:|---|
| Auth/profile | 4 | `auth.login`, `auth.logout`, `user.profile_updated`, `auth.password_changed` |
| Users | 5 | `user.created`, `user.updated`, `user.roles_changed`, `user.password_reset`, `user.unlocked` |
| Roles | 3 | `role.created`, `role.updated`, `role.deleted` |
| Organisation | 8 | Department/team create/update/delete, `team.member_set`, `team.member_removed` |
| Catalog | 22 | Seven lists' create/update/delete; `repair_service.item_types_set` |

Additional security events are `auth.login_failed` and `auth.account_locked`.
Failed login is the intentional returned-401 transaction that persists its
failure state/event. CLI bootstrap, organisation/catalog/role seeds, session pruning
and audit pruning are recorded with their CLI/seed origin and no authenticated
actor. A known target's ID on a failed-login event is a claimed account, not
proof that the caller authenticated as it; entity/action/reason/IP provide
that context. Automatic account lock events have no authenticated actor.

Read requests and rejected mutations do not create success events. Rejections
remain in request logs with status/request ID. Persisting a denial event in
the failing business transaction would roll it back. No independent audit
transaction was added. Existing PostgreSQL tests verify business/audit atomicity,
login failure persistence, rollback, event history after deletion, filters,
time boundaries, UTC, pagination and secret exclusion. The audit API is read
only and requires `audit.read`; retention deletion is an explicit trusted CLI.

## Dependency evidence and reproduction

`pip-audit` 2.10.1 ran in a separate temporary Python 3.13 tool environment;
application dependencies remain managed by uv. The first strict scan found
one vulnerability in one of 42 Linux-selected packages. After the patch, both
that scan and an all-lock scan (44 external packages including development
and Windows-only packages) completed with no known vulnerabilities or skips.

[Machine-readable evidence](DEPENDENCY_AUDIT_2026-12-10.json) records package
versions, the fixed advisory, tool version and exact lockfile SHA-256. A feed
scan detects known package advisories; it does not prove absence of all flaws,
or scan OS images, PostgreSQL, CPython or native libraries bundled in wheels.

Routine Linux scan (requires advisory-service network access):

```sh
cd backend
uv export --locked --format requirements-txt --no-hashes --no-emit-project --output-file /tmp/merp-security-requirements.txt
uvx --python 3.13 --from pip-audit==2.10.1 pip-audit --strict --no-deps --disable-pip -r /tmp/merp-security-requirements.txt
```

`--no-deps --disable-pip` audits pinned versions without resolving or installing
them. Artifact hashes remain verified by uv during sync. The all-lock scan
used exact `name==version` entries from `uv.lock`, without platform markers,
so Windows-only packages were queried as well.

## Remaining risks and boundaries

- **Deployment checks:** PostgreSQL 17.12 integration and local backup/restore
  passed. The roadmap tracks Compose, image and OS scans, and production
  topology under P1.7/P6.5/P6.6.
- **Operational risk:** account lockout can be triggered against known users.
  The loopback reference checks per-IP limits and trusted forwarded headers.
  Production rate limits, large request handling and TLS depend on the
  deployment topology. The backend binds to loopback by default.
- **Owner decisions:** approve actual staff grants (Q17), audit retention
  (Q18), recovery policy and future business workflows. Workshop-wide
  permission visibility and editable role templates are owner-confirmed.

## V1 image and lock audit, 2026-12-15

Grype 0.122.1 scanned the release backend and PostgreSQL images, the test
image, and an SBOM of all 44 external packages pinned in `uv.lock`. The
locked-package SBOM reported zero matches. The direct `pip-audit` refresh
could not finish. PyPI presented a certificate with a future validity start
relative to this host, and the OSV query returned HTTP 403.

The images apply Debian upgrades during the build. OpenSSL is at
`3.5.10-1~deb13u1` and glibc is at `2.41-12+deb13u6`. The rebuilt images
have no remaining scanner matches with an available Debian fix. uv
0.13.15 runs in build steps and is absent from the final image filesystems.
The [OpenSSL update](https://security-tracker.debian.org/tracker/DSA-6682-1)
and [glibc update](https://security-tracker.debian.org/tracker/DSA-6693-1)
are tracked in the Debian security advisories.

| Image | Package/advisory matches after updates | Critical | High |
|---|---:|---:|---:|
| Backend | 186 | 0 | 58 |
| Test | 186 | 0 | 58 |
| PostgreSQL | 337 | 1 | 90 |

Grype rated PostgreSQL's `libxml2` CVE-2026-6653 critical. Debian rates it
minor and has no Trixie fix. The API accepts JSON and uses typed,
parameterized queries without SQL/XML. The database port is unpublished;
production still requires an approved risk disposition and restricted
database access. [Debian CVE status](https://security-tracker.debian.org/tracker/CVE-2026-6653)

The backend and test scans also report CPython fixes in later feature
branches. The tested images use Python 3.13.18, the latest published
3.13 release at verification. A change to the approved Python series
requires owner approval. [Python release versions](https://www.python.org/doc/versions/#release-versions)
- **Audit trust:** trusted DB operators can alter/delete events; no tamper-proof
  external archive or cryptographic signing is implemented. Restrict DB access
  and operator log access; retention scheduling requires the owner's period.
- **Review scope:** no external penetration test, exhaustive timing proof,
  external secret-history scan or production load test was performed.

## Historical verification, 2026-12-10

Full suite on fresh isolated PostgreSQL **15.20**: **353 passed, 0 skipped**,
one existing Starlette/httpx deprecation warning, 527.64 seconds. This includes
25 additional security regressions and all previous integration, migration
round-trip, UTC, lock/timeout, transaction and schema-drift coverage. Alembic
CLI reports `0002 (head)` and `No new upgrade operations detected.` The server
was stopped. Ruff lint/format (78 files), lockfile and whitespace checks passed.
No schema/revision or README change; nothing staged or committed by the agent.

The [roadmap session log](../BACKEND_ROADMAP.md#session-log) records the focused
checks, before-fix failures, and newer API and deployment verification.

## Owner rollout verification

C16–C20 add the restricted currency set, explicit rial/toman conversion,
manual coverage configuration and deployment automation. Coverage creation
requires warranty.configure. Managers receive this grant through editable
roles. Role and user administration continue to check delegation against
the caller's own grants under the exclusive security lock.

PostgreSQL 17 verifies supported currencies, failed upgrade rollback with
unsupported legacy data, exact conversion, mismatched payment rejection,
ordered coverage dates, retained terms and claim links. The independent
permission and audit matrices include every added endpoint.

The CVE-2026-6653 review found no Debian Trixie package fix. Database
isolation, typed queries and a restricted runtime principal limit exposure.
They do not remove the vulnerable library from the image. Direct database
users or future SQL/XML features can reach a broader surface and require
review. Release needs a documented risk disposition or a tested vendor
update when available. The approved PostgreSQL 17 series stays in use.
[Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-6653)

Daily encrypted backup and 30-day deletion are owner-confirmed. The job
keeps its plaintext dump in private tmpfs and removes it on exit. Repository
credentials, SSH host keys, monitoring, restore authority and actual
off-host storage need host provisioning. Daily retention runs after a
successful backup and integrity check. A failed job preserves existing
snapshots until a successful run. Audit retention remains unresolved.

## Development milestone security review, 2026-12-18

The current rebuilt database image uses PostgreSQL 17.12, glibc
2.41-12+deb13u6, OpenSSL 3.5.10-1~deb13u1 and libxml2
2.12.7+dfsg+really2.9.14-2.1+deb13u3. PostgreSQL links libxml2.
Debian continues to list CVE-2026-6653 as vulnerable in Trixie with no DSA.
Package remediation remains a production release decision.
[Debian CVE status](https://security-tracker.debian.org/tracker/CVE-2026-6653)

The exposure review found no SQL/XML parsing calls in application code.
Requests use typed JSON schemas and parameterized queries. The release
rehearsal verified an unpublished database port, a non-owner runtime login
without schema CREATE or audit DELETE privileges, and successful audited
finance operations under that login. These controls limit application and
network exposure. Privileged direct SQL access still reaches PostgreSQL's
XML surface, so it remains restricted to reviewed operators.
[PostgreSQL XML support](https://www.postgresql.org/docs/17/functions-xml.html)

Nginx syntax, HTTPS readiness, API sign-in, permission-protected finance
reads and request IDs passed using the supplied configuration and a trusted
local test certificate. Real certificate issuance, renewal and production
proxy identity remain actual-host checks. The versioned frontend handoff
records the authentication, grant and error-handling contract.

The final development run passed 465 PostgreSQL 17.12 tests with zero skips.
It includes permission isolation, escalation prevention, runtime route
protection, audit completeness and real concurrency/rollback checks.
The exported OpenAPI contract matches the live application. The checked-in
snapshot SHA-256 is
57afe547383406039662d673e471367bf8bfcd89cc7bf2af188e570d486f32ce.


## V1.1 application security extension, 2026-12-18

The full PostgreSQL regression passed **484 tests, zero skips**, including
independent route/grant coverage, audit completeness and new task/document/
workshop cases. The new directory is authenticated and blocked until password
change; it returns only staff ID, name and active flag. Account/security/contact
fields remain behind the existing user permission. Task access is creator/
assignee scoped; oversight and delegation need explicit grants. New grants do
not silently expand existing roles. Links validate existence and source grants.

Workshop journals and costs have restrictive FKs, parent locks and replay keys.
Operational work, internal costs and Finance remain separate writes and grants.
Assignments/status audits retain staff IDs without note/contact text. Template
updates append immutable versions with optimistic checks. Financial blocks are
mandatory and render Finance values; the presentation API never changes money,
customer, financial lines, status or ledger. Layout content is bounded plain
text, rendered through React without HTML execution or external uploads.

Real browser checks covered escaped business text, delegation/revocation,
session isolation, mandatory password change, uncertain retries and the new
flows. Existing five review accounts and runtime DB grants were verified after
restart; no schema CREATE, audit UPDATE/DELETE or migration writes are granted
to the runtime role. Live OpenAPI matches the generated 165-operation snapshot.
No dependency or production deployment was changed. This is a source/test review,
not a penetration test. Existing vulnerability, host/network/TLS, backup,
retention, recovery and owner release gates remain open.
