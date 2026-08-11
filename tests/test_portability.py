import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from novel_tools.portability import validate_portability
from novel_tools.project import validate_project
from novel_tools.recall import build_recall_pack
from tests.helpers import make_minimal_project, write_document


class PortabilityTest(unittest.TestCase):
    def test_project_works_after_copy_to_another_absolute_path(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            source = make_minimal_project(Path(first) / "长篇小说")
            setting = source / "小说设定/核心设定.md"
            write_document(setting, {"类型": "核心设定", "状态": "已确认", "版本": 1}, "# 核心设定\n代价规则\n")
            card = source / "小说大纲/章节卡/第10000章.md"
            write_document(
                card,
                {"类型": "章节卡", "状态": "已确认", "版本": 1, "章节": 10000, "召回文件": ["小说设定/核心设定.md"]},
                "# 第10000章\n",
            )
            target = Path(second) / "迁移后的小说"
            shutil.copytree(source, target)
            self.assertEqual(validate_project(target), [])
            self.assertEqual(validate_portability(target), [])
            self.assertIn("代价规则", build_recall_pack(target, target / "小说大纲/章节卡/第10000章.md"))

    def test_recall_does_not_scan_chapter_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(root / "小说设定/核心设定.md", {"类型": "核心设定", "状态": "已确认", "版本": 1}, "# 核心设定\n")
            card = root / "小说大纲/章节卡/第10000章.md"
            write_document(card, {"类型": "章节卡", "状态": "已确认", "版本": 1, "召回文件": ["小说设定/核心设定.md"]}, "# 卡\n")
            with patch.object(Path, "rglob", side_effect=AssertionError("召回不得全量扫描")):
                build_recall_pack(root, card)

    def test_portability_reports_absolute_references(self):
        references = (
            "/用户/小说/设定.md",
            r"C:\小说\设定.md",
            "C:/小说/设定.md",
            r"\\server\share\小说\设定.md",
        )
        for reference in references:
            with self.subTest(reference=reference), tempfile.TemporaryDirectory() as directory:
                root = make_minimal_project(Path(directory))
                path = root / "小说设定/核心设定.md"
                write_document(
                    path,
                    {"类型": "核心设定", "状态": "已确认", "版本": 1},
                    f"# 核心设定\n错误引用：{reference}\n",
                )
                issues = validate_portability(root)
                self.assertEqual([issue.code for issue in issues], ["X001"])

    def test_portability_allows_dot_relative_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            path = root / "小说设定/核心设定.md"
            write_document(
                path,
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "# 核心设定\n引用：./局部设定.md\n备忘：../共享说明.md\n",
            )
            self.assertEqual(validate_portability(root), [])

    def test_portability_rejects_markdown_symlink_outside_project(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = make_minimal_project(base / "project")
            outside = base / "outside.md"
            outside.write_text("# 外部文件\n", encoding="utf-8")
            link = root / "小说设定/外部.md"
            link.symlink_to(outside)

            issues = validate_portability(root)

            self.assertEqual([issue.code for issue in issues], ["X002"])
            self.assertEqual(issues[0].path, "小说设定/外部.md")

    def test_portability_reports_broken_markdown_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            link = root / "小说设定/断链.md"
            link.symlink_to("不存在.md")

            issues = validate_portability(root)

            self.assertEqual([issue.code for issue in issues], ["X002"])
            self.assertEqual(issues[0].path, "小说设定/断链.md")

    def test_portability_allows_internal_relative_markdown_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            target = root / "小说设定/核心设定.md"
            write_document(target, {"类型": "核心设定", "状态": "已确认", "版本": 1}, "# 核心设定\n")
            (root / "小说设定/别名.md").symlink_to("核心设定.md")

            self.assertEqual(validate_portability(root), [])


if __name__ == "__main__":
    unittest.main()
