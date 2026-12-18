"""Reproducible retrieval-size microbenchmark; no source payloads in the report."""

import json
import math
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def tokens(size):
    return math.ceil(size / 4)


def main():
    state = json.loads((ROOT / "graphify-out/morix-state.json").read_text())
    corpus_bytes = sum((ROOT / p).stat().st_size for p in state["files"])
    graph_bytes = (ROOT / "graphify-out/graph.json").stat().st_size
    tasks = [
        (
            "Locate request transaction boundary",
            ["def", "get_session"],
            "backend/app/core/db.py",
            76,
            92,
        ),
        ("Locate frontend token setter", ["def", "setToken"], "frontend/src/api/client.ts", 1, 7),
        (
            "Inspect full frontend HTTP client",
            ["outline", "frontend/src/api/client.ts"],
            "frontend/src/api/client.ts",
            1,
            64,
        ),
    ]
    rows = []
    for question, arguments, file, start, end in tasks:
        output = subprocess.run(
            ["bash", "tools/graphify/run", *arguments],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        ).stdout
        source = (ROOT / file).read_text()
        lines = source.splitlines(keepends=True)
        verified = "".join(lines[start - 1 : end])
        answer_bytes = len(output.encode()) + len(verified.encode())
        owning_bytes = len(source.encode())
        rows.append(
            {
                "task": question,
                "command": ["bash", "tools/graphify/run", *arguments],
                "verified_source": {"file": file, "start": start, "end": min(end, len(lines))},
                "retrieval_bytes": len(output.encode()),
                "verification_source_bytes": len(verified.encode()),
                "retrieval_plus_verification_tokens_estimate": tokens(answer_bytes),
                "owning_file_tokens_estimate": tokens(owning_bytes),
                "saving_vs_owning_file_percent": round(100 * (1 - answer_bytes / owning_bytes), 2),
                "saving_vs_naive_full_corpus_percent": round(
                    100 * (1 - answer_bytes / corpus_bytes), 2
                ),
            }
        )
    report = {
        "measured_at": datetime.now(UTC).isoformat(),
        "graph": state["summary"],
        "estimator": "ceil(UTF-8 bytes / 4); not a model tokenizer or billing measurement",
        "naive_baseline": {
            "corpus_files": len(state["files"]),
            "corpus_bytes": corpus_bytes,
            "corpus_tokens_estimate": tokens(corpus_bytes),
            "full_graph_tokens_estimate": tokens(graph_bytes),
        },
        "tasks": rows,
        "extraction_llm_input_tokens": 0,
        "extraction_llm_output_tokens": 0,
        "extraction_api_calls": 0,
        "limitations": [
            "Retrieval sizes include the source ranges actually inspected for verification.",
            "Whole-file inspection can cost more with graph output added.",
            "This does not measure savings over an expert rg workflow or total session usage.",
            "Five disposable integration tests cover exclusions, updates, deletion and stale state.",
            "Twenty code files produce no symbols; .mako and .gitkeep are unsupported.",
            "tests get_session returned no tests despite source-level coverage; missing edges are inconclusive.",
            "Ambiguous section names may require the exact node ID even with path qualification.",
        ],
    }
    target = ROOT / "graphify-out/morix-verification.json"
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"baseline": report["naive_baseline"], "tasks": rows}, indent=2))


if __name__ == "__main__":
    main()
