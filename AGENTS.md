# MorixERP — Agent Instructions

## Start here
- Inspect `git status --short`, recent commits, and any existing local changes. Preserve them.
- Read `CLAUDE.md`, `BACKEND_ROADMAP.md`, and the relevant files in `docs/` before planning. Check actual paths and code; historical reports are not proof of current state.
- Reconcile the roadmap with the implementation and verified test results. Resume the next unblocked task; do not restart completed work.
- These instructions supersede conflicting legacy agent instructions. Report substantive conflicts rather than silently resolving business requirements.

## Product scope
MorixERP is an internal workshop ERP for managers, technicians, accounting and sales staff. Customers do not log in; internal customer records are permitted. The owner approved the V1 backend development milestone and authorized frontend development. Production release gates remain in BACKEND_ROADMAP.md.
- Manufactured instruments: electric and bass guitars, not classical or acoustic guitars. Amplifiers (including RG10) and guitar preamps are also manufactured.
- Guitar parts and accessories form one category and can be manufactured or purchased. See the owner-confirmed V1 scope in `docs/BUSINESS_REQUIREMENTS.md`.
- Repair scope is distinct from production. Do not infer warranty terms, pricing, roles or other unresolved business policies.
- Use `morix-erp.pdf` as the business source, not the superseded PDF. Keep PDF facts, owner confirmations, interpretations and assumptions distinct.

## Architecture
- DDD and modular monolith; explicit bounded contexts, domain invariants and application use cases. Use aggregates, value objects and domain services where justified; avoid ceremonial abstractions.
- Preserve the approved Python 3.13, FastAPI, synchronous SQLAlchemy 2.x, PostgreSQL 17, Alembic, uv and Docker Compose stack unless the owner approves changes.
- Keep module internals private; communicate through explicit interfaces. Avoid cross-module writes and dependency cycles. Document significant boundary decisions.
- PostgreSQL is mandatory for development and database-backed tests. No SQLite fallback. Pure unit tests may run without a database.
- Every schema change requires an Alembic migration. Verify upgrades from the previous revision and from an empty database, and downgrades where safely reversible. Never alter already-applied migrations casually. Use isolated disposable databases for destructive tests; never use production data.
- Preserve function-scoped `SessionDep` transaction semantics: commit before successful response, rollback on failure; no manual commits in route handlers. Keep UTC timestamps, authorization, validation and audit logging consistent.

## Task execution
- Maintain `BACKEND_ROADMAP.md` as the task checklist with dependencies, acceptance criteria, evidence and blockers.
- Work in dependency order, one coherent task at a time. Continue with unblocked tasks; ask only for material business decisions that cannot safely be inferred.
- Use engineering judgment for reversible technical details; document significant assumptions separately from confirmed facts.
- Do not rewrite working modules merely to match a folder pattern. Schedule justified refactoring with regression coverage.
- Run relevant PostgreSQL tests, Ruff lint and format checks, and migration checks. Use repository-documented commands after verifying them. Run the full suite at integration milestones.
- Mark a task complete only when acceptance criteria are verified. If PostgreSQL or Docker is unavailable, report the exact blocker; never substitute SQLite or claim unrun checks passed.
- Keep README unchanged unless an existing documented command or workflow becomes incorrect.
- Never commit, stage unrelated changes, reset, clean, amend, rebase or rewrite history without explicit authorization. Protect secrets and existing user changes.

## Session report
Report completed tasks, next task, blockers, actual test/migration results, changed files, and a suggested Git commit message. Keep reports concise. Backend completion requires real PostgreSQL integration, migration verification, security and deployment review; frontend work follows the owner-approved scope and FRONTEND_ROADMAP.md.

## ui

Prioritize usability, operational efficiency, accessibility, and workflow clarity over decorative visual design.

Use UI UX Pro Max as the primary UX/UI design skill.

Morix ERP is a Persian-first, RTL-first enterprise application using the Vazir font.

Design every interface around real business workflows. Minimize unnecessary clicks, cognitive load, repetitive data entry, navigation complexity, and user errors.

Prioritize task completion speed, information clarity, keyboard accessibility, contextual actions, and consistency across all modules.

Never sacrifice usability for visual aesthetics.

Validate UX decisions against actual business requirements and backend capabilities before implementation.

## Frontend

- The owner-approved frontend stack is React, TypeScript, Vite, Tailwind CSS,
  shadcn/ui with Radix UI, TanStack Query/Router/Table, React Hook Form, Zod,
  an OpenAPI-generated typed client, Vitest and Playwright.
- Follow FRONTEND_ROADMAP.md and docs/FRONTEND_HANDOFF.md. Validate against
  docs/openapi.v1.json and the running API. Preserve backend behavior and gates.
- Apply the local ui-ux-pro-max skill for design and usability decisions.
  The interface is Persian-first and fully RTL. Prefer local Vazirmatn when
  supplied, with the supplied Vazir family as the current fallback.
- Locate and inspect owner assets before using them. Treat fonts/ and logo/
  as read-only. The owner manages their ignore rules. Do not edit, remove,
  replace, stage or modify the assets or their .gitignore entries.
- Check external asset availability during development and build. Deployment
  must explicitly provision ignored assets. Emit copies only into build output.
- Use effective API permissions for navigation and actions, preserve exact
  decimal strings/currencies and UTC instants, and localize presentation only.
- Exercise real PostgreSQL-backed API workflows. Mock data cannot establish
  integration completion. Keep roadmap evidence, assumptions and blockers current.
- Use semantic controls, visible keyboard focus, accessible names, form errors,
  responsive layouts and reduced-motion behavior. Handle loading, empty, denied,
  stale-session, validation, conflict and server-error states.

## graphify

Use the project-scoped `.codex/skills/graphify/SKILL.md` for `$graphify` or
`/graphify` and codebase navigation. Setup and maintenance:
[docs/GRAPHIFY.md](docs/GRAPHIFY.md). Run commands from the repository root.

- Before the first code search/read, run `bash tools/graphify/run status`.
  Query the existing graph first when fresh. If stale, inspect the changed
  paths and run `bash tools/graphify/run refresh`; use `rebuild` only for an
  unknown/corrupt baseline, pin/schema/exclusion changes or failed reconciliation.
- Retrieve only the current task's symbols, owning module, immediate callers,
  interfaces and tests. Use `bash tools/graphify/run def NAME`, `outline FILE`,
  `callers NAME`, `callees NAME`, `importers FILE`, `tests NAME` or `chain A B`.
  For broader work use `query "focused question" --depth 1 --budget 1500`,
  `path A B`, `explain NAME` or `section "path::heading"`. Narrow ambiguous
  names by path. Expand a query only when its output justifies the extra scope.
- Never load the whole graph, repository, report or all wiki articles as context.
  A wiki index, if present and fresh, is only a navigation aid. A script may
  load graph JSON locally for validation or a bounded fallback traversal;
  print only matching nodes/edges and their source locations.
- Verify graph findings against the current source ranges before edits or
  factual claims. The graph is a derived index: source code, OpenAPI and
  approved documentation remain authoritative. Missing edges do not prove
  absence; TypeScript/dynamic calls, permissions and runtime behavior need
  direct inspection and appropriate tests. An rg cross-check does not replace
  reading the relevant source. Never infer business rules from graph edges.
- Refresh after structural, import, route, model, migration, test or document
  changes and at task completion. Updates derive affected files from the
  manifest, including deletions and import partners; resolution changes may
  legitimately require a wider upstream rebuild. Recheck status afterward.
- Honor `.graphifyignore` on every scan/update. Keep secrets, live customer
  data, backups, dependencies, caches, artifacts, fonts and logos excluded.
  Customer domain source and synthetic tests are allowed. Review newly added
  roots/data before expanding scope. Never enable cloud, LLM extraction,
  live-database scanning, auto-install/upgrade or hooks for this integration.
- If Graphify is missing, broken, stale or incomplete and cannot be refreshed,
  report the reason and use task-scoped `rg` plus small source ranges. Do not
  treat a failed or empty query as evidence that functionality does not exist.
  Do not block unrelated work on graph tooling. If delegation is explicitly
  authorized, include this policy in every code-exploration agent prompt.
- Graph outputs may be dirty after refresh; do not skip freshness checks for
  that reason. Graph JSON is rewritten whole. Keep generated caches local;
  tracked historical cache files remain tracked until explicitly removed.
