import tempfile
import unittest
from pathlib import Path

from novel_tools.consistency import check_consistency, render_conflict_report
from novel_tools.document import parse_document
from novel_tools.project import validate_project
from tests.helpers import make_minimal_project, write_document


class ConsistencyTest(unittest.TestCase):
    def test_conflict_report_is_valid_project_document(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))

            report = render_conflict_report([])
            document = parse_document(report)

            self.assertEqual("冲突报告", document.metadata["类型"])
            self.assertEqual("待确认", document.metadata["状态"])
            self.assertEqual(1, document.metadata["版本"])
            self.assertEqual([], document.metadata["依据"])
            self.assertIn("# 一致性冲突报告", document.body)

            target = root / "创作审校/冲突报告/一致性报告.md"
            target.write_text(report, encoding="utf-8")
            codes = {issue.code for issue in validate_project(root)}
            self.assertFalse({"D001", "D002"} & codes)

    def test_reports_missing_relative_source_and_duplicate_foreshadow_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(
                root / "小说记忆/04_线索记忆/伏笔台账.md",
                {"类型": "伏笔台账", "状态": "已确认", "版本": 1, "依据": ["小说章节/定稿/不存在.md"]},
                "# 伏笔台账\n| F001 | 门后的声音 |\n| F001 | 黑色戒指 |\n",
            )
            issues = check_consistency(root)
            codes = {issue.code for issue in issues}
            self.assertIn("C501", codes)
            self.assertIn("C502", codes)
            report = render_conflict_report(issues)
            self.assertIn("事实优先级", report)
            self.assertIn("不得自动修改定稿正文", report)

    def test_rejects_absolute_and_outside_sources_even_when_files_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = make_minimal_project(base / "project")
            outside = base / "outside.md"
            outside.write_text("external", encoding="utf-8")
            write_document(
                root / "小说记忆/01_剧情记忆/绝对路径.md",
                {"类型": "阶段摘要", "状态": "已确认", "版本": 1, "依据": [str(outside)]},
            )
            write_document(
                root / "小说记忆/01_剧情记忆/越界路径.md",
                {"类型": "阶段摘要", "状态": "已确认", "版本": 1, "依据": ["../outside.md"]},
            )

            issues = check_consistency(root)
            messages = [issue.message for issue in issues if issue.code == "C501"]
            self.assertTrue(any("绝对路径" in message for message in messages))
            self.assertTrue(any("项目外" in message for message in messages))

    def test_reports_chapter_filename_metadata_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(
                root / "小说章节/草稿/第001章-开端.md",
                {"类型": "章节草稿", "状态": "草稿", "版本": 1, "章节": 2, "依据": []},
                "# 第001章\n",
            )

            issues = check_consistency(root)
            self.assertTrue(
                any(issue.code == "C501" and "文件名章节编号 1 与 metadata 章节 2 不一致" in issue.message for issue in issues)
            )

    def test_reports_different_confirmed_locations_for_same_character_and_time(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            for name, location in (
                ("北城记录.md", "北城"),
                ("南城记录.md", "南城"),
            ):
                write_document(
                    root / "小说记忆/05_时序记忆" / name,
                    {
                        "类型": "时序记忆",
                        "状态": "已确认",
                        "版本": 1,
                        "角色": "林舟",
                        "时间": "第一日夜",
                        "位置": location,
                    },
                )

            issues = check_consistency(root)
            self.assertTrue(
                any(
                    issue.code == "C301"
                    and "林舟" in issue.message
                    and "第一日夜" in issue.message
                    and "北城" in issue.message
                    and "南城" in issue.message
                    for issue in issues
                )
            )

    def test_ignores_locations_that_are_not_confirmed_current_state(self):
        for status in ("草稿", "待确认", "已失效", "已归档"):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                root = make_minimal_project(Path(directory))
                for name, document_status, location in (
                    ("当前记录.md", "已确认", "北城"),
                    ("非当前记录.md", status, "南城"),
                ):
                    write_document(
                        root / "小说记忆/05_时序记忆" / name,
                        {
                            "类型": "时序记忆",
                            "状态": document_status,
                            "版本": 1,
                            "角色": "林舟",
                            "时间": "第一日夜",
                            "位置": location,
                        },
                    )

                self.assertFalse(any(issue.code == "C301" for issue in check_consistency(root)))

    def test_maps_confirmed_frontmatter_fact_conflicts_by_document_type(self):
        cases = (
            ("核心设定", "C101"),
            ("角色档案", "C201"),
            ("时序记忆", "C301"),
            ("总纲", "C401"),
            ("阶段摘要", "C501"),
        )
        for kind, expected_code in cases:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                root = make_minimal_project(Path(directory))
                for index, value in enumerate(("值甲", "值乙"), start=1):
                    write_document(
                        root / "小说记忆/06_创作记忆" / f"事实{index}.md",
                        {
                            "类型": kind,
                            "状态": "已确认",
                            "版本": 1,
                            "事实ID": f"FACT-{kind}",
                            "事实值": value,
                        },
                    )

                issues = check_consistency(root)
                self.assertTrue(
                    any(issue.code == expected_code and f"FACT-{kind}" in issue.message for issue in issues),
                    issues,
                )

    def test_does_not_guess_semantic_conflicts_from_natural_language(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(
                root / "小说设定/规则甲.md",
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "灵力不能恢复。\n",
            )
            write_document(
                root / "小说设定/规则乙.md",
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "灵力可以恢复。\n",
            )

            self.assertFalse(any(issue.code == "C101" for issue in check_consistency(root)))


if __name__ == "__main__":
    unittest.main()
