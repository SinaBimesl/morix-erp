# MorixERP V1 frontend roadmap

The owner approved frontend development on 2026-12-18. Backend production
release gates continue in BACKEND_ROADMAP.md. Tasks are complete only after
their acceptance checks pass against the actual API where applicable.

- [x] F0.1 Review backend contract, workflows and owner assets. Evidence in
  docs/FRONTEND_HANDOFF.md and the local asset inventory. Original assets
  and owner-managed ignore rules are preserved.
- [x] F0.2 Establish approved stack, generated client, strict TypeScript,
  linting and asset preflight. Acceptance is reproducible install, contract
  generation, missing-asset failure and production build.
- [x] F1 Design system and application shell. Acceptance includes Persian
  RTL, local font/logo, responsive navigation, accessible controls, consistent
  table/form/dialog states and verified keyboard behavior.
- [x] F2 Authentication and permission-aware dashboard. Acceptance includes
  real login/logout, password-change restriction, current grants, denied routes,
  live workload data and safe session/cache cleanup.
- [x] F3 Master data, customers and organisation. Acceptance includes real
  create/edit/archive, catalog applicability, users, roles and membership
  workflows with server validation and escalation restrictions.
- [x] F4 Repairs and maintenance. Acceptance includes stages/history, rework
  notes, equipment register, schedules, due work and service history.
- [x] F5 Inventory, purchasing, production and sales. Acceptance includes real
  line-entry workflows, progress, issuance/receipt, explicit stock posting,
  request replay and conflict feedback.
- [x] F6 Warranty and finance. Acceptance includes manual terms and claims,
  exact multi-currency records, invoice lines, payments, reversals and explicit
  rial/toman conversion.
- [x] F7 Audit and reporting. Acceptance includes permission-controlled audit
  filters, operational counts and clear empty/error states.
- [x] F8 Integrated verification and deployment handoff. Acceptance includes
  Vitest, production build, real-API Playwright workflows, RTL/mobile,
  accessibility/security checks, contract parity and documented ignored-asset
  provisioning.

## Assumptions and decisions

- Use local Vazir until the owner supplies Vazirmatn. Font metadata confirms
  the supplied family is Vazir.
- Use a right sidebar, restrained neutral surfaces and Morix red as the brand
  accent. The primary operational action and visible focus have consistent
  placement. UI UX Pro Max's minimal enterprise guidance applies. Its generic
  landing-page pattern and Latin typography do not fit this internal Persian ERP.
  The focused ERP/product search returned no verified match.
- Use a same-origin API proxy in development and production. Keep bearer tokens
  in memory, clear cached business data on session changes, and require sign-in
  after a reload. This is a reversible security/usability default.
- Display Persian calendar dates and Persian digits. Store/send backend UTC
  values and exact currency codes. Decimal amounts remain strings.
- Record every implemented module and operation in the interface coverage
  inventory. No fabricated metrics or business records are used.

## Verification and release acceptance

Evidence and the interface inventory are in
[docs/FRONTEND_VERIFICATION.md](docs/FRONTEND_VERIFICATION.md).
The development and production gates are separate.

- [x] Backend regression on isolated PostgreSQL 17.12. All 465 tests passed,
  zero skips, one existing Starlette/httpx warning. Migration round trips,
  concurrency, permissions, audit atomicity and schema drift are included.
  Alembic CLI reports 0019 (head) and no new upgrade operations.
- [x] Clean npm ci, strict TypeScript, generated contract parity, ESLint,
  Prettier, asset preflight and production build. npm audit reports zero
  known vulnerabilities. Asset source checksums are unchanged.
- [x] Real API browser coverage includes role delegation/revocation,
  required password changes, independent write grants, all module lists,
  repair rework/handover, maintenance dates, purchasing/production/sales,
  warranty decisions, finance payments/reversals and uncertain stock retry.
- [x] Local Nginx TLS rehearsal verifies the built SPA, API protection,
  certificate trust, deep links, missing-asset errors, fonts and OpenAPI parity.
  Actual Ubuntu host acceptance is still required.
- [ ] Production container export. Default Docker socket is absent. A fresh
  isolated rootless overlay2 attempt initialized but its version endpoint
  panicked in Docker 29.8.1 fillRootlessVersion with the available host network
  driver. Buildx returned EOF. No container-build success is claimed.
- [ ] Actual-host release acceptance. Provision owner assets in CI, build/export
  the container artifact, install the versioned static release, verify trusted
  TLS and workshop/VPN access, login limits, backups, restore, monitoring,
  staff grants and existing CVE disposition. Preserve BACKEND_ROADMAP.md gates.
- [ ] Owner/workshop usability acceptance with real staff assignments and
  supported target browsers. Local tests used system Chromium 159 because
  the Playwright browser download returned HTTP 403 for this location.

No critical new business question blocks frontend development. Memory-only
sessions require login after reload. The owner may review this reversible default
at usability acceptance. Tax, warranty entitlement, audit retention and recovery
policies remain under the existing owner checklist; no new policy was inferred.

## Implementation decisions and fixes

Use one contract-derived form/table adapter with explicit business module
metadata. Each generated operation remains type checked. The dynamic adapter
validates request bodies and respects backend transaction boundaries. UI state
never performs implicit stock/finance postings. Required PATCH companion fields
are retained even when unchanged. Optional filter fields remain optional when
OpenAPI omits a required list. Reference selectors support permission codes as
well as UUIDs, show applicable repair services and maintenance tasks, and retain
historical references. Dialogs explicitly restore their opening control's focus.

Owner asset and Git ignore changes made concurrently by the owner were preserved.
No staging, commits, history changes or backend implementation edits were made.

## Final development result

Final validation passed **16 real-API Playwright tests**, **12 Vitest tests**,
and **2 production Nginx/TLS browser smoke tests**. TypeScript, lint, formatting,
OpenAPI generation/parity, clean installation and production build passed.
Backend regression remains **465 PostgreSQL 17 tests**, zero skips. Owner asset
checksums are unchanged. No backend code or schema changes were required.

All actionable V1 frontend development tasks are complete for workshop review.
The next task is owner usability acceptance and production container/host
verification under the separate release checklist above.

The repository's newly added graph maintenance instructions were followed with
`graphify update .` (AST-only). Generated graphify-out artifacts and concurrent
owner .codex/frontend instruction files were preserved. The disposable
PostgreSQL server was stopped after verification.

## Persistent workshop review environment, 2026-12-18

- [x] **F9 Local owner review environment.** Depends on F8. Acceptance: isolated
  persistent PostgreSQL 17, real backend/API, Vite hot reload, Persian synthetic
  records across V1, private staff accounts, safe start/stop/confirmed-reset,
  browser permission/RTL checks and restart persistence. Evidence and exact
  commands: [docs/LOCAL_REVIEW.md](docs/LOCAL_REVIEW.md).
  Five role logins and 27 module lists passed in Chromium; a browser-created
  customer and all 36 business-table contents survived stop/start. An actual
  HMR update passed. Backend 465 tests / zero skips, frontend 12 tests, eight
  launcher safety tests, lint/format/build and Alembic 0019/no drift passed.
  Review data, secrets, logs and caches use the already ignored `.env.review/`;
  assets, ignore rules and other data are preserved. No staging or commit.
  **Next:** owner/workshop usability acceptance with real staff assignments;
  production container/host and existing release gates remain open.

## V1.1 owner feedback

Execution and acceptance criteria for U01–U08 are tracked in
[BACKEND_ROADMAP.md](BACKEND_ROADMAP.md#v11-workshop-usability-owner-request-2026-12-18).
Use the existing Persian RTL design system and UI UX Pro Max accessibility
guidance. Preserve form state during inline management and provide buttons for
every drag action. Production release gates above remain open.

V1.1 development verification passed 20 real-API browser workflows, 15 Vitest
tests, TypeScript, ESLint, Prettier, asset preflight, build and generated/live
contract parity. Includes keyboard and pointer invoice reordering, real A4 PDF
with embedded Vazir fonts, 375px invoice accessibility, task delegation/notes,
inline references, safe removal and attributed workshop history.
Backend regression is 484 PostgreSQL 17.12 tests, zero skips; migrations are
at 0023 without drift. Evidence and limits: docs/V1_1_WORKFLOWS.md.
Next: owner usability/staff grants and existing production/browser/printer gates.
