# V1 backend handoff

The owner approved the V1 backend milestone and frontend development on
2026-12-18. The internal staff API is ready for frontend integration.
Its base path is /api/v1. Live OpenAPI is available at /openapi.json and
interactive documentation at /docs. The [OpenAPI snapshot](openapi.v1.json)
records 136 verified operations, their request and response schemas,
permission descriptions, filters and errors.

Use the same origin for the frontend and API. For local frontend development,
proxy /api/v1 to http://127.0.0.1:8000. The backend has no CORS middleware.
Frontend work follows [the frontend roadmap](../FRONTEND_ROADMAP.md). The product is Persian-first
and RTL-first, with Vazir typography. Localize presentation while preserving
API field names, enum values, UUIDs and currency identifiers in requests.

Sign in with POST /auth/login using username and password. Its response
contains access_token, token_type, expires_at and user. Send the opaque
token in Authorization as Bearer followed by the token. GET /auth/me returns
the current profile, roles and effective permissions. POST /auth/logout
revokes the current session and returns an empty 204. There is no refresh
endpoint. Expiry, deactivation and password changes can invalidate sessions.
All paths in this guide are relative to /api/v1 unless stated otherwise.

When user.must_change_password is true, use POST /auth/change-password with
current_password and new_password. Success returns an empty 204 and the
changing session stays usable. Profile and logout operations remain
available during this restriction. Permission-protected routes return 403
until the password is changed.

Use effective permissions from /auth/me to control available actions.
Reload them after administration changes and handle server-side denials.
Grants apply workshop-wide. Department and team membership describe the
organisation. Editable templates and custom roles can change at runtime.
Superusers hold every code. An administrator with roles.manage or
users.assign_roles can delegate only grants they hold and must satisfy
the rules for managing stronger accounts.

| Context and paths | Read grant | Write grants |
|---|---|---|
| /users | users.read | users.manage, users.assign_roles for role assignment |
| /roles and /permissions | roles.read | roles.manage |
| /departments and /teams | org.read | org.manage |
| /audit-events | audit.read | Administrative retention CLI |
| /catalog/* | catalog.read | catalog.manage |
| /customers | customers.read | customers.manage |
| /repair-orders | repairs.read | repairs.manage |
| /equipment and maintenance history/schedules | maintenance.read | maintenance.manage |
| /inventory/items and movements | inventory.read | inventory.manage |
| /purchase-requests and /purchase-orders | purchasing.read | purchasing.manage |
| /production-orders | production.read | production.manage |
| /sales-orders | sales.read | sales.manage |
| /warranty-inquiries, /warranty-claims, /warranty-coverages | warranty.read | warranty.manage for intake, warranty.review for decisions, warranty.configure for coverage |
| /finance/records, payments and conversion | finance.read | finance.manage |
| /reports/workload | reports.read | Read operation |

OpenAPI documents precise permission and administration rules per operation.
Default manager roles cover workshop operations. Account administration,
role administration and audit access need separate assignment. Seed reruns
preserve existing roles and assign no users.

Lists with a Page response take limit from 1 to 200, default 50, and offset
starting at zero. Responses contain items, total, limit and offset. total
counts matching rows before pagination. Filters and ordering are documented
per endpoint. User, role, organisation and catalog lists have array contracts.
Catalog trees are flat depth-first arrays with parent_id links.

Requests reject unknown fields. PATCH changes supplied fields. Null clears
only fields that permit it. UUIDs are strings and timestamps are timezone-aware
UTC instants. Present local dates to staff while sending timezone-aware
values. Preserve historical references when catalog records become inactive.

Financial and stock quantities use exact decimal strings. Preserve them in
form state and use decimal arithmetic. Financial records support four
fractional places, and inventory/purchasing quantities support three.
The conversion operation may return five fractional places when dividing
the smallest supported rial amount by ten. Currency identifiers are IRR,
IRT and USD. IRT is the local API identifier for Iranian toman.
GET /finance/records/conversion takes amount, source_currency and
target_currency and applies 1 IRT = 10 IRR explicitly. USD supports identity
conversion. A payment must match its record currency. Keep any derived
client totals separate for each currency.

| Workflow | Supported behavior |
|---|---|
| Repairs | received → diagnosed → approved → in_progress → quality_control → ready_for_handover → handed_over. Quality control can return to in_progress. Diagnosis and rework require transition_note. Open work can be cancelled. Historical completed orders stay terminal. GET /repair-orders/{order_id}/history returns attributed stages. |
| Purchasing | A request contains supplies or parts/accessories. Each line identifies exactly one supply_id or product_id. Cancel an unissued request or POST its /order to create one order. Orders move from ordered to received or cancelled. |
| Production | planned → in_progress → completed, with cancellation where permitted. Report cumulative completed_quantity. It cannot decrease or exceed quantity. Completion requires the full quantity. |
| Sales | open → fulfilled or cancelled. Customer and product references remain historical. |
| Inventory | Register a central-warehouse item for one catalog reference with a fixed unit. POST signed movements with reason and request_id. Balances cannot become negative. |
| Maintenance | Configure one schedule per equipment/task with interval_days and next_due_at. POST completed maintenance on active equipment. The due queue is /equipment/maintenance-due. Older service entries preserve the latest schedule progress. |
| Warranty | Create explicit coverage and ordered UTC validity dates using warranty.configure. Terms are immutable. Archive superseded terms and create replacements. Claims may link matching active coverage. Claims move submitted → in_review → approved or rejected. A decision needs decision_reason. Staff assess entitlement manually. |
| Finance | Create a draft invoice with customer and lines, or an income/expense record with amount. Edit drafts, open for payment, or void when net paid is zero. Partial payments cannot exceed balance. Corrections append one full payment reversal with a reason. |

Purchasing receipt, production completion, sales fulfillment, repair progress
and claim outcomes retain their own transactions. Staff post inventory and
finance entries explicitly. Present each as a distinct action with its own
permission and result. The API has no automatic cross-context posting.

Inventory movements and financial payments/reversals take a caller-generated
request_id UUID. Keep the same ID and body when retrying the same operation
after an uncertain response. A changed operation requires a new ID.
Other mutations have no general idempotency guarantee. Fetch current state
before retrying an ambiguous create or transition. Successful responses
follow commit. An audit or commit failure rolls back the business mutation.

| Status | Response and handling |
|---|---|
| 401 | String detail and Bearer challenge. Missing, invalid, expired or revoked session, or generic rejected login. Clear invalid session state and use sign-in. |
| 403 | String detail. Missing grant, required password change, or administration escalation restriction. Refresh /auth/me and show the applicable action. |
| 404 | String detail. The selected resource is unavailable. Refresh the list or selection. |
| 409 | String detail. Duplicate, invalid transition, closed record, concurrent conflict, insufficient stock/balance, or reused request ID with changed data. Fetch current state and preserve the user's input. |
| 422 | detail is a string for domain validation or an array of request validation issues. Issues include loc, msg and type. Map request locations to fields and retain a form-level domain message. |
| 429 | Nginx login limit returns a string detail and request ID. Offer a later retry. |
| 500 / 503 | Readiness 503 returns a string detail. Unexpected 500 may have a plain-text body. Show a recoverable error and request ID without raw internals. |

Every application response includes X-Request-ID. Capture it for support.
Handle empty 204 responses without parsing JSON. Escape business text when
rendering. Keep tokens and credentials out of logs, URLs and telemetry.
Token persistence is a frontend design decision for owner review.

The [backend design](BACKEND_DESIGN.md) records context boundaries and defaults.
The [roadmap](../BACKEND_ROADMAP.md) records development evidence and production
gates. Deployment credentials, TLS certificates, live backup activation,
staff assignments, audit retention and recovery targets belong to release
acceptance. Tax rules, statutory invoice numbering and additional routing
require separate business requirements.

Development verification on 2026-12-18 passed 465 PostgreSQL 17.12 tests,
migration CLI and schema drift checks, and release/HTTPS rehearsals against
the real API. The OpenAPI snapshot SHA-256 is
57afe547383406039662d673e471367bf8bfcd89cc7bf2af188e570d486f32ce.

## V1.1 additive contract

The owner feedback extends `/api/v1` with **165 operations and 38 grants** in
the regenerated snapshot. Existing V1 operations and authoritative ledger/stock
semantics remain supported. New surfaces:

| Paths | Access and behavior |
|---|---|
| `/users/directory` | Authenticated staff after password change; names and activity only, including inactive historical staff |
| `/permissions` | Adds Persian module/title/description metadata; codes are unchanged |
| `/inventory/items/{item_id}` PATCH | inventory.manage; deactivate only at zero balance, retain ledger/replays |
| `/warranty-claims/{claim_id}/archive` | warranty.review; archive final decisions or restore visibility |
| `/tasks`, task detail and `/notes` | tasks.read/manage; creator/assignee scope, append-only notes, terminal archive |
| `/tasks/oversight` | tasks.oversee; all-staff manager queue, assignee/status filters |
| Repair/production detail `/assignees`, `/worklog` | Owning read/manage grants; assignments, notes, material and labor; parent lifecycle locks |
| Repair/production detail `/costs` | workshop.costs_read/manage; exact internal currency costs, independent of customer charges |
| `/production-orders/{order_id}/history` | production.read; attributed progress since V1.1 |
| `/invoice-templates` and detail | documents.read/manage; reusable layouts, immutable versions, archive |
| Finance record `/presentation` GET/PUT | finance.read/manage; invoice layout only, expected revision, no financial writes |

Task assignment to others requires tasks.manage plus tasks.oversee. Task detail
reads additionally require tasks.read. Task links require read access to the
linked context when creating/changing the link. Existing role grants remain
owner-managed. See [V1.1 workflows](V1_1_WORKFLOWS.md) for technical defaults and
removal behavior. Presentation custom text and user-entered Persian content are
preserved verbatim with respect to the copy convention.
