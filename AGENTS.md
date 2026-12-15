# MorixERP — Agent Instructions

## Start here
- Inspect `git status --short`, recent commits, and any existing local changes. Preserve them.
- Read `CLAUDE.md`, `BACKEND_ROADMAP.md`, and the relevant files in `docs/` before planning. Check actual paths and code; historical reports are not proof of current state.
- Reconcile the roadmap with the implementation and verified test results. Resume the next unblocked task; do not restart completed work.
- These instructions supersede conflicting legacy agent instructions. Report substantive conflicts rather than silently resolving business requirements.

## Product scope
MorixERP is an internal workshop ERP for managers, technicians, accounting and sales staff. Customers do not log in; internal customer records are permitted. No frontend until backend completion and owner approval.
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
Report completed tasks, next task, blockers, actual test/migration results, changed files, and a suggested Git commit message. Keep reports concise. Backend completion requires real PostgreSQL integration, migration verification, security and deployment review; frontend remains out of scope until owner approval.

## ui

Prioritize usability, operational efficiency, accessibility, and workflow clarity over decorative visual design.

Use UI UX Pro Max as the primary UX/UI design skill.

Morix ERP is a Persian-first, RTL-first enterprise application using the Vazir font.

Design every interface around real business workflows. Minimize unnecessary clicks, cognitive load, repetitive data entry, navigation complexity, and user errors.

Prioritize task completion speed, information clarity, keyboard accessibility, contextual actions, and consistency across all modules.

Never sacrifice usability for visual aesthetics.

Validate UX decisions against actual business requirements and backend capabilities before implementation.
