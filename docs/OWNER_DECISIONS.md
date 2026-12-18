# Owner decisions for backend rollout

The owner approved V1 scope on 2026-12-15. It covers lightweight finance,
manual warranty decisions, editable default and custom roles, workshop-wide
permission visibility, internal and external parts sourcing, one warehouse,
the complete repair workflow, and periodic maintenance and service history.
The scope and source questions are recorded in [Business requirements](BUSINESS_REQUIREMENTS.md#v1-owner-decisions-2026-12-15).
Engineering defaults for those decisions are recorded in the
[backend design](BACKEND_DESIGN.md).

C16–C20 additionally confirm currencies and rial/toman conversion, manually
configured warranty terms, delegation without escalation, daily encrypted
off-host backups with 30-day retention, and Ubuntu/Compose/Nginx/TLS deployment.
These choices are complete at design and implementation level.

## 1. Decisions for production use

| Priority | Decision | Recommended default and rationale | Alternatives and implementation impact |
|---|---|---|---|
| P0 | Name account, access, and operational owners (Q17). Approve actual grants and who may record repair approval, decide claims, post stock, and handle finance. | Assign reviewed templates to named staff during an internal pilot. Keep audit access separate. This starts with explicit grants and a traceable assignment. | Use narrower custom roles. If distinct repair approval or finance posting duties are required, add an operation-level grant and migration or assignment plan. A grant applies workshop-wide. |
| P0 | Set audit and customer-data retention, restore authority, and recovery targets (Q15/Q18). | Leave scheduled audit pruning disabled, minimize new contact data and use the approved daily encrypted off-host backup job with 30-day retention. Approve restore authority and recovery targets. | More frequent backups or point-in-time recovery require storage, operations and restore testing. Contact deletion or anonymization requires decisions about record retention and a dedicated workflow. |
| P1 | Assign reviewers and configure workshop warranty terms (Q6/Q16). | Have authorized staff enter the actual item coverage and validity dates, then review claims manually and record reasons. Keep warranty taxonomy independent. | A versioned entitlement policy, automatic checks, production category mapping or dual approval requires approved terms, extra data and workflow tests. The manual claim API is ready for staff-controlled decisions. |
| P1 | Confirm tax and statutory invoicing rules, exports, and financial responsibilities (Q7/Q9/Q14). | Use native records with explicit IRR, IRT or USD. Apply only the approved explicit rial/toman conversion. Have Accounting review how to reconcile those records before operational use. | Statutory invoice numbering, tax calculation, payment provider integration or accounting exports require separate requirements and reconciliation evidence. Workshop pricing, repair quotes and tax rules need owner input. |

## 2. Decisions for workflow expansion

| Decision | Recommended default and rationale | Alternatives and implementation impact |
|---|---|---|
| Production routing and variants (Q2–Q4/Q9) | Use approved families and parts taxonomy with staff-entered progress while the workshop observes actual handoffs. | Routing, bills of material and make-to-order or make-to-stock rules need approved process, consumption and planning models. |
| Repair evidence and service catalog (Q7/Q8) | Use stage history with diagnosis and rework notes and assign catalog services that apply. | Quote approvals, signatures, equipment-specific checklists and additional services need confirmed fields and permissions. |
| Purchasing, stock, and fulfillment (Q9/Q10/Q13) | Use explicit stock entries and fixed units, with purchasing and fulfillment staff recording progress in their own context. | Partial receipts, reservations, returns, unit conversion or cross-context automatic stock posting require additional workflows and reconciliation. |
| Maintenance practice (Q11) | Let the workshop configure each task's interval and first due date. This avoids assigning a uniform frequency to dissimilar equipment. | Equipment-type defaults, notifications, approved outcomes and history correction need owner-defined rules and additional use cases. |
| Channel terminology and reporting (Q9/Q12) | Keep the generic channel and permissioned workload counts while terminology and targets are clarified. | Specific third-party relationships, financial KPIs and distribution need source definitions and access rules. |

## 3. Deployment and sign-off gates

- [ ] Name the Ubuntu release host, support owner and access network. Provision
  the registry or image source, Nginx TLS certificates, trusted proxies, and
  expected shared-IP login behavior. Default topology is a loopback-bound
  backend behind a staff-only TLS edge.
- [ ] Rehearse on the intended release host with approved images, secrets,
  access controls and off-host backup storage. Confirm health, backup and
  restore, migration, edge behavior and current image findings. The
  [roadmap](../BACKEND_ROADMAP.md) records local evidence and technical blockers.
- [ ] Provision the restricted database login for the API, separate from the
  migration credentials, and approve treatment of residual upstream image
  findings. The [security review](SECURITY_REVIEW.md#v1-image-and-lock-audit-2026-12-15)
  records package findings, including the unresolved PostgreSQL libxml2 match.
- [ ] Review the V1 backend development milestone and authorize frontend
  implementation against the [handoff](FRONTEND_HANDOFF.md).
- [ ] Approve production go-live after the actual-host deployment gates pass.

The executable daily job, timer, TLS configuration and deployment steps are
in [UBUNTU_DEPLOYMENT.md](UBUNTU_DEPLOYMENT.md). Actual remote storage, secrets,
staff assignments and the release domain require the host operator.
