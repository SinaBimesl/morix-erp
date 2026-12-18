"""Project policy, content freshness, and offline entry point for pinned Graphify."""

import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "graphify-out"
STATE = OUT / "morix-state.json"
VERSION = "0.9.131"
POLICY = [
    ".graphifyignore",
    ".gitignore",
    "tools/graphify/pyproject.toml",
    "tools/graphify/uv.lock",
    "tools/graphify/project.py",
    "tools/graphify/run",
    "tools/graphify/rg.conf",
    ".codex/skills/graphify/SKILL.md",
]
AUTHORITIES = ["docs/openapi.v1.json", "frontend/src/api/contract.json"]
RETRIEVAL = {
    "def",
    "callers",
    "callees",
    "chain",
    "importers",
    "tests",
    "outline",
    "query",
    "path",
    "explain",
    "section",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def corpus():
    from graphify.detect import detect

    detected = detect(ROOT, follow_symlinks=False, gitignore=True)
    paths = {Path(p) for files in detected["files"].values() for p in files}
    paths.update(Path(p) for p in detected.get("resolution_inputs", []))
    # A symlink inside an allowed directory must not introduce private material.
    for path in paths:
        relative = path.relative_to(ROOT)
        if any(
            (ROOT / Path(*relative.parts[:i])).is_symlink()
            for i in range(1, len(relative.parts) + 1)
        ):
            raise SystemExit(f"Symlink in corpus; exclude it before indexing: {relative}")
    return detected, {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def inputs():
    return {p: sha(ROOT / p) for p in POLICY + AUTHORITIES}


def graph_summary(files):
    graph = json.loads((OUT / "graph.json").read_text())
    if (
        graph.get("graph", {}).get("graphify_version") != VERSION
        or graph.get("graph", {}).get("schema_version") != 1
    ):
        raise SystemExit("Graph version differs from the project pin; rebuild required.")
    sources = {n.get("source_file") for n in graph["nodes"] if n.get("source_file")}
    unexpected = sources - files.keys()
    if unexpected:
        raise SystemExit(f"Out-of-corpus graph sources: {sorted(unexpected)[:10]}")
    return {
        "nodes": len(graph["nodes"]),
        "edges": len(graph.get("links", graph.get("edges", []))),
        "represented_sources": len(sources),
    }


def main():
    os.chdir(ROOT)
    # Relative output plus cwd=ROOT keeps upstream source reads portable.
    os.environ["GRAPHIFY_OUT"] = "graphify-out"
    # Upstream callers invokes rg independently of detect(); apply the same scope.
    os.environ["RIPGREP_CONFIG_PATH"] = str(ROOT / "tools/graphify/rg.conf")
    if importlib.metadata.version("graphifyy") != VERSION:
        raise SystemExit("Graphify version mismatch; run setup with the project lockfile.")
    args = sys.argv[1:]
    command = args[0] if args else "status"
    if command in RETRIEVAL:
        if command == "query" and "--budget" not in args:
            args += ["--budget", "1500"]
        result = subprocess.run(
            [sys.executable, "-m", "graphify", *args],
            text=True,
            capture_output=True,
            check=False,
        )
        output = result.stdout.encode("utf-8")
        lines = output[:16000].decode("utf-8", errors="ignore").splitlines()
        print("\n".join(lines[:120]))
        if len(output) > 16000 or len(lines) > 120:
            print("[Project output cap reached; narrow the symbol/path/query. Results incomplete.]")
        if result.stderr:
            print(result.stderr[:2000], file=sys.stderr)
        raise SystemExit(result.returncode)
    if command not in {"status", "refresh", "rebuild", "inventory"} or len(args) > 1:
        raise SystemExit("Use setup, status, inventory, refresh, rebuild or a retrieval command.")
    detected, files = corpus()
    current_inputs = inputs()
    if command == "inventory":
        print(
            json.dumps(
                {
                    "counts": {k: len(v) for k, v in detected["files"].items()},
                    "files": sorted(files),
                    "skipped_sensitive_count": len(detected["skipped_sensitive"]),
                },
                indent=2,
            )
        )
        return
    try:
        previous = json.loads(STATE.read_text())
    except (OSError, ValueError):
        previous = {}
    old_files = previous.get("files", {})
    changed = sorted(p for p, digest in files.items() if old_files.get(p) != digest)
    removed = sorted(old_files.keys() - files.keys())
    input_changes = sorted(
        p for p, digest in current_inputs.items() if previous.get("inputs", {}).get(p) != digest
    )
    graph_path = OUT / "graph.json"
    manifest_path = OUT / "manifest.json"
    output_changed = (
        not graph_path.exists()
        or previous.get("graph_sha256") != sha(graph_path)
        or not manifest_path.exists()
        or previous.get("manifest_sha256") != sha(manifest_path)
    )
    needs_rebuild = not previous or any(p in POLICY for p in input_changes) or output_changed
    stale = bool(changed or removed or input_changes or output_changed)
    summary = {
        "fresh": not stale,
        "version": VERSION,
        "files": len(files),
        "changed": changed,
        "removed": removed,
        "input_changes": input_changes,
        "rebuild_required": needs_rebuild,
    }
    if command == "status":
        print(json.dumps(summary, indent=2))
        if not stale:
            print(json.dumps(graph_summary(files)))
        raise SystemExit(1 if stale else 0)
    if command == "refresh" and needs_rebuild:
        raise SystemExit("Baseline, policy or graph changed; inspect status and run rebuild.")
    if command == "refresh" and not stale:
        print("Fresh: no extraction or graph writes needed.")
        return
    OUT.mkdir(exist_ok=True)
    # Keep Markdown structure in the local AST update path; no semantic/API backend.
    (OUT / ".graphify_build.json").write_text(
        json.dumps({"gitignore": True, "code_only": False, "excludes": []}) + "\n"
    )
    if command == "refresh" and changed:
        # Upstream has mtime fast paths; our SHA check also detects preserved-mtime
        # rewrites. Remove only changed rows to force their incremental extraction.
        manifest = json.loads(manifest_path.read_text())
        for path in changed:
            manifest.pop(path, None)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    build_args = [sys.executable, "-m", "graphify", "update", "."]
    if command == "rebuild":
        build_args.append("--force")
    subprocess.run(build_args, check=True)
    # Keep the scan-root marker portable across clones; the wrapper always uses ROOT.
    (OUT / ".graphify_root").write_text(".\n")
    report_path = OUT / "GRAPH_REPORT.md"
    report = report_path.read_text()
    note = (
        "> Project freshness: run `bash tools/graphify/run status`; commit equality alone "
        "does not establish freshness. Source, OpenAPI and approved docs are authoritative.\n\n"
    )
    if not report.startswith(note):
        report_path.write_text(note + report)
    stats = graph_summary(files)
    # Never certify a build if a source changed during extraction.
    _, after_files = corpus()
    if after_files != files or inputs() != current_inputs:
        raise SystemExit("Inputs changed during extraction; refresh again before using graph.")
    STATE.write_text(
        json.dumps(
            {
                "version": VERSION,
                "built_at": datetime.now(UTC).isoformat(),
                "files": files,
                "inputs": current_inputs,
                "graph_sha256": sha(graph_path),
                "manifest_sha256": sha(manifest_path),
                "summary": stats,
            },
            indent=2,
        )
        + "\n"
    )
    print(json.dumps({"fresh": True, **stats}))


if __name__ == "__main__":
    main()
