# V1 frontend verification and handoff

The owner authorized frontend development on 2026-12-18. Frontend execution
follows FRONTEND_ROADMAP.md. Backend business contracts and deployment gates
remain unchanged. The frontend is ready for workshop acceptance after the
checks below; production release requires the separate host checklist.

## Interface inventory

| Area | Implemented interface |
|---|---|
| Authentication | Real login/logout, required password change, profile update, current roles/grants, revoked-session cleanup |
| Dashboard | API workload counts, recent repairs, due maintenance and permission-aware shortcuts |
| Catalog | All eight reference lists, hierarchy, create/edit/delete/deactivate and repair-service applicability |
| Customers | Directory, exact server filters, pagination, create/edit and historical references |
| Organisation | Departments, teams, membership and team leadership |
| Administration | Users, password reset/unlock, role assignment, editable/custom roles, permission catalog and delegation limits |
| Repairs | Intake, editable services, diagnosis/approval/work/QC/rework/handover, cancellation and stage history |
| Maintenance | Equipment register, schedules, due queue, schedule edits and dated service history |
| Inventory | Central warehouse registration, exact signed movements, balances and stable retry identifiers |
| Purchasing | Line entry, request cancellation, order issuance, supplier references and receipt/cancellation |
| Production | Product selection, quantity and cumulative progress, completion/cancellation |
| Sales | Customer/product line entry and fulfillment/cancellation |
| Warranty | Inquiries, explicit dated coverage, archive/replacement and manually reasoned claim decisions |
| Finance | Invoice lines, income/expenses, draft editing/status, payments/reversals and explicit IRR/IRT/USD conversion |
| Audit | Server filters, pagination and event details under audit.read |

All 136 reviewed operations have generated typed wrappers. Contract tests check
module routing coverage, companion actions and permissions. Health endpoints
are infrastructure probes. This inventory describes UI availability; it does
not imply that every HTTP operation has an individual browser test. The backend
suite verifies domain, permission, transaction and concurrency cases separately.

## Evidence, 2026-12-18

- PostgreSQL **17.12**, isolated temporary cluster on loopback 55440. Browser
  fixtures and backend pytest use separate disposable *_test databases.
- Backend full suite **465 passed, zero skipped**, one existing Starlette/httpx
  warning, 163.21 seconds. Migration tests include empty/previous upgrades,
  reversible downgrades and schema parity. Alembic CLI **0019 (head)** and
  **No new upgrade operations detected**. Backend Ruff passed, 149 files formatted.
- Clean **npm ci** passed, 334 packages audited and **zero known vulnerabilities**.
  Strict TypeScript, ESLint, Prettier, generated OpenAPI parity and production
  build passed. Owner asset availability and missing-asset failure were checked.
  Source font/logo checksums match the initial inventory.
- Vitest covers exact decimal precision, Persian date/UTC round trips, invalid
  dates, optional filters, nullable clearing, contract coverage, workflow choices
  and safe errors. Final result is **12 passed**.
- **16 real-API Playwright tests passed**. Cases cover staff/role administration and escalation,
  revocation, required password change, independent write grants, all module
  lists, mobile RTL, keyboard focus, XSS escaping, complete repair rework/handover,
  maintenance, purchasing/production/sales, warranty, exact finance including
  income/expenses, payments/reversal, server pagination and a real committed
  stock movement whose response is dropped before retry. The retry preserves
  its request ID and leaves one movement in PostgreSQL.
- Nginx **1.30.9**, built locally with SSL support, serves the production artifact
  and proxies the real API. Syntax, certificate chain/hostname verification,
  SPA deep links, missing asset 404s, font bytes, API 401/request IDs and live
  OpenAPI equality passed. Two desktop/mobile production smoke tests include
  automated accessibility scans with no reported violations. The browser allows
  the temporary self-signed certificate only in this test context; Python
  separately verifies its trust and hostname. No host trust store was modified.

The original Nginx binary lacked SSL support. The rehearsal used a separate
SSL-enabled build and temporary configuration. System Chromium **159.0.8154.58**
was used because the Playwright browser download returned HTTP 403 with a
provider location restriction. No mocked business data replaced API integration.

## Limits and production gates

- Docker static export remains **unverified**. The default socket is absent.
  A fresh isolated tmpfs/overlay2 rootless daemon initialized, but its version
  endpoint panicked in Docker 29.8.1 fillRootlessVersion with the available
  host networking driver. Buildx returned EOF. The daemon was stopped. Existing
  project data and persistent volumes were not deleted or changed.
- The build reports an approximately **801 kB / 227 kB gzip** main JS chunk.
  Dashboard/conversion split separately. Further splitting is a performance
  follow-up if target hardware measurements warrant it; no build failure is hidden.
- Automated accessibility checks cover tested flows; staff keyboard/screen-reader
  acceptance and target browser acceptance remain human release checks.
- Provision ignored owner fonts/logo before CI build. Deploy only the emitted
  static artifact. Owner Git ignore rules and assets remain untouched.
- Actual Ubuntu host, trusted TLS/renewal, VPN/network restrictions, backup and
  restore activation, monitoring, staff assignments, audit retention, recovery
  targets and existing CVE-2026-6653 disposition stay in BACKEND_ROADMAP.md and
  docs/OWNER_DECISIONS.md. This work does not close those gates.

## Architecture and assumptions

The frontend talks only to explicit HTTP contracts. Shared contract-derived
forms/tables use Persian module metadata and one validated dynamic dispatch
boundary; generated wrappers remain statically checked. Backend domains retain
all final invariants and transactions. Stock and finance postings stay explicit.

Tokens remain in memory; reload requires sign-in. Permissions refresh on focus,
after administration changes and on denials. User changes clear cached business
data. Exact decimal strings, currency identifiers and UTC timestamps are preserved;
Persian digits/calendar/Tehran time apply to presentation and input conversion.
Local Vazir is used because no Vazirmatn was supplied. These are documented,
reversible defaults. No tax or warranty-entitlement policy was invented.

Run commands and asset/deployment provisioning are in frontend/README.md.
No staging or commits were performed.


## V1.1 verification extension, 2026-12-18

Final current evidence is in [V1.1 workflows](V1_1_WORKFLOWS.md#verification-2026-12-18):
20 real PostgreSQL-backed Chromium workflows, 15 Vitest tests, full generated/live
165-operation contract parity, build and static checks passed. Pointer dragging,
keyboard alternatives, mobile RTL, Axe and actual A4 PDF output were exercised.
PDF fonts are embedded. User-entered text including the otherwise prohibited
application-copy spelling survives API and presentation round trips.
Owner review data/assets were preserved. Current shared JS output is ~845 kB /
234 kB gzip. Existing production, browser and staff acceptance gates stay open.
