import tempfile
import unittest
from pathlib import Path

from novel_tools.project import validate_project
from tests.helpers import make_minimal_project, write_document


class ValidateProjectTest(unittest.TestCase):
    def test_valid_minimal_project_has_no_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            self.assertEqual(validate_project(root), [])

    def test_reports_missing_core_directories_and_files(self):
        with tempfile.TemporaryDirectory() as directory:
            issues = validate_project(Path(directory))
            codes = {issue.code for issue in issues}
            self.assertIn("P001", codes)
            self.assertIn("P002", codes)

    def test_reports_invalid_document_status(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            path = root / "创作状态.md"
            path.write_text(path.read_text(encoding="utf-8").replace("状态: 已确认", "状态: 随便"), encoding="utf-8")
            self.assertIn("D003", {issue.code for issue in validate_project(root)})

    def test_includes_portability_issues(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(
                root / "小说设定/核心设定.md",
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "# 核心设定\n依据：C:/novel/setting.md\n",
            )
            self.assertIn("X001", {issue.code for issue in validate_project(root)})

    def test_rejects_external_markdown_symlink_and_includes_portability_issue(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = make_minimal_project(base / "project")
            outside = base / "outside.md"
            write_document(outside, {"类型": "外部", "状态": "已确认", "版本": 1}, "# 外部文件\n")
            (root / "小说设定/外部.md").symlink_to(outside)

            issues = validate_project(root)

            self.assertEqual(
                {(issue.code, issue.path) for issue in issues},
                {
                    ("P003", "小说设定/外部.md"),
                    ("X002", "小说设定/外部.md"),
                },
            )

    def test_reports_broken_markdown_symlink_and_includes_portability_issue(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            (root / "小说设定/断链.md").symlink_to("不存在.md")

            issues = validate_project(root)

            self.assertEqual(
                {(issue.code, issue.path) for issue in issues},
                {
                    ("D001", "小说设定/断链.md"),
                    ("X002", "小说设定/断链.md"),
                },
            )


if __name__ == "__main__":
    unittest.main()
