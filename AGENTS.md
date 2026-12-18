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

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.
