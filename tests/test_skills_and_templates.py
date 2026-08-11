import unittest
from pathlib import Path

from novel_tools.document import parse_document


ROOT = Path(__file__).resolve().parents[1]


class TemplateContractTest(unittest.TestCase):
    def test_all_templates_are_parseable_and_have_required_metadata(self):
        paths = sorted((ROOT / "templates").rglob("*.md"))
        self.assertEqual(len(paths), 10)
        for path in paths:
            with self.subTest(path=path):
                document = parse_document(path.read_text(encoding="utf-8"))
                self.assertIn("类型", document.metadata)
                self.assertIn("状态", document.metadata)
                self.assertIn("版本", document.metadata)

    def test_chapter_card_declares_explicit_recall_files(self):
        document = parse_document((ROOT / "templates/outline/章节卡.md").read_text(encoding="utf-8"))
        self.assertIsInstance(document.metadata["召回文件"], list)

    def test_memory_templates_require_source_sections(self):
        for name in ("角色当前状态.md", "伏笔台账.md", "阶段摘要.md"):
            body = parse_document((ROOT / "templates/memory" / name).read_text(encoding="utf-8")).body
            self.assertIn("依据", body)


class SharedProtocolTest(unittest.TestCase):
    def test_shared_protocols_cover_required_invariants(self):
        shared = ROOT / "shared"
        expected = {
            "principles.md": ["人工确认", "不得擅自"],
            "file-protocol.md": ["相对路径", "定稿章节", "事实优先级"],
            "conflict-protocol.md": ["C1", "C2", "C3", "C4", "C5"],
            "prompt-assembly.md": ["P0", "P1", "P2", "P3", "P4", "P5"],
            "quality-standards.md": ["逻辑", "节奏", "角色", "合规"],
        }
        for name, terms in expected.items():
            content = (shared / name).read_text(encoding="utf-8")
            for term in terms:
                self.assertIn(term, content)

    def test_shared_protocols_do_not_depend_on_vendor_syntax_or_absolute_paths(self):
        forbidden = ("OpenAI", "Claude", "Gemini", "/Users/", "C:\\")
        for path in (ROOT / "shared").glob("*.md"):
            content = path.read_text(encoding="utf-8")
            for term in forbidden:
                self.assertNotIn(term, content)


class SkillContractTest(unittest.TestCase):
    EXPECTED = {
        "novel-orchestrator",
        "novel-project-init",
        "novel-positioning",
        "novel-setting",
        "novel-outline",
        "novel-chapter",
        "novel-review",
        "novel-memory",
        "novel-serial",
    }

    def test_exactly_nine_skills_have_portable_entry_files(self):
        skills = {path.name for path in (ROOT / "skills").iterdir() if path.is_dir()}
        self.assertEqual(skills, self.EXPECTED)
        for skill in skills:
            path = ROOT / "skills" / skill / "SKILL.md"
            content = path.read_text(encoding="utf-8")
            self.assertLessEqual(len(content.splitlines()), 100)
            self.assertIn("description:", content)
            self.assertIn("触发条件", content)
            self.assertIn("必须读取", content)
            self.assertIn("输出", content)
            self.assertIn("禁止行为", content)
            self.assertIn("完成标准", content)

    def test_each_skill_has_at_least_one_prompt_with_all_six_layers(self):
        for skill in self.EXPECTED:
            prompts = list((ROOT / "skills" / skill / "prompts").glob("*.md"))
            self.assertTrue(prompts, skill)
            combined = "\n".join(path.read_text(encoding="utf-8") for path in prompts)
            for layer in ("P0", "P1", "P2", "P3", "P4", "P5"):
                self.assertIn(layer, combined)

    def test_skills_only_use_relative_references(self):
        for path in (ROOT / "skills").rglob("*.md"):
            content = path.read_text(encoding="utf-8")
            self.assertNotIn("/Users/", content)
            self.assertNotIn("C:\\", content)


class ReadmeTest(unittest.TestCase):
    def test_readme_contains_required_workflows(self):
        content = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertTrue(content.startswith("# 自动化小说开发skill\n"))
        old_name = "可迁移网络小说全流程" + " Skill 工具包"
        self.assertNotIn(old_name, content)
        for heading in (
            "一分钟安装",
            "支持的 AI 工具",
            "安装器用法",
            "初始化小说",
            "单章创作",
            "卷末维护",
            "安全边界",
            "故障排查",
            "运行测试",
        ):
            self.assertIn(heading, content)
        for command in (
            "curl -fsSL https://raw.githubusercontent.com/abinzhao/xiaoshuo-skill-tools/main/install.sh | bash",
            "irm https://raw.githubusercontent.com/abinzhao/xiaoshuo-skill-tools/main/install.ps1 | iex",
            "python3 installer.py install",
            "python3 tools/validate_project.py",
            "python3 tools/build_recall_pack.py",
            "python3 -m unittest discover -s tests -v",
        ):
            self.assertIn(command, content)
        self.assertIn("README.en.md", content)
        for tool in ("Claude Code", "Codex", "TRAE", "OpenCode"):
            self.assertIn(tool, content)

    def test_english_readme_covers_installation_and_workflow(self):
        content = (ROOT / "README.en.md").read_text(encoding="utf-8")
        self.assertTrue(content.startswith("# Automated Novel Development Skills\n"))
        for heading in (
            "One-command install",
            "Supported AI tools",
            "Installer reference",
            "Create a novel project",
            "Chapter workflow",
            "End-of-volume maintenance",
            "Safety boundaries",
            "Troubleshooting",
            "Tests",
        ):
            self.assertIn(heading, content)
        self.assertIn("README.md", content)
        self.assertIn("python3 installer.py uninstall", content)
        self.assertIn("Agent Skills", content)


if __name__ == "__main__":
    unittest.main()
