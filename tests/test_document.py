import unittest

from novel_tools.document import Document, parse_document, render_document


class DocumentTest(unittest.TestCase):
    def test_parses_scalars_and_indented_lists(self):
        source = """---
类型: 角色状态
状态: 已确认
版本: 3
依据:
  - 小说章节/定稿/第一卷/第001章.md
  - 人工确认记录.md
---
# 林舟
当前位置：北城
"""
        document = parse_document(source)
        self.assertEqual(document.metadata["类型"], "角色状态")
        self.assertEqual(document.metadata["版本"], 3)
        self.assertEqual(
            document.metadata["依据"],
            ["小说章节/定稿/第一卷/第001章.md", "人工确认记录.md"],
        )
        self.assertEqual(document.body, "# 林舟\n当前位置：北城\n")

    def test_round_trip_preserves_supported_values(self):
        original = Document(
            metadata={"类型": "章节卡", "状态": "待确认", "章节": 12, "召回文件": ["小说设定/核心设定.md"]},
            body="# 第12章\n",
        )
        self.assertEqual(parse_document(render_document(original)), original)

    def test_rejects_document_without_frontmatter(self):
        with self.assertRaisesRegex(ValueError, "缺少 YAML Frontmatter"):
            parse_document("# 普通正文\n")


if __name__ == "__main__":
    unittest.main()
