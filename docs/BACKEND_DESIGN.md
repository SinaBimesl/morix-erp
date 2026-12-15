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
| Catalog | Reference classifications, repair service applicability, maintenance tasks | `/api/v1/catalog`, idempotent seed CLI, and read operations such as `catalog.lookups.active_product_code` |
| Customers | Staff-managed customer directory and active status | `/api/v1/customers`, `customers.lookups.require_active_customer` |
| Repairs | Repair intake, selected services, and order progress | `/api/v1/repair-orders` |
| Maintenance | Equipment register and completed maintenance entries | `/api/v1/equipment` |
| Inventory | Stockkeeping units, balances, and movements | `/api/v1/inventory/items` |
| Purchasing | Supply requests and purchase orders | `/api/v1/purchase-requests`, `/api/v1/purchase-orders` |
| Production | Manufacturing orders and quantity progress | `/api/v1/production-orders` |
| Sales | Customer orders and fulfillment status | `/api/v1/sales-orders` |
| Warranty | Internal inquiries by customer and warranty category | `/api/v1/warranty-inquiries` |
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
- **[Design assumption]** Implement the smallest useful records and workflows
  when the underlying business activity is established. Use explicit,
  reversible technical defaults for data-entry fields and nonfinancial
  progress tracking. Existing role administration can grant feature-specific
  permissions. Staff role presets and department visibility require owner
  policy.
- **[Open decisions]** Warranty entitlement and claims, prices, taxes,
  accounting integration, retention periods, and production routing or other
  mandatory cross-department workflows require owner policy. The
  [owner checklist](OWNER_DECISIONS.md) groups the source questions with
  recommended starting points for approval.

## Warranty taxonomy

**[PDF]** Warranty names four categories (§1.5). **[Design assumption]**
Catalog seeds these names in an independent taxonomy at
`/api/v1/catalog/warranty-categories`. References to production categories
and decisions about eligibility remain Q6/Q16.

**[Design assumption]** Staff can capture a customer's inquiry under an active
warranty category, correct its text and archive it for history. Permissions
are `warranty.read` and `warranty.manage`. The open policy decisions govern
entitlements, actual claims and their outcomes.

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
  The order owns the received → in progress → completed transition. Received
  and in-progress orders can be cancelled. Completion and cancellation close
  the order, with row locking to serialize concurrent edits.
  Permissions are `repairs.read` and `repairs.manage`.
- **[Open decisions]** Pricing, approvals, formal handover, and service policy
  outside the named list remain Q7/Q8. Contact-specific fields, retention and
  customer matching policies can be refined with Q15.

## Workshop operations

These are **[Design assumptions]**. Workflows are staff-driven. A status
change in one context does not create transactions in another.

| Context | Use cases and invariants | Deferred policy |
|---|---|---|
| Maintenance | Give each equipment asset an immutable code and type. Append completed tasks of the matching type to active equipment. The entry records the submitting staff user, UTC performance time, and optional notes. Retiring the asset keeps its history. | Scheduling, mandatory intervals, outcomes and correction workflow (Q11) |
| Inventory | Register one balance per selected catalog supply or product, in one fixed unit. Append signed decimal movements with a per-item replay UUID. Lock the item row and update the balance, ledger and audit atomically. Require finite quantities and nonnegative balances. | Warehouses, unit conversion, costing and default stocking (Q13/Q14) |
| Purchasing | Record a supply request with distinct supplies, quantities and units. A request can be cancelled before ordering. Each request can generate one order for its original lines. Record the supplier, optional external reference, and ordered → received or cancelled progress. Inventory changes are separately entered. | Approvals, purchasing ownership, prices, partial receipts and automatic posting (Q9/Q10/Q14) |
| Production | Read the active product code from Catalog and apply manufacturing scope owned by Production. Start work, report cumulative completed quantity, and close as completed or cancelled. Completion requires the full planned quantity. Inventory is independent. | Routing, bills of material, make-to-stock vs order, additional families or variants (Q1–Q4) |
| Sales | Record a customer's order with distinct products and positive integer quantities. Advance from open to fulfilled or cancelled. Stock movements are entered in Inventory. | Pricing, taxes, invoicing, payments, reservations and returns (Q9/Q14) |

Each context uses separate `.read` and `.manage` permissions. No default
staff roles are seeded.

## Management reporting

**[Design assumption]** Start with status counts for repair, purchase,
production and sales orders. The reporting context combines public count
projections in one SQL statement for a consistent PostgreSQL snapshot.
`reports.read` grants access to the counts. The source permissions govern
access to underlying orders. Reporting exposes counts without contact data,
notes, or financial metrics.
