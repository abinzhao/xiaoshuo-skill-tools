import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import make_minimal_project


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class CliOutputSafetyTest(unittest.TestCase):
    def run_cli(self, script: str, project: Path, output: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(REPOSITORY_ROOT / "tools" / script), str(project), "--output", str(output)],
            cwd=REPOSITORY_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_compact_allows_output_in_volume_inspection(self):
        with tempfile.TemporaryDirectory() as directory:
            project = make_minimal_project(Path(directory) / "project")
            output = project / "创作审校/卷末体检/压缩建议.md"
            output.write_text("旧报告\n", encoding="utf-8")

            result = self.run_cli("compact_memory.py", project, output)

            self.assertEqual(result.returncode, 0, result.stderr)
            content = output.read_text(encoding="utf-8")
            self.assertIn("# 记忆压缩建议", content)
            self.assertNotIn("旧报告", content)

    def test_check_allows_output_in_conflict_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            project = make_minimal_project(Path(directory) / "project")
            output = project / "创作审校/冲突报告/一致性报告.md"
            output.write_text("旧报告\n", encoding="utf-8")

            result = self.run_cli("check_consistency.py", project, output)

            self.assertEqual(result.returncode, 0, result.stderr)
            content = output.read_text(encoding="utf-8")
            self.assertIn("# 一致性冲突报告", content)
            self.assertNotIn("旧报告", content)

    def test_compact_rejects_core_settings_and_external_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = make_minimal_project(root / "project")
            outputs = (
                project / "小说设定/核心设定.md",
                root / "outside/压缩建议.md",
            )

            for output in outputs:
                with self.subTest(output=output):
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text("不可覆盖\n", encoding="utf-8")
                    result = self.run_cli("compact_memory.py", project, output)

                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(output.read_text(encoding="utf-8"), "不可覆盖\n")

    def test_check_rejects_core_settings_and_external_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = make_minimal_project(root / "project")
            outputs = (
                project / "小说设定/核心设定.md",
                root / "outside/一致性报告.md",
            )

            for output in outputs:
                with self.subTest(output=output):
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text("不可覆盖\n", encoding="utf-8")
                    result = self.run_cli("check_consistency.py", project, output)

                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(output.read_text(encoding="utf-8"), "不可覆盖\n")


if __name__ == "__main__":
    unittest.main()
