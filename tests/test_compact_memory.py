import tempfile
import unittest
from pathlib import Path

from novel_tools.compaction import build_compaction_report
from novel_tools.document import parse_document
from novel_tools.project import validate_project
from tests.helpers import make_minimal_project, write_document


class CompactionTest(unittest.TestCase):
    def test_report_is_valid_project_document(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))

            report = build_compaction_report(root)
            document = parse_document(report)

            self.assertEqual("记忆压缩建议", document.metadata["类型"])
            self.assertEqual("待确认", document.metadata["状态"])
            self.assertEqual(1, document.metadata["版本"])
            self.assertEqual([], document.metadata["依据"])
            self.assertIn("# 记忆压缩建议", document.body)

            target = root / "创作审校/卷末体检/记忆压缩建议.md"
            target.write_text(report, encoding="utf-8")
            codes = {issue.code for issue in validate_project(root)}
            self.assertFalse({"D001", "D002"} & codes)

    def test_reports_oversized_summary_and_never_changes_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            summary = root / "小说记忆/01_剧情记忆/卷级摘要/第一卷.md"
            write_document(
                summary,
                {"类型": "卷级摘要", "状态": "已确认", "版本": 1, "依据": ["人工确认记录.md"]},
                "# 第一卷\n" + "关键因果。" * 1200,
            )
            before = summary.read_bytes()
            report = build_compaction_report(root)
            self.assertIn("超过卷级摘要建议上限", report)
            self.assertEqual(summary.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
