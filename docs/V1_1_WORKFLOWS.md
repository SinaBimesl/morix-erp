# V1.1 workshop workflows

The owner request U01–U08 (2026-12-18) extends the approved V1 internal staff
scope. These are owner requirements, not facts extracted from the business PDF.
Acceptance tasks remain in BACKEND_ROADMAP.md. V1 production gates still apply.

## Persian copy and staff attribution

Application-owned Persian copy uses plain heh (U+0647), without the combining
hamza ezafe form. `backend/tests/test_persian_copy.py` guards application source
and generated review fixture copy. Never transform user input, imported text,
existing records, names, notes or editable template text for this convention.

Permission codes remain stable; Persian module, title and description metadata
is application-owned and complete. Role names remain editable user content.
The authenticated staff directory exposes only UUID, full name and active flag,
including inactive staff for historical attribution. Full accounts still require
users.read. Pending password changes block the directory.

## Safe removal matrix

| Resource | Authorized removal | Integrity rule |
|---|---|---|
| Users | users.manage: deactivate | Self/last superuser/escalation rules retained; revoke sessions |
| Departments, teams | org.manage: delete or deactivate | Referenced departments cannot be deleted |
| Roles, memberships | roles.manage / org.manage: delete | Delegation checks; role audit retains removed grants |
| Catalog options, repair applicability | catalog.manage: delete, edit, deactivate | Immutable codes; referenced/parent options return 409; no cascading history loss |
| Customers, equipment, maintenance schedules | Owning manage grant: deactivate | Retain prior orders and service history |
| Stock items | inventory.manage: deactivate/reactivate | Zero balance required; retain ledger; no new movements while inactive; identical replay remains readable |
| Repair, production, purchase and sales orders | Owning manage grant: cancel open work | Completed/handed-over/received/fulfilled history remains terminal |
| Purchase requests | purchasing.manage: cancel before issuance | Issued request remains linked to its order |
| Warranty inquiry/coverage | warranty.manage / warranty.configure: archive | Coverage terms and historical links remain immutable |
| Warranty claim | warranty.review: archive decided claim | Active review must be decided; archive does not alter the decision |
| Finance records | finance.manage: void | Net paid must be zero; payments corrected by reasoned full reversal |
| Stock movements, service completions, stage events, audit, payments | Historical entries retained | No destructive delete; explicit corrective transactions where supported |

Archiving is a visibility change, not a financial or business reversal. Do not
infer a refund, entitlement, stock posting or changed customer charge.

## Inline configurable options

Reference controls offer creation and management for catalog options, customers,
organisation references and roles when staff hold the corresponding manage grant. The original form stays mounted and keeps its values.
New options are selected after success. Editing/deactivation/deletion and service
applicability use existing authoritative endpoints; conflicts retain input.
Backend validity, reference restrictions and permissions remain authoritative.

## Routine technical assumptions

- Tasks are internal, with workshop-wide manager oversight granted separately.
  Ordinary staff can access tasks they created or are assigned; they cannot
  delegate work to others without oversight. No implicit grant changes to
  existing editable roles or review accounts.
- Material/labor entries track internal operational costs with explicit currency,
  separate from customer charges in Finance. They do not automatically post stock
  or ledger entries. No default rates, taxes or pricing policy is inferred.
- Invoice layout text/custom fields are presentation content. Financial lines,
  currency and totals are read from Finance, with exact decimal strings. Browser
  print provides PDF output; layouts do not create statutory invoice policy.

## Workflow operation

Tasks may link existing customer, repair, production, sales or finance records;
linking checks the source read grant and record existence. Task assignees can
advance status and append notes; creators edit details and managers reassign.
Completed/cancelled tasks can be archived/restored but not reopened. Existing
roles require explicit assignment of the new grants through role management.

Workshop detail pages display attributed timelines and assigned staff, then
separate operational notes/material/labor from internal costs. Operational
entries require open work and explicit UTC performance time. Labor specifies
staff, quantity and unit; material can reference an inventory item and must
use its fixed unit. These are operational observations, not inventory postings.
Use Inventory for an actual stock transaction and Finance for customer charges.
Costs accept signed adjustments with descriptions, preserve request IDs on
retry, and stay separate by currency. No rate or conversion is inferred.

Invoice templates require one customer block, one financial line table and one
totals block. Staff can reorder these and add headings, text, dividers and
custom fields; mandatory data blocks cannot carry replacement financial values.
Saving a template creates an immutable version. A saved invoice presentation
retains its selected version reference, and concurrent edits return 409.
Printing renders the saved/current presentation and authoritative invoice
values into an A4 print portal after fonts load. The print dialog's Save as PDF
provides PDF output; no server PDF service or statutory invoice system is implied.

All persisted mutations use the existing function-scoped transaction and write
attributed audit events without copying free text or credentials into the audit
log. Assignment/status audits contain stable staff IDs so history remains
attributable after deactivation. Historical entries have no destructive UI.


## Verification, 2026-12-18

- Full backend regression: **484 passed, zero skips**, PostgreSQL **17.12**,
  291.05 seconds. Includes independent 38-grant/165-operation permission matrix,
  unauthenticated protection, pending-password restrictions, audit completeness,
  concurrency, request commit/rollback, exact money, terminal workflows and new
  task/document/workshop cases. One existing Starlette TestClient deprecation
  warning remains; no dependency was changed.
- Alembic: **0023 (head)** and no model drift. Real migrations test empty → head,
  base/head and each predecessor upgrade/downgrade/re-upgrade, with retained
  audit sentinel data and UTC behavior. New migrations are additive; no applied
  V1 migration was changed. Destructive rehearsals used disposable `_test` DBs.
- Browser regression: **20 passed** in **1.7 minutes**, real API/PostgreSQL,
  system Chromium 159. Includes all prior V1 security/workflows plus inline
  creation with retained input, staff names and multiple task assignees,
  append-only notes, archive, workshop work/cost/history, invoice persistence,
  real pointer drag and keyboard reorder, unchanged financial records, and A4
  PDF capture through the actual print portal. Axe and 375px RTL checks passed.
- PDF inspection: one A4 page, embedded Vazir and Vazir-Bold, no PDF JavaScript.
  A synthetic sample was emitted to `/tmp/morix-v11-invoice.pdf` and visually
  inspected. Production PDF output uses the browser print dialog.
- Frontend: **15 Vitest tests**, strict TypeScript, ESLint, Prettier, asset
  preflight, production build and generated-client parity passed. Live review
  OpenAPI exactly matches `docs/openapi.v1.json`: **165 operations, 38 grants**.
  Build still reports the large shared JS chunk (~845 kB / 234 kB gzip) and the
  existing font URL notices; the asset plugin emits the required font files.
- Review launcher: **10 safety tests**. A real restart exposed TIME_WAIT being
  mistaken for a listening service. The probe now uses SO_REUSEADDR and listen;
  tests prove live services remain protected and recently closed ports work.
- Review preservation: captured hashes of original columns in **48 business/
  account tables** and **12 owner asset files** matched after stop/start. No
  review reset or reseed occurred. Five existing accounts passed sign-in,
  allowed/denied reads and logout checks. Runtime-role restrictions and live
  database-backed API access passed. Login verification changes only expected
  authentication/audit metadata. Review remains at http://127.0.0.1:5173.
- Ruff lint/format, uv lock check and Git whitespace checks passed. Graphify was
  refreshed locally and status checked after final changes. No cloud indexing,
  dependency installation, staging or commit was performed. Owner assets and
  all ignore rules remain untouched. Existing tracked generated caches may be
  dirty from verification; they remain local and were not staged or removed.

Reproduction uses the repository's documented test targets: `TEST_DATABASE_URL`
pointing at an isolated disposable PostgreSQL `_test` database with
`uv run --locked --offline pytest -q`; frontend `npm test`, `npm run typecheck`,
`npm run lint`, `npm run format:check`, `npm run build`, `npm run api:check`, and
`npx playwright test` with MORIX_WEB_URL/MORIX_E2E_CREDENTIALS directed at a
separate synthetic API/database. Never run mutation browser tests against the
owner's review records. `tools/review/verify.py backend` provisions a temporary
DB for the full backend suite. `verify.py migrations` checks the review head.

## Changed implementation areas and remaining acceptance

| Requirement | Principal changed files/areas |
|---|---|
| U01 | Persian copy in frontend src, source guard in backend/tests/test_persian_copy.py, this convention |
| U02 | inventory and warranty lifecycle APIs/models/schemas, frontend/src/features/lifecycle.ts, migration 0020 |
| U03 | frontend/src/features/forms.tsx and references.tsx; owning APIs retain all invariants |
| U04/U05 | users/permission_labels.py, routes_roles.py, routes_users.py, schemas.py, directory.py; frontend references/modules/i18n |
| U08 | backend/app/modules/tasks, core/record_links.py, owning links.py interfaces, migration 0021; frontend my-tasks/modules/forms |
| U06 | backend/app/modules/workshop, repairs/production workshop interfaces, production history, migration 0022; workspace/value UI |
| U07 | backend/app/modules/documents, finance/links.py, migration 0023; frontend invoice-builder/router/styles |
| Integration | main.py, migrations/env.py, OpenAPI/client artifacts, backend/frontend tests, review launcher safety fix, roadmaps/design/security/handoff and Graphify outputs |

Next is owner/staff usability acceptance, explicit assignment of the new grants,
supported-browser/screen-reader and physical printer acceptance. Existing roles
and business policies remain owner-managed. Internal cost adjustments are
operational records, not financial postings. No statutory tax/numbering,
warranty entitlement, production routing or automatic stock posting is inferred.
Production container/host, TLS, remote backups/restore, monitoring, retention,
recovery and existing vulnerability-disposition gates remain open.

Suggested commit message (not committed):
`feat(workshop): implement V1.1 usability, tasks, workshop journals and invoice layouts`
