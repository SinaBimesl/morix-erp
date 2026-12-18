# Persistent local V1 workshop review

Prepared and verified on 2026-12-18. Open **http://127.0.0.1:5173/** on this
machine. PostgreSQL 17.12, the backend and Vite are left running. Vite serves
the actual React application with hot reload and proxies the real API.

## Daily commands

Run from the repository root, as the same non-root OS user:

```bash
cd /home/zi/morix-erp
python3 tools/review/review.py start
python3 tools/review/review.py status
python3 tools/review/review.py accounts
python3 tools/review/review.py stop
```

`accounts` displays the private login details only in a local terminal. You
can also open `.env.review/accounts.json` privately. Passwords are deliberately
absent from tracked documentation, command arguments and this session report.

`start` is repeatable. It preserves review edits, passwords, balances, histories
and existing records. It applies the repository's Alembic migrations and seeds
only the first initialization. Services detach from the terminal. `stop` stops
only the owned review processes and PostgreSQL cluster; it keeps their data.
After a machine reboot, run `start` again. There is no boot-time service installed.

## Login and staff permissions

| Username | Purpose | Effective access |
|---|---|---|
| `review.admin` | Owner's complete review | Superuser; all modules, staff/roles and audit |
| `review.manager` | Workshop manager | Workshop operations, warranty configuration/review and workload; no finance, staff administration or audit |
| `review.technician` | Technician | Repairs, maintenance and production writes; catalog, customers and inventory reads |
| `review.sales` | Sales staff | Customers, sales and warranty intake; no warranty decisions or coverage configuration |
| `review.accounting` | Accounting staff | Customer reads and finance writes |

Each account has an independent randomly generated 32-character password.
Staff temporary passwords were changed through the real authentication API
during provisioning; the private file contains their final passwords. These
accounts are ready to sign in. The four ordinary roles retain the existing
editable template grants; no real staff assignment or business policy is implied.
Use `review.admin` for the broad owner walkthrough and the other accounts to
review restricted workflows.

You can change passwords through **حساب من**. The launcher never resets a
changed password. Update the private credential record yourself if you want
subsequent scripted verification to use your new password. Browser reloads
require sign-in because the approved frontend keeps tokens in memory. Data
remains in PostgreSQL. Logout revokes the API session.

## Review data and walkthrough

All people, suppliers, prices, terms and operational records are synthetic.
Names and notes label them **نمایشی**. Reference lists come from the existing
approved catalog/org seed commands. Department and role display names are
Persian in this review database only.

- Open the dashboard for real workload counts and overdue maintenance.
- Repairs include all eight stages, a quality-control return for rework, stage
  histories and a handed-over order. All production families are represented:
  electric guitars, bass guitars, RG10 amplifiers, guitar preamps and parts.
- Equipment includes an overdue compressor, serviced equipment with a future
  schedule, and inactive spare equipment. Their task/type references match.
- Inventory has three positive supply balances, explicit receipt/consumption
  histories, and a zero-balance product. Purchasing includes unissued,
  cancelled and issued requests, and ordered/received/cancelled orders.
- Production includes planned, partially completed, completed and cancelled
  orders. Sales includes open, fulfilled and cancelled orders.
- Warranty includes active/archived inquiries and coverage, and submitted,
  in-review, approved and rejected claims. Coverage dates, terms and decision
  reasons are **illustrations, not approved workshop warranty policy**.
- Finance has seven records across IRT, IRR and USD: invoices, income,
  expenses, drafts, open/partially paid/paid/void records and a payment reversal.
  Decimal strings are preserved. No implicit stock or finance posting occurs.
- Organisation, staff, role grants, team membership, all eight master-data
  lists, permissions, audit and reports are populated. There are eight initial
  active customers, one inactive customer, and additional browser-created
  demonstration customers from acceptance checks.

Archived/inactive records need the appropriate list filter. Completed workflow
states are intentionally terminal. Business invariants and permission denials
remain enforced by the backend.

## Explicitly confirmed reset

```bash
python3 tools/review/review.py reset
```

This works only in an interactive terminal. It asks you to type exactly:

```text
RESET morix_review_v1
```

A different answer cancels without stopping services. Non-interactive/piped
invocations are rejected; there is no force flag. After confirmation it stops
the review, saves a PostgreSQL custom-format dump and the existing credential
and seed records under `.env.review/before-reset-<timestamp>-<suffix>/`, replaces
**only** the owned `morix_review_v1` database, creates new demo credentials and
fixtures, and starts the review again. If dumping fails it does not drop the
database. Read the new passwords after a reset. Reset snapshots remain private
and local; they are not an off-machine backup service.

## Isolation and supported setup

| Component | Address / storage |
|---|---|
| Browser / Vite | `http://127.0.0.1:5173/` |
| API through Vite | `http://127.0.0.1:5173/api/v1` |
| Backend health | `http://127.0.0.1:8011/health/db` |
| Backend API docs | `http://127.0.0.1:8011/docs` |
| PostgreSQL | `127.0.0.1:55441`, database `morix_review_v1` |
| Persistent cluster | `.env.review/pgdata/` |
| Private logins | `.env.review/accounts.json` |
| Private DB configuration | `.env.review/config.json` |
| Logs | `.env.review/postgres.log`, `backend.log`, `frontend.log` |
| Browser evidence | `.env.review/browser-verification.json`, `desktop.png`, `mobile.png` |

This uses the repository-documented native PostgreSQL setup, Alembic, the
locked Python environment and existing Vite asset/proxy support. The system
`postgres` is version 18; the launcher rejects it. The existing locally built
17.12 installation was copied from `/tmp/morix-pg17-build/install` into
`.env.review/pgsql` so the review does not depend on temporary build files.
On another machine supply existing version-17 binaries with
`MORIX_REVIEW_PG_BIN=/path/to/postgresql17/bin` on first start. The launcher
never downloads or upgrades PostgreSQL. Python dependencies must be installed
with `cd backend && uv sync --locked`; frontend dependencies with
`cd frontend && npm ci` using the approved Node version (at least 22.12).

The state directory is mode 0700 and secret files are mode 0600. The existing
`.env.*` ignore patterns already exclude it from Git and Graphify. Vite's review
cache also lives there. No ignore rule was changed. Owner fonts and logo are
read directly by the existing asset plugin; source assets remain unchanged,
and build copies go only to `frontend/dist/`.

PostgreSQL requires SCRAM passwords, binds loopback and has no Unix socket.
The migration/bootstrap owner and API runtime role have separate random
secrets. The API's database role is not a superuser or schema owner: it has
business DML, cannot create tables, cannot mutate the migration version, and
cannot update/delete audit rows. The launcher checks the actual server version
and data-directory identity before administrative database operations.

Existing Compose volumes, other PostgreSQL clusters/databases, `.env`, owner
assets and ignore rules were preserved. An incomplete first fixture attempt
was retained as `morix_review_setup_attempt_1` inside this new cluster, with
its credentials under `.env.review/setup-attempt-1/`; it is not used by the app.
No database was dropped to recover that attempt. Interrupted future seeding
fails visibly and preserves partial work; inspect logs before choosing reset.

Run lifecycle commands in the same host process namespace. In Codex this
requires the approved host execution permission for local network services;
sandbox PID namespaces cannot reliably inspect host processes. Namespace,
boot identity, PID start-time and ownership checks protect unrelated services.
An occupied port fails without taking over its existing listener.

## Verification and limits

Actual results on PostgreSQL **17.12**, Python **3.13.18**, Chromium
**159.0.8154.58**:

- Five staff logins, effective permission allow/deny checks and revoked logout
  sessions passed against the real API. API connections use the restricted DB role.
- Chromium visited **27 module lists**, created Persian customer data through
  the UI, verified all five role menus, read-only inventory controls, keyboard
  login, loaded local fonts/logo, RTL desktop/mobile rendering, empty browser
  storage after logout and sign-in after reload. Tested accessibility scans
  found no violations. A temporary self-accepting module demonstrated an actual
  Vite hot-reload update and was removed afterward. No API responses were mocked.
- Full backend regression: **465 passed, zero skipped**, one existing
  Starlette/httpx deprecation warning, 184.06 seconds. A unique disposable
  `*_test` database was created separately and removed afterward. Migration
  tests cover empty/predecessor upgrades, safe downgrade paths and drift.
- Review Alembic CLI: **0019 (head)**; **No new upgrade operations detected**.
- Frontend: **12 Vitest tests**, TypeScript, ESLint, Prettier, asset preflight
  and production build passed. Existing large-chunk warnings remain.
- Backend Ruff passed, **149 files** already formatted; review-tool Ruff and
  **8 safety tests** passed. Reset's non-interactive rejection was exercised
  against the running environment. No confirmed reset was run on its dataset.
- Full stop → all services stopped → start passed. All **36 business tables**
  retained identical row counts and content hashes, including UI-created data.
  Login credentials and role permissions worked after restart. Security/audit
  tables with changing login metadata are excluded from the content comparison.

Useful verification commands (the browser check creates one demo customer):

```bash
backend/.venv/bin/python -m unittest discover -s tools/review -p 'test_*.py'
backend/.venv/bin/python tools/review/verify.py api
backend/.venv/bin/python tools/review/verify.py migrations
node tools/review/browser.mjs
backend/.venv/bin/python tools/review/verify.py snapshot
# stop, start, then:
backend/.venv/bin/python tools/review/verify.py check-snapshot
# Optional integration milestone check; creates its own disposable *_test DB:
backend/.venv/bin/python tools/review/verify.py backend
```

This is a loopback-only HTTP development environment with Vite, not a production
release. Remote devices cannot use their own localhost to reach this machine.
Machine shutdown stops processes; disk data persists and needs manual startup.
There is no scheduled backup, host service, TLS proxy or LAN publication here.
Owner usability/staff assignments, production container/host verification and
all existing release/security/policy gates remain in the two roadmaps. System
Chromium was used; other target browsers still need owner acceptance.


## V1.1 review extension, 2026-12-18

The preserved environment now runs the V1.1 application at Alembic 0023.
All captured original columns across 48 business/account tables and all 12
owner assets matched after restart; existing accounts and allowed/denied access
passed. No reset/reseed occurred. New task, template and internal-cost grants
must be assigned explicitly using an authorized administrator; existing editable
roles and actual staff policy are preserved. The administrator sees all new
features. See docs/V1_1_WORKFLOWS.md for workflows and current verification.
The launcher now distinguishes recently closed TIME_WAIT sockets from live
listeners, with ten safety tests. All reset confirmations remain enforced.
