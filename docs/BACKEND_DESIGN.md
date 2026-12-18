# Backend boundaries and design assumptions

The business source is [morix-erp.pdf](../morix-erp.pdf). Transcription,
confirmed scope, and unresolved questions live in
[BUSINESS_REQUIREMENTS.md](BUSINESS_REQUIREMENTS.md). The implementation
decisions below define the internal API. They are separate from source facts
and confirmed business policies.

## Contexts and interfaces

| Context | Owns | Interface |
|---|---|---|
| Core | Request transactions, audit storage, logging, operational probes | `SessionDep`, `audit.record`, shared error/paging helpers, `/health` |
| User Manager | Staff identity, sessions, permissions, organisation | `users.deps.require`, permission registration, staff API under `/api/v1` |
| Catalog | Reference classifications, repair service applicability, maintenance tasks | `/api/v1/catalog`, idempotent seed CLI, and read operations such as `catalog.lookups.active_product_classification` |
| Customers | Staff-managed customer directory and active status | `/api/v1/customers`, `customers.lookups.require_active_customer` |
| Repairs | Repair intake, applicable services, and stage history | `/api/v1/repair-orders` |
| Maintenance | Equipment register, periodic schedules, and service history | `/api/v1/equipment` |
| Inventory | Stockkeeping units, balances, and movements | `/api/v1/inventory/items` |
| Purchasing | Supply and catalog part requests and purchase orders | `/api/v1/purchase-requests`, `/api/v1/purchase-orders` |
| Production | Manufacturing orders and quantity progress | `/api/v1/production-orders` |
| Sales | Customer orders and fulfillment status | `/api/v1/sales-orders` |
| Warranty | Internal inquiries and manual claim review | `/api/v1/warranty-inquiries`, `/api/v1/warranty-claims` |
| Finance | Manual invoices, expenses, income and payment ledger | `/api/v1/finance/records` |
| Reporting | Read-only operational order counts | `/api/v1/reports/workload` |

Routers compose in `app/main.py`. Alembic imports persistence models to load
metadata. Catalog ORM declarations and seed helpers are independent of its
router and authorization dependencies. A business context owns its writes and
access rules. It references other contexts by stable UUID through explicit
read interfaces and uses restrictive foreign keys for durable relationships.
Contexts can share a request transaction. Each mutation writes its audit row
in that transaction, with identifiers and changed-field names in place of
contact information or free text.

## Execution scope

- **[Project instruction]** Staff use the internal API. Customers have records
  and no accounts. Manufacturing and repair are separate. Manufactured
  instrument families, amplifiers, and preamps follow current project scope.
- **[Owner C8–C15]** The approved V1 scope includes native finance, staff
  warranty decisions, editable default and custom roles, workshop-wide
  permission checks, dual sourcing for parts and accessories, one central
  warehouse, repair stages through handover, and periodic maintenance.
- **[Open decisions]** Entitlement, prices, taxes, statutory invoices,
  retention, production routing and operating assignments are tracked in the
  [owner checklist](OWNER_DECISIONS.md).

## Warranty taxonomy

**[PDF]** Warranty names four categories (§1.5). **[Design assumption]**
Catalog seeds these names in an independent taxonomy at
`/api/v1/catalog/warranty-categories`. References to production categories
and decisions about eligibility remain Q6/Q16.

**[Design assumption]** Staff can capture a customer's inquiry under an active
warranty category, correct its text and archive it for history. Claims are
separate records with an optional link to an inquiry for the same customer
and category. `warranty.manage` submits claims. `warranty.review` starts
review and approves or rejects with a reason. The claim records each actor
and time. Its row lock serializes competing decisions and a same-result
retry returns the recorded outcome. `warranty.read` governs reads.
Authorized staff may review their own submissions under the V1 default.
The approved workflow represents a manual determination of eligibility.

**[Owner C17, design default]** A separate warranty coverage record stores a
customer, category, item reference, explicit coverage text and ordered UTC
start/end times. warranty.configure controls its creation and archive state.
Terms are immutable so claims can retain their reference to the original
record. Archive superseded terms and create a replacement. Claims may link
matching active coverage. Staff decide the meaning of period boundaries and
coverage during review. No entitlement or duration is generated automatically.

## Customers and repairs

- **[Design assumption]** Customer identity is an internal UUID. A display name
  is required. Phone, email and a catalog contact channel are optional. Names
  and contact values can be shared. Deactivation retains history and prevents
  opening new work against the record. Permissions are `customers.read` and
  `customers.manage`. Audit captures field names without contact values.
- **[Design assumption]** A repair order records one customer, one item type,
  a short description, the reported issue and zero or more applicable catalog
  services. A new selection requires an active item type and an active service
  that applies to it. An open order can keep or remove previous selections
  after the related catalog records change. The audit event records selected
  service IDs when a selection is supplied.
  The order owns intake → diagnosis → approval → repair → quality control →
  readiness for handover → handover. Quality control can send work back for
  rework. Diagnosis and rework require a note. Staff may cancel open work.
  Handover and cancellation close the order. The order and its attributed
  stage history are written under the order lock. Legacy completed orders
  retain their status. Legacy in-progress work can proceed to quality
  control. History dates from release and carries no synthetic entries.
  Permissions are `repairs.read` and `repairs.manage`.
- **[Open decisions]** Pricing, approval assignments, handover evidence and
  additional service policy remain Q7/Q8. Contact-specific fields, retention
  and matching policies can be refined with Q15.

## Workshop operations

These are **[Design assumptions]**. Workflows are staff-driven. A status
change in one context does not create transactions in another.

| Context | Use cases and invariants | Deferred policy |
|---|---|---|
| Maintenance | Give each equipment asset an immutable code and type. Append completed tasks of the matching type to active equipment. The entry records the submitting staff user, UTC performance time, and optional notes. One schedule per asset/task has a 1–3,650 day interval and explicit first due time. Completions later than the previous service recalculate the due time, including on paused schedules. A late-entered older service adds history without moving the due time. The asset lock serializes schedule and service writes. Interval changes apply to future service unless staff also edit the due time. The due queue includes active assets and active schedules. | Default intervals, outcome fields, reminders and history correction (Q11) |
| Inventory | Register one balance per selected catalog supply or product in the central warehouse, in one fixed unit. Append signed decimal movements with a per-item replay UUID. Lock the item row and update the balance, ledger and audit atomically. Require finite quantities and nonnegative balances. | Unit conversion, costing and default stocking (Q13/Q14) |
| Purchasing | Record a request for distinct supplies or parts/accessories, with quantities and units. Product lines are checked against the parts taxonomy when requested and ordered. A request can be cancelled before ordering. Each request can generate one order for its original lines. Record the supplier, optional external reference, and ordered → received or cancelled progress. Inventory changes are separately entered. | Approvals, purchasing ownership, prices, partial receipts and automatic posting (Q9/Q10/Q14) |
| Production | Read the active product classification from Catalog and apply manufacturing scope owned by Production. Parts and accessories qualify via catalog ancestry. Start work, report cumulative completed quantity, and close as completed or cancelled. Completion requires the full planned quantity. Inventory is independent. | Routing, bills of material, make-to-stock vs order, additional families or variants (Q1–Q4) |
| Sales | Record a customer's order with distinct products and positive integer quantities. Advance from open to fulfilled or cancelled. Stock movements are entered in Inventory. | Pricing policy, tax, invoice automation, reservations and returns (Q9/Q14) |

## Finance

**[Design assumptions]** An invoice requires an active customer and at least
one line. Expense and income records use a direct amount. A record carries
one explicitly supplied currency identifier, IRR for rial, IRT for Iranian
toman, or USD. IRT is a local API identifier. Amounts are positive
PostgreSQL decimals with up to four fractional places. The API returns
decimal strings. An explicit read operation converts IRR and IRT at
1 IRT = 10 IRR without rounding, including a fifth decimal place when
converting the smallest supported rial fraction. Payments require the record
currency and mixed currencies have no aggregate total. USD supports identity
conversion only. Computed taxes and statutory invoice numbering require policy.

Records start as editable drafts. Opening freezes the details and enables
payments. Voiding requires a zero net paid amount and retains all entries.
Payments can be partial and use the document currency. Each request UUID is
scoped to the record and bound to the operation and its data. A correction
appends one full reasoned reversal per payment. The document lock serializes
payments, reversals, edits and status changes. Document totals, payment
history and audit commit together. Invoice and income payments are incoming.
Expense payments are outgoing. Financial records are manually entered.
Sales, repair, purchasing and stock actions do not create finance records.

## Staff roles and visibility

**[Owner C10/C11]** Code-defined grants apply workshop-wide. Staff
administration can edit existing roles or create custom ones. Department and
team membership describe the organisation.

**[Design assumption]** `python -m app.modules.users.cli seed-roles` creates
absent `workshop-manager`, `technician`, `sales` and `accounting` roles.
The manager template covers workshop operations, coverage configuration and claim decisions, the
technician template covers repair, maintenance and production, Sales covers
customer and sales records plus claim submission, and Accounting covers
finance and customer reads. Staff require a separate administrator assignment.
Templates omit account administration, role administration, and audit access.
The seed is audited, preserves existing roles by code, and assigns no users.

## Management reporting

**[Design assumption]** Start with status counts for repair, purchase,
production and sales orders. The reporting context combines public count
projections in one SQL statement for a consistent PostgreSQL snapshot.
`reports.read` grants access to the counts. The source permissions govern
access to underlying orders. Reporting exposes counts without contact data,
notes, or financial metrics.

## Deployment and recovery

**[Owner C19/C20]** Ubuntu, Compose, Nginx and TLS host the backend. A daily
restic job encrypts backups to a remote repository and removes this job's
snapshots older than 30 elapsed UTC days. The implementation uses a private
tmpfs dump, verifies successful upload and repository integrity before
retention, and serializes concurrent jobs. Runtime database credentials have
separate grants from migration credentials. The Ubuntu runbook records
installation, TLS, systemd scheduling, retention and restore.

## V1.1 workshop usability boundaries

**[Owner request U01–U08, 2026-12-18]** adds internal tasks, workshop journals
and reusable invoice presentation. See [V1.1 workflows](V1_1_WORKFLOWS.md) for
the safe removal matrix, Persian copy convention and routine assumptions.

- User Manager owns the minimal authenticated directory and active-staff
  validation. Other contexts never read account internals or change grants.
  Persian permission metadata supplements stable English codes/descriptions.
- Tasks owns tasks, assignees and append-only notes. `tasks.read` and
  `tasks.manage` govern personal work; `tasks.oversee` adds workshop-wide
  visibility and delegation. Full manager detail/edit access uses all three.
  Existing editable roles and staff assignments are never silently expanded.
  Optional links currently support Customers, Repairs, Production, Sales and
  Finance. The composition root registers each context's public existence
  reader, and link creation requires its read permission. Those target records
  are retained by their owning contexts, so polymorphic links remain durable.
- Workshop owns staff assignments and append-only operational journals with
  restrictive repair/production FKs. Owning contexts expose row-lock interfaces
  returning whether work is open. Assignment and work writes lock the parent;
  stage transitions use the same parent lock. Closed orders retain journals.
  Inventory exposes a read interface that validates a material's fixed unit;
  workshop entries never write inventory balances or movements.
- `workshop.costs_read` and `workshop.costs_manage` grant internal cost access
  across both order types, independently of Finance and operational journals.
  Signed, reasoned cost adjustments append history. Totals remain separate for
  IRR, IRT and USD. Recording a cost is permitted after completion; recording
  operational work or changing assignment requires an open order.
- Documents owns immutable template versions and invoice presentation, referencing
  Finance by restrictive FK. Finance exposes invoice validation/locking without
  granting external writes. Template edits use expected versions; presentation
  writes use expected revisions. All mutations share SessionDep and audit.
  Required customer/line/total components always render authoritative Finance
  values. Text is plain React text, never executable HTML. Printing uses local
  Persian fonts, A4 CSS and browser PDF output; no tax/numbering policy is added.
- Migrations 0020–0023 add lifecycle flags, task storage, workshop journals,
  production progress events and versioned invoice layouts. Legacy production
  progress is not backfilled with invented actors or dates. Downgrading a schema
  containing V1.1 entries removes those new features' tables: back up first and
  rehearse downgrade only on disposable databases.
