from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import project_insight


class ProjectInsightTests(unittest.TestCase):
    def test_detects_stack_and_health(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src" / "main.py").write_text("print('hello')\n# TODO: add parser\n", encoding="utf-8")
            (root / "pubspec.yaml").write_text("name: demo\n", encoding="utf-8")
            (root / "package.json").write_text("{\"name\":\"demo\"}\n", encoding="utf-8")
            (root / "secrets.env").write_text("api_key=abc1234567890secret\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_main.py").write_text("def test_one():\n    assert True\n", encoding="utf-8")

            analysis = project_insight.scan_project(root)
            self.assertGreaterEqual(analysis.file_count, 6)
            self.assertIn("Python", analysis.stack)
            self.assertIn("Flutter", analysis.stack)
            self.assertIn("Node.js", analysis.stack)
            self.assertTrue(any("follow-up notes" in flag for flag in analysis.health_flags))
            self.assertTrue(any("secrets.env" in item for item in analysis.secrets))

    def test_json_output_is_serializable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n", encoding="utf-8")
            analysis = project_insight.scan_project(root)
            payload = json.dumps(analysis.to_dict(), ensure_ascii=False)
            self.assertIn("README.md", payload)

    def test_markdown_has_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n", encoding="utf-8")
            analysis = project_insight.scan_project(root)
            report = project_insight.render_markdown(analysis)
            self.assertIn("Project Health", report)
            self.assertIn("Top File Types", report)


if __name__ == "__main__":
    unittest.main()
