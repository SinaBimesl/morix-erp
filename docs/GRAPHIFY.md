# Project-local codebase knowledge

Graphify is a derived navigation index for backend and frontend. Source code,
`docs/openapi.v1.json`, approved documentation and verified test results remain
authoritative. The graph cannot establish business policy or runtime correctness.

## Reviewed pin and installation

Reviewed **Graphify 0.9.131**, distribution **graphifyy**, on 2026-12-18:
[upstream release](https://github.com/Graphify-Labs/graphify/releases/tag/v0.9.131),
[versioned package configuration](https://github.com/Graphify-Labs/graphify/blob/v0.9.131/pyproject.toml),
[PyPI release metadata](https://pypi.org/pypi/graphifyy/0.9.131/json).
This retains the existing graph's producer version instead of introducing a
version/schema change. It supports Python 3.13, Python/TypeScript tree-sitter
parsers, bounded retrieval, Markdown structure, and manifest-based updates.
It is a suitable reviewed pin, not a claim that it is the latest or defect-free.

The upstream `detect.py`, `watch.py` and CLI update paths were inspected for
ignore handling, local extraction, persisted scope and changed-file/import-partner
reconciliation. The selected path is `graphify update`, which performs local
structural extraction, not `extract` with an automatic semantic/API backend.
Markdown headings/links provide navigation; no semantic document understanding
or cross-language API-call resolution is promised. No upstream cloud, MCP,
live database, LLM providers, hooks or watcher is configured.

The released wheel SHA-256 is
`98e332a6fa186c24e631c084f8d3525c87f5d429b5f6cc6ccd168a04ab8b24b0`;
sdist SHA-256 is
`2ca0812e5632870c11bc32c66f4904d5c35b29351cf39ad9d87aca2ccb886db5`.
`tools/graphify/uv.lock` pins the transitive dependency closure and published
artifact hashes. This environment is separate from application dependencies.
Upstream licensing is Apache-2.0 with MIT-licensed bundled components; the
wheel includes license/notice files. The adapted skill retains the installed
upstream references as background, subordinate to MorixERP instructions.

From the repository root, with uv and Python 3.13 available:

```sh
bash tools/graphify/run setup
bash tools/graphify/run status
# First build, missing/corrupt baseline, or deliberately changed scope/pin:
bash tools/graphify/run rebuild
```

Setup uses `uv sync --locked` and requires package download access on a cold
cache. Later commands use the installed project interpreter directly. The
pre-existing global CLI is left untouched; always use the project wrapper.
No application dependency or OpenAPI contract change is required.

## Scope and exclusions

`.graphifyignore` allows backend application/migrations/tests, frontend
source/tests/scripts and selected configs, approved Markdown documentation,
root instructions/roadmaps and Compose structure. All other root directories,
including agent libraries and tool environments, are excluded. Explicit nested
rules exclude environment files, credentials, operational customer data,
exports, uploads, database dumps, backups, logs, dependencies, caches, build/test
artifacts, fonts and logos. The owner-managed asset ignore rules are unchanged.
`customers` domain code and synthetic test fixtures are source, not live data.
Never put production records or credentials into source/test/document files.
Filename rules cannot identify secrets embedded in otherwise allowed source.

```sh
bash tools/graphify/run inventory
```

Review this path inventory before expanding scope. Scans never connect to the
API or database. The wrapper rejects symlinks in the detected corpus. Review
new document/source roots and exclude private files before refreshing. JSON
contracts are structurally indexed where supported; the canonical OpenAPI
snapshot is also hashed explicitly, even though its semantic contents are not
indexed. Unsupported files (such as the Alembic Mako template) need direct reads.

## Task-scoped retrieval and verification

Run `status` before exploration. Start with a symbol, file, module or specific
document heading, then expand only to relevant interfaces, callers and tests:

```sh
bash tools/graphify/run def get_session
bash tools/graphify/run outline frontend/src/api/client.ts
bash tools/graphify/run callers get_session
bash tools/graphify/run importers backend/app/core/db.py
bash tools/graphify/run tests get_session
bash tools/graphify/run query 'repair orders' --depth 1 --budget 1500
bash tools/graphify/run section agents_graphify
```

The wrapper supplies a 1500-token budget for queries unless explicitly supplied.
All retrieval output is additionally capped at 16,000 UTF-8 bytes / 120 lines,
with an explicit incompleteness notice. Its rg configuration applies the same
`.graphifyignore` to upstream caller cross-checks and bounds long source lines;
the unwrapped upstream CLI can otherwise search dependencies during cross-checks.
Use returned qualified identifiers when names collide. If path qualification
still reports ambiguity, use the exact node ID (for example `agents_graphify`). Truncation requires
narrowing; an empty result never proves absence. Verify returned locations and
edges in current source ranges before edits or claims. Dynamic imports, decorators,
React hooks, generated clients and indirect dispatch can leave missing or
imprecise edges. Check API/permission behavior in source and the actual contract.
Use real PostgreSQL/API tests for behavior changes; graph queries are not tests.

Do not load the whole graph, repository, report or all wiki articles into agent
context. Local scripts may read graph JSON for integrity checks or a bounded
fallback traversal, but print only matching nodes/edges and source locations.

## Freshness and maintenance

`status` hashes the detected corpus, resolution inputs, exclusion policy,
dependency pin/lock and both OpenAPI snapshots. It compares them with
`graphify-out/morix-state.json`, checks the graph digest and producer version,
checks the manifest digest/schema, and rejects graph source paths outside the detected corpus. Exit 0 means fresh;
exit 1 means stale; operational errors also return nonzero. Content hashes detect
changes even when mtimes are preserved. Freshness describes the indexed files,
not semantic completeness. A commit timestamp alone is insufficient.

```sh
bash tools/graphify/run refresh
bash tools/graphify/run status
```

Refresh after symbols/imports/routes/models/migrations/tests or document structure
change, and at task completion. Normal refresh invokes upstream incremental
`update .`: it derives affected files, handles deletion and import partners, and
reconciles the merged graph. New/deleted files are included automatically.
JS/TS resolution changes can require a full code pass upstream. Clustering,
report/HTML rendering and JSON serialization can still process the merged graph;
incremental extraction does not mean every downstream phase is incremental.

Use `rebuild` only for first setup, changed exclusions/pin/schema, missing or
corrupt graph/manifest, or verified graph inconsistency. The initial integration
requires one full rebuild because it removes unrelated agent-library sources.
Pin upgrades need a new upstream review, lockfile regeneration, corpus audit,
full rebuild and retrieval verification. Do not run automatic upgrades.

The portable graph, manifest, report, HTML and content freshness record remain
shareable working-tree artifacts. Regenerable caches and machine state are
ignored going forward. Historical cache files were already tracked; ignore
rules do not untrack them, and this task does not stage removals or rewrite
history. Graph JSON is rewritten whole, so large graph diffs are expected.
The scan-root marker and output directory are relative to the project root;
the wrapper sets the working directory explicitly for portable source lookups.

If the installation, graph or refresh fails, report the exact failure and use
task-scoped `rg` and short source reads. For an incomplete query, inspect the
known owning module/contract and retry a narrower symbol. Never trust a stale
edge or block independent engineering work on this index.

## Integration verification

Current measured results and reproducible context-size evidence are recorded
in `graphify-out/morix-verification.json`. Estimates use UTF-8 bytes divided by
four, not a model tokenizer or billing measurement. Comparisons must include
the source ranges used to verify a query. Full-corpus and full-graph baselines
are explicitly naive; they do not represent savings over an expert rg workflow.
Extraction uses zero LLM input/output tokens and zero API calls.

The restricted graph covers 229 detected files, with 2,101 nodes and 6,363
edges. Two simple backend/frontend symbol lookups, including source verification,
used approximately 192 and 82 tokens versus 768 and 593 for their full owning
files (75% and 86% less). Inspecting the entire HTTP client added 16% overhead
for the graph outline. These are retrieval microbenchmarks, excluding setup and
amortized freshness checks; they establish no universal savings claim. Do not
compare them with a whole-repository baseline without labelling that baseline
as naive. Regenerate the JSON after corpus changes rather than reusing counts.

Twenty code files yielded no symbols, including simple permission declarations;
the graph may still contain their file/import structure. Two detected but
unclassified files (`script.py.mako` and `.gitkeep`) are not indexed. A
`tests get_session` lookup returned no exercising tests, despite source-level
test coverage; use direct source inspection for such gaps. Path-qualified
Markdown headings can still be ambiguous; the exact node ID works as a fallback.

Run the disposable tooling checks and reproduce size measurements with:

```sh
tools/graphify/.venv/bin/python -m unittest discover -s tools/graphify -p 'test_*.py' -v
tools/graphify/.venv/bin/python tools/graphify/measure_context.py
```

The integration checks use only synthetic files in temporary directories. They
cover source/data exclusions in both scans and caller cross-checks, preserved-mtime
edits, rename/delete pruning, contract freshness, policy changes, graph/manifest
tampering, symlinks, and no-change refreshes. They do not connect to PostgreSQL
or establish backend/frontend behavior. Existing application and migration tests
were not rerun for this tooling-only change.
