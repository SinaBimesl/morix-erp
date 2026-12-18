---
name: graphify
description: "Navigate MorixERP backend/frontend using its local persistent Graphify index: symbols, dependencies, callers, tests and scoped architecture questions, or explicit Graphify invocation."
---

# MorixERP Graphify

Project adaptation pinned to Graphify **0.9.131** (distribution `graphifyy`).
Read `docs/GRAPHIFY.md` for setup, provenance, maintenance and evidence.
The retained upstream references are background only: this project policy
supersedes their installation, cloud, semantic extraction and delegation flows.
Never install/upgrade globally, spawn agents, call an LLM/backend, upload code,
connect to a database or install hooks as part of this skill.

From the repository root:

1. `bash tools/graphify/run status` checks content hashes, pin, scope and output.
   If stale, inspect changed paths; `refresh` updates affected sections.
   A missing/corrupt baseline or changed exclusions/pin requires `rebuild`.
   Setup: `bash tools/graphify/run setup` uses the project lockfile.
2. For precise questions use `bash tools/graphify/run def NAME`, `outline FILE`,
   `callers NAME`, `callees NAME`, `importers FILE`, `tests NAME` or `chain A B`.
   Disambiguate with the path-qualified identifier returned by the command.
3. For cross-file questions use
   `bash tools/graphify/run query "focused question" --depth 1 --budget 1500`.
   `path A B`, `explain NAME` and `section "path::heading"` provide scoped views.
   Narrow truncated results before increasing budget; never imply completeness.
4. Read the indicated source ranges and relevant authoritative contract/docs.
   Verify findings before edits or claims. Missing/dynamic edges and inferred
   relationships need source verification. Source, OpenAPI, approved docs and
   actual test results outrank this derived index. An rg cross-check does not
   replace reading the relevant source.
5. Refresh after structural, import, route, model, migration, test or document
   edits and at task completion; recheck status. Normal refresh uses the content
   manifest and import-partner reconciliation. Full rebuilds require an unknown
   baseline, changed policy/pin/schema, or verified inconsistency.

Never load graph.json, the entire report/repository or all wiki articles into
context. Local validation/fallback scripts may read JSON, but must emit only
bounded task-relevant nodes, edges and locations. If tooling is missing, stale,
broken or incomplete, state the reason and fall back to targeted rg and small
source ranges. Continue useful work; never invent an edge or business rule.

All scans honor `.graphifyignore`. Code and Markdown structure use local
extraction: zero LLM extraction tokens/API cost. No semantic document indexing
is claimed. Secrets, customer data, backups, dependencies, caches, artifacts,
fonts and logos stay excluded; customer module source and synthetic tests stay
in scope. Follow the repository-root AGENTS.md policy.
