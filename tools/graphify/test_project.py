"""Disposable integration checks for scope, freshness and incremental lifecycle."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


class ProjectGraphTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="morix-graphify-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for name in (
            ".graphifyignore",
            ".gitignore",
            "tools/graphify/pyproject.toml",
            "tools/graphify/uv.lock",
            "tools/graphify/project.py",
            "tools/graphify/run",
            "tools/graphify/rg.conf",
            ".codex/skills/graphify/SKILL.md",
        ):
            self.write(name, (PROJECT / name).read_text())
        self.write("docs/openapi.v1.json", "{}")
        self.write("frontend/src/api/contract.json", "{}")
        self.write("backend/app/example.py", "def original():\n    return 1\n")
        self.write("frontend/src/example.ts", "export function widget() { return 1; }\n")
        self.write("docs/EXAMPLE.md", "# Example\n\n## Behavior\nSynthetic fixture.\n")
        self.build = self.run_tool("rebuild")

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def run_tool(self, command, expected=0, arguments=()):
        environment = os.environ.copy()
        environment["GRAPHIFY_OUT"] = str(self.root / "graphify-out")
        result = subprocess.run(
            [sys.executable, str(self.root / "tools/graphify/project.py"), command, *arguments],
            cwd=self.root,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def graph(self):
        return json.loads((self.root / "graphify-out/graph.json").read_text())

    def test_exclusions_and_noop_refresh(self):
        for name in (
            ".env",
            "fonts/private.py",
            "logo/private.ts",
            ".agents/private.py",
            "backend/app/.env",
            "backend/app/secrets/private.py",
            "backend/app/customer-data/records.py",
            "backend/app/backups/dump.py",
            "backend/app/__pycache__/cached.py",
            "frontend/src/node_modules/vendor.ts",
            "frontend/src/dist/output.ts",
            "frontend/src/data/records.json",
            "frontend/src/fonts/font.ts",
            "docs/customer-data/records.md",
        ):
            self.write(name, "PRIVATE_FIXTURE_MARKER\n")
        inventory = json.loads(self.run_tool("inventory"))
        self.assertIn("backend/app/example.py", inventory["files"])
        self.assertIn("frontend/src/example.ts", inventory["files"])
        self.assertFalse(any("private" in p or "records" in p for p in inventory["files"]))
        graph_path = self.root / "graphify-out/graph.json"
        before = graph_path.stat().st_mtime_ns
        self.assertIn('"fresh": true', self.run_tool("status"))
        self.assertIn("no extraction", self.run_tool("refresh"))
        self.assertEqual(before, graph_path.stat().st_mtime_ns)

    def test_preserved_mtime_edit_rename_and_delete(self):
        path = self.root / "backend/app/example.py"
        previous_time = path.stat()
        path.write_text("def modified():\n    return 2\n")
        os.utime(path, ns=(previous_time.st_atime_ns, previous_time.st_mtime_ns))
        self.assertIn("backend/app/example.py", self.run_tool("status", expected=1))
        self.assertIn("Incremental", self.run_tool("refresh"))
        labels = str([node.get("label") for node in self.graph()["nodes"]])
        self.assertIn("modified", labels)
        self.assertNotIn("original", labels)
        path.rename(self.root / "backend/app/renamed.py")
        self.run_tool("refresh")
        sources = {node.get("source_file") for node in self.graph()["nodes"]}
        self.assertIn("backend/app/renamed.py", sources)
        self.assertNotIn("backend/app/example.py", sources)
        (self.root / "backend/app/renamed.py").unlink()
        self.run_tool("refresh")
        self.assertNotIn("backend/app/renamed.py", str(self.graph()["nodes"]))
        self.run_tool("status")

    def test_contract_policy_and_manifest_freshness(self):
        self.write("docs/openapi.v1.json", '{"changed":true}')
        self.assertIn("docs/openapi.v1.json", self.run_tool("status", expected=1))
        self.run_tool("refresh")
        (self.root / "graphify-out/manifest.json").unlink()
        self.assertIn('"rebuild_required": true', self.run_tool("status", expected=1))
        self.run_tool("refresh", expected=1)
        self.run_tool("rebuild")
        with (self.root / ".graphifyignore").open("a") as stream:
            stream.write("\n# policy change\n")
        self.assertIn('"rebuild_required": true', self.run_tool("status", expected=1))

    def test_graph_tampering_and_source_symlink(self):
        with (self.root / "graphify-out/graph.json").open("a") as stream:
            stream.write("\n")
        self.assertIn('"rebuild_required": true', self.run_tool("status", expected=1))
        self.run_tool("rebuild")
        (self.root / "backend/app/link.py").symlink_to(self.root / "backend/app/example.py")
        self.run_tool("inventory", expected=1)

    def test_callers_crosscheck_excludes_dependencies_and_data(self):
        for path in (
            "frontend/src/node_modules/vendor.ts",
            "frontend/src/data/records.ts",
            "frontend/src/fonts/font.ts",
            "frontend/src/dist/output.ts",
        ):
            self.write(path, "widget(); // PRIVATE_FIXTURE_MARKER\n")
        self.write("frontend/src/caller.ts", "widget(); // ALLOWED_CALLER\n")
        output = self.run_tool("callers", arguments=("widget",))
        self.assertIn("ALLOWED_CALLER", output)
        self.assertNotIn("PRIVATE_FIXTURE_MARKER", output)


if __name__ == "__main__":
    unittest.main()
