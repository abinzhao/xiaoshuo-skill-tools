import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from novel_tools.document import parse_document
from novel_tools.project import validate_project
from novel_tools.recall import build_recall_pack
from tests.helpers import make_minimal_project, write_document


class RecallPackTest(unittest.TestCase):
    def test_output_is_valid_project_document(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {"类型": "章节卡", "状态": "已确认", "版本": 1, "召回文件": []},
                "# 第001章\n可重建内容。\n",
            )

            output = build_recall_pack(root, card)
            document = parse_document(output)

            self.assertEqual("本章召回包", document.metadata["类型"])
            self.assertEqual("已确认", document.metadata["状态"])
            self.assertEqual(1, document.metadata["版本"])
            self.assertEqual(["小说大纲/章节卡/第001章.md"], document.metadata["依据"])
            self.assertIn("# 本章召回包", document.body)

            target = root / "小说记忆/00_当前上下文/本章召回包.md"
            target.write_text(output, encoding="utf-8")
            codes = {issue.code for issue in validate_project(root)}
            self.assertFalse({"D001", "D002"} & codes)

    def test_rejects_unconfirmed_or_wrong_type_chapter_card(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            card = root / "小说大纲/章节卡/第001章.md"

            for metadata, message in (
                (
                    {"类型": "章节卡", "状态": "待确认", "版本": 1, "召回文件": []},
                    "章节卡状态必须是已确认",
                ),
                (
                    {"类型": "总纲", "状态": "已确认", "版本": 1, "召回文件": []},
                    "类型必须是章节卡",
                ),
            ):
                with self.subTest(metadata=metadata):
                    write_document(card, metadata, "# 第001章\n")

                    with self.assertRaisesRegex(ValueError, message):
                        build_recall_pack(root, card)

    def test_rejects_draft_or_unconfirmed_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            reference = root / "小说设定/核心设定.md"
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {
                    "类型": "章节卡",
                    "状态": "已确认",
                    "版本": 1,
                    "召回文件": ["小说设定/核心设定.md"],
                },
                "# 第001章\n",
            )

            for status in ("草稿", "待确认"):
                with self.subTest(status=status):
                    write_document(
                        reference,
                        {"类型": "核心设定", "状态": status, "版本": 1},
                        "# 核心设定\n未确认内容。\n",
                    )

                    with self.assertRaisesRegex(ValueError, "召回文件状态必须是已确认"):
                        build_recall_pack(root, card)

    def test_output_only_allows_current_recall_pack_inside_project(self):
        script = Path(__file__).resolve().parents[1] / "tools/build_recall_pack.py"
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory) / "project")
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {"类型": "章节卡", "状态": "已确认", "版本": 1, "召回文件": []},
                "# 第001章\n可重建内容。\n",
            )
            output = root / "小说记忆/00_当前上下文/本章召回包.md"
            output.write_text("旧召回包\n", encoding="utf-8")

            subprocess.run(
                [sys.executable, str(script), str(root), str(card), "--output", str(output)],
                check=True,
                capture_output=True,
                text=True,
            )

            rebuilt = output.read_text(encoding="utf-8")
            self.assertIn("可重建内容", rebuilt)
            self.assertNotIn("旧召回包", rebuilt)

            protected = root / "小说设定/核心设定.md"
            protected.write_text("不可覆盖\n", encoding="utf-8")
            outside = Path(directory) / "outside.md"
            for forbidden in (protected, outside):
                with self.subTest(output=forbidden):
                    result = subprocess.run(
                        [sys.executable, str(script), str(root), str(card), "--output", str(forbidden)],
                        capture_output=True,
                        text=True,
                    )

                    self.assertNotEqual(0, result.returncode)
                    self.assertIn("输出路径", result.stderr)

            self.assertEqual("不可覆盖\n", protected.read_text(encoding="utf-8"))
            self.assertFalse(outside.exists())

    def test_reads_only_explicit_project_relative_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(
                root / "小说设定/核心设定.md",
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "# 核心设定\n灵能有代价。\n",
            )
            write_document(
                root / "小说设定/无关设定.md",
                {"类型": "世界观", "状态": "已确认", "版本": 1},
                "# 不应加载\n",
            )
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {
                    "类型": "章节卡",
                    "状态": "已确认",
                    "版本": 1,
                    "章节": 1,
                    "召回文件": ["小说设定/核心设定.md"],
                },
                "# 第001章\n## 本章任务\n主角首次使用灵能。\n",
            )

            result = build_recall_pack(root, card)

            self.assertIn("灵能有代价", result)
            self.assertIn("主角首次使用灵能", result)
            self.assertNotIn("不应加载", result)

    def test_rejects_reference_outside_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {
                    "类型": "章节卡",
                    "状态": "已确认",
                    "版本": 1,
                    "召回文件": ["../secret.md"],
                },
                "# 第001章\n",
            )

            with self.assertRaisesRegex(ValueError, "项目外部"):
                build_recall_pack(root, card)

    def test_rejects_chapter_card_outside_project(self):
        with tempfile.TemporaryDirectory() as project_directory, tempfile.TemporaryDirectory() as outside_directory:
            root = make_minimal_project(Path(project_directory))
            card = Path(outside_directory) / "第001章.md"
            write_document(
                card,
                {"类型": "章节卡", "状态": "已确认", "版本": 1, "召回文件": []},
                "# 第001章\n",
            )

            with self.assertRaisesRegex(ValueError, "项目外部"):
                build_recall_pack(root, card)

    def test_does_not_scan_project_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            setting = root / "小说设定/核心设定.md"
            write_document(
                setting,
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "# 核心设定\n灵能有代价。\n",
            )
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {
                    "类型": "章节卡",
                    "状态": "已确认",
                    "版本": 1,
                    "召回文件": ["小说设定/核心设定.md"],
                },
                "# 第001章\n",
            )

            with (
                patch.object(Path, "rglob", side_effect=AssertionError("召回不得全量扫描")),
                patch.object(Path, "glob", side_effect=AssertionError("召回不得全量扫描")),
            ):
                result = build_recall_pack(root, card)

            self.assertIn("灵能有代价", result)


if __name__ == "__main__":
    unittest.main()
