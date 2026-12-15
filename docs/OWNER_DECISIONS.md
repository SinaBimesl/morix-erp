# Owner decisions for backend rollout

The recommended defaults below are proposals for owner approval. The source
questions and confirmed scope remain in [Business requirements](BUSINESS_REQUIREMENTS.md#6-open-questions).
The [backend design](BACKEND_DESIGN.md) records the assumptions already used
by the implementation.

## 1. Before production access

- [ ] **Staff roles and record visibility (Q17, P4.2/P4.3).** Confirm who can
  read or change customer/contact data, audit events, stock, and each order
  type. Confirm which records staff may see across departments and whether
  approvals must be separate from data entry. **Recommended default:** start
  with a small internal pilot using manually assigned grants. Give technicians
  repair or maintenance grants by assignment, sales staff customer and sales
  grants, and reporting users aggregate access. Grant audit access separately
  and reserve superuser access for emergency administration. Keep pilot access
  limited to staff approved to see the full scope of their grants until
  department visibility rules are confirmed.
- [ ] **Deployment and support (P1.7/P6.5/P6.6).** Identify the release host,
  registry access or approved image cache, TLS termination, trusted proxies,
  and support owner. Confirm the networks that may access the app. **Recommended
  default:** keep the backend loopback-bound behind one TLS-terminating edge
  reachable only by staff. Verify trusted hops and shared-IP login limits on
  that host, then complete Compose rehearsal and image scans before sign-off.
- [ ] **Recovery and retention (Q15/Q18, P5.3–P5.5).** Approve who can restore
  data, the acceptable data-loss window and recovery time, and the retention
  and deletion rules for backups, audits and customer contacts. **Recommended
  default:** take nightly encrypted backups off the database host with a
  scheduled restore rehearsal. Leave automated audit pruning disabled until
  the owner approves a retention period. Capture only the display name and the
  optional contact details needed for workshop follow-up during the pilot.

## 2. Before warranty and finance go live

- [ ] **Warranty eligibility and claims (Q6/Q16, P3.7).** Confirm which sold
  products, manufactured products, or repair work qualify, the start event
  and duration, the evidence required, claim authority, and category mapping.
  **Recommended default:** keep inquiry intake and independent warranty
  category names. Leave entitlement and claim decisions to authorized staff
  until the owner approves a versioned policy.
- [ ] **Financial policy and system of record (Q7/Q9/Q14, P3.8/P3.9).**
  Confirm currency, tax, invoice and credit rules, payment ownership, repair
  quote and pricing rules, and the accounting system and integration boundary.
  **Recommended default:** keep financial records in the owner's chosen
  accounting system and use MorixERP for operational progress. Introduce
  financial fields or synchronization after the owner confirms the source of
  truth and reconciliation process.

## 3. Before expanding operational workflows

- [ ] **Production scope and routing (Q1–Q4/Q9, P3.6).** Confirm
  parts/accessories manufacturing, additional amplifier or preamp variants,
  Carpentry/CNC/Paint handoffs and their order, and whether work is made to
  order or to stock. **Recommended default:** keep current manufacturing
  families and staff-recorded quantity progress. Add classifications and
  routing when staff verify the corresponding workflow.
- [ ] **Repair services and handover (Q7/Q8, P3.2).** Confirm diagnosis and
  approval steps, handover evidence, and which services apply to amplifiers and
  effects units. **Recommended default:** keep intake and progress tracking and
  assign only applicable catalog services. Add service and approval rules when
  confirmed.
- [ ] **Purchasing, stock and fulfillment (Q9/Q10/Q13, P3.4/P3.5/P3.8).**
  Confirm who requests and approves purchases, which items and locations are
  tracked, standard units, partial receipts and returns, and who posts stock
  for workshop and customer orders. **Recommended default:** keep manual
  request conversion, a single stock balance per registered item, fixed units,
  and explicit stock movements. Agree on a correction workflow before enabling
  automatic posting.
- [ ] **Maintenance practice (Q11, P3.3).** Confirm required intervals,
  expected outcomes, and the authority to correct history. **Recommended
  default:** continue staff-entered records of completed tasks and add
  scheduling after the workshop approves intervals by equipment type.
- [ ] **Channel terminology and management reporting (Q9/Q12, P2.7/P3.10).**
  Confirm which parties the third-party channel represents, who needs
  summaries, and which operational targets need tracking. **Recommended
  default:** retain the generic contact-channel label and separately
  permissioned aggregate workload counts. Add channel details and KPI
  definitions when their owners confirm them.
