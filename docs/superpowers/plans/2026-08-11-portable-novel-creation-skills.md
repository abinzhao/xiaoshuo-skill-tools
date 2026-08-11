# 可迁移网络小说全流程 Skill 工具包 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一套以 Markdown Skill/Prompt 为核心、以小说文件夹为唯一数据边界、可迁移到任意 AI 工具的网络小说全流程创作工具包。

**Architecture:** 系统由 `1+8` 个 Skill、共享协议与模板、六个可选 Python 标准库工具组成。小说事实以 Markdown 文件保存，工具只执行确定性的解析、校验、召回、压缩建议和章节状态流转，不生成文学内容或擅自修改已确认事实。

**Tech Stack:** Markdown、Python 3.11+ 标准库、`unittest`、UTF-8、跨平台相对路径。

**Design Spec:** `docs/superpowers/specs/2026-08-11-portable-novel-creation-skills-design.md`

**Version Control Note:** 当前目录不是 Git 仓库。以下任务以测试通过作为检查点，不执行 `git commit`。若执行前由用户初始化 Git，可在每个任务完成后提交该任务列出的文件。

---

## 1. 文件结构与职责

```text
xiaoshuo-skill-tools/
├── README.md
├── text.md
├── novel_tools/
│   ├── __init__.py
│   ├── document.py
│   ├── issues.py
│   ├── project.py
│   ├── recall.py
│   ├── consistency.py
│   ├── compaction.py
│   ├── lifecycle.py
│   └── portability.py
├── tools/
│   ├── validate_project.py
│   ├── build_recall_pack.py
│   ├── compact_memory.py
│   ├── check_consistency.py
│   ├── new_chapter.py
│   └── finalize_chapter.py
├── skills/
│   ├── novel-orchestrator/
│   ├── novel-project-init/
│   ├── novel-positioning/
│   ├── novel-setting/
│   ├── novel-outline/
│   ├── novel-chapter/
│   ├── novel-review/
│   ├── novel-memory/
│   └── novel-serial/
├── shared/
│   ├── principles.md
│   ├── file-protocol.md
│   ├── conflict-protocol.md
│   ├── prompt-assembly.md
│   └── quality-standards.md
├── templates/
│   ├── project/
│   ├── setting/
│   ├── outline/
│   ├── memory/
│   ├── chapter/
│   └── review/
└── tests/
    ├── __init__.py
    ├── helpers.py
    ├── test_document.py
    ├── test_validate_project.py
    ├── test_build_recall_pack.py
    ├── test_check_consistency.py
    ├── test_compact_memory.py
    ├── test_chapter_lifecycle.py
    ├── test_skills_and_templates.py
    └── test_portability.py
```

### 固定公共接口

```python
@dataclass(frozen=True)
class Document:
    metadata: dict[str, object]
    body: str

@dataclass(frozen=True)
class Issue:
    code: str
    severity: str
    path: str
    message: str

def parse_document(text: str) -> Document: ...
def render_document(document: Document) -> str: ...
def validate_project(root: Path) -> list[Issue]: ...
def build_recall_pack(root: Path, chapter_card: Path) -> str: ...
def check_consistency(root: Path) -> list[Issue]: ...
def build_compaction_report(root: Path) -> str: ...
def create_chapter(root: Path, volume: int, chapter: int, title: str) -> list[Path]: ...
def finalize_chapter(root: Path, revision: Path, review: Path) -> Path: ...
def validate_portability(root: Path) -> list[Issue]: ...
```

---

### Task 1: Markdown 文档协议与统一问题模型

**Files:**
- Create: `novel_tools/__init__.py`
- Create: `novel_tools/document.py`
- Create: `novel_tools/issues.py`
- Create: `tests/__init__.py`
- Create: `tests/test_document.py`

- [ ] **Step 1: 写 Frontmatter 解析失败测试**

```python
# tests/test_document.py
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
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_document -v
```

Expected: `ModuleNotFoundError: No module named 'novel_tools'`。

- [ ] **Step 3: 实现最小文档协议**

```python
# novel_tools/document.py
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    metadata: dict[str, object]
    body: str


def _parse_scalar(value: str) -> object:
    value = value.strip()
    if value.isdigit():
        return int(value)
    if value in {"true", "false"}:
        return value == "true"
    return value.strip('"').strip("'")


def parse_document(text: str) -> Document:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("缺少 YAML Frontmatter")
    try:
        end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("Frontmatter 未闭合") from exc

    metadata: dict[str, object] = {}
    current_list: str | None = None
    for raw_line in lines[1:end]:
        line = raw_line.rstrip("\r\n")
        if line.startswith("  - ") and current_list:
            value = metadata[current_list]
            assert isinstance(value, list)
            value.append(_parse_scalar(line[4:]))
            continue
        if ":" not in line:
            raise ValueError(f"无法解析 Frontmatter 行: {line}")
        key, raw_value = line.split(":", 1)
        key = key.strip()
        if not raw_value.strip():
            metadata[key] = []
            current_list = key
        else:
            metadata[key] = _parse_scalar(raw_value)
            current_list = None
    return Document(metadata=metadata, body="".join(lines[end + 1 :]))


def render_document(document: Document) -> str:
    lines = ["---\n"]
    for key, value in document.metadata.items():
        if isinstance(value, list):
            lines.append(f"{key}:\n")
            lines.extend(f"  - {item}\n" for item in value)
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}\n")
        else:
            lines.append(f"{key}: {value}\n")
    lines.append("---\n")
    lines.append(document.body)
    return "".join(lines)
```

```python
# novel_tools/issues.py
from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str
    path: str
    message: str
```

```python
# novel_tools/__init__.py
"""可迁移小说创作工具的确定性文件处理核心。"""
```

`tests/__init__.py` 创建为空文件。

- [ ] **Step 4: 运行测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_document -v
```

Expected: 3 tests，全部 `OK`。

---

### Task 2: 项目结构校验器

**Files:**
- Create: `novel_tools/project.py`
- Create: `tools/validate_project.py`
- Create: `tests/helpers.py`
- Create: `tests/test_validate_project.py`

- [ ] **Step 1: 写项目校验失败测试**

```python
# tests/helpers.py
from pathlib import Path

from novel_tools.document import Document, render_document


REQUIRED_DIRS = (
    "小说设定",
    "小说设定/角色档案",
    "小说设定/地点与势力",
    "小说大纲",
    "小说大纲/卷纲",
    "小说大纲/细纲",
    "小说大纲/章节卡",
    "小说章节",
    "小说章节/草稿",
    "小说章节/修订稿",
    "小说章节/定稿",
    "小说记忆",
    "小说记忆/00_当前上下文",
    "小说记忆/01_剧情记忆",
    "小说记忆/02_角色记忆",
    "小说记忆/03_世界记忆",
    "小说记忆/04_线索记忆",
    "小说记忆/05_时序记忆",
    "小说记忆/06_创作记忆",
    "小说记忆/07_检索索引",
    "创作审校/章节审校",
    "创作审校/冲突报告",
    "创作审校/卷末体检",
    "连载运营",
)


def write_document(path: Path, metadata: dict[str, object], body: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_document(Document(metadata, body)), encoding="utf-8")


def make_minimal_project(root: Path) -> Path:
    for directory in REQUIRED_DIRS:
        (root / directory).mkdir(parents=True, exist_ok=True)
    write_document(
        root / "创作状态.md",
        {"类型": "创作状态", "状态": "已确认", "版本": 1, "当前阶段": "策划", "当前卷": 0, "当前章": 0},
        "# 创作状态\n",
    )
    write_document(
        root / "人工确认记录.md",
        {"类型": "人工确认记录", "状态": "已确认", "版本": 1},
        "# 人工确认记录\n",
    )
    return root
```

```python
# tests/test_validate_project.py
import tempfile
import unittest
from pathlib import Path

from novel_tools.project import validate_project
from tests.helpers import make_minimal_project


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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_validate_project -v
```

Expected: 导入 `novel_tools.project` 失败。

- [ ] **Step 3: 实现最小项目校验**

```python
# novel_tools/project.py
from pathlib import Path

from novel_tools.document import parse_document
from novel_tools.issues import Issue

REQUIRED_DIRECTORIES = (
    "小说设定",
    "小说设定/角色档案",
    "小说设定/地点与势力",
    "小说大纲",
    "小说大纲/卷纲",
    "小说大纲/细纲",
    "小说大纲/章节卡",
    "小说章节",
    "小说章节/草稿",
    "小说章节/修订稿",
    "小说章节/定稿",
    "小说记忆",
    "小说记忆/00_当前上下文",
    "小说记忆/01_剧情记忆",
    "小说记忆/02_角色记忆",
    "小说记忆/03_世界记忆",
    "小说记忆/04_线索记忆",
    "小说记忆/05_时序记忆",
    "小说记忆/06_创作记忆",
    "小说记忆/07_检索索引",
    "创作审校/章节审校",
    "创作审校/冲突报告",
    "创作审校/卷末体检",
    "连载运营",
)
REQUIRED_FILES = ("创作状态.md", "人工确认记录.md")
ALLOWED_STATUSES = {"草稿", "待确认", "已确认", "已失效", "已归档"}


def validate_project(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    for name in REQUIRED_DIRECTORIES:
        if not (root / name).is_dir():
            issues.append(Issue("P001", "error", name, f"缺少核心目录: {name}"))
    for name in REQUIRED_FILES:
        if not (root / name).is_file():
            issues.append(Issue("P002", "error", name, f"缺少核心文件: {name}"))

    for path in sorted(root.rglob("*.md")):
        try:
            document = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            issues.append(Issue("D001", "error", path.relative_to(root).as_posix(), str(exc)))
            continue
        for key in ("类型", "状态", "版本"):
            if key not in document.metadata:
                issues.append(Issue("D002", "error", path.relative_to(root).as_posix(), f"缺少字段: {key}"))
        status = document.metadata.get("状态")
        if status is not None and status not in ALLOWED_STATUSES:
            issues.append(Issue("D003", "error", path.relative_to(root).as_posix(), f"非法状态: {status}"))
    return issues
```

```python
# tools/validate_project.py
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.project import validate_project


def main() -> int:
    parser = argparse.ArgumentParser(description="校验小说项目结构和 Markdown 协议")
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    issues = validate_project(args.project.resolve())
    for issue in issues:
        print(f"{issue.severity.upper()} {issue.code} {issue.path}: {issue.message}")
    return 1 if any(issue.severity == "error" for issue in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 运行测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_validate_project -v
```

Expected: 3 tests，全部 `OK`。

- [ ] **Step 5: 验证 CLI 错误退出码**

Run:

```bash
python3 tools/validate_project.py tests
```

Expected: 输出 `P001`、`P002`，退出码为 1。

---

### Task 3: 项目与内容模板

**Files:**
- Create: `templates/project/创作状态.md`
- Create: `templates/project/人工确认记录.md`
- Create: `templates/setting/角色档案.md`
- Create: `templates/outline/总纲.md`
- Create: `templates/outline/章节卡.md`
- Create: `templates/memory/角色当前状态.md`
- Create: `templates/memory/伏笔台账.md`
- Create: `templates/memory/阶段摘要.md`
- Create: `templates/chapter/章节草稿.md`
- Create: `templates/review/审校报告.md`
- Create: `tests/test_skills_and_templates.py`

- [ ] **Step 1: 写模板契约失败测试**

```python
# tests/test_skills_and_templates.py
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.TemplateContractTest -v
```

Expected: 模板数量为 0，断言失败。

- [ ] **Step 3: 创建十个完整模板**

`templates/project/创作状态.md`：

```markdown
---
类型: 创作状态
状态: 待确认
版本: 1
当前阶段: 策划
当前卷: 0
当前章: 0
最近定稿章节:
下一步任务: 确认作品定位
---
# 创作状态

## 当前目标

## 阻塞项
```

`templates/project/人工确认记录.md`：

```markdown
---
类型: 人工确认记录
状态: 已确认
版本: 1
---
# 人工确认记录

| 日期 | 决策 | 影响文件 | 备注 |
|---|---|---|---|
```

`templates/setting/角色档案.md`：

```markdown
---
类型: 角色档案
状态: 待确认
版本: 1
---
# 角色档案

## 身份与外在特征
## 独立目标与核心动机
## 底线、弱点与矛盾面
## 能力与限制
## 认知边界
## 语言指纹
## 关系与预定弧光
```

`templates/outline/总纲.md`：

```markdown
---
类型: 总纲
状态: 待确认
版本: 1
---
# 总纲

## 核心命题与一句话故事
## 主线目标、阻力与代价
## 起承转破合
## 角色弧线
## 卷级结构
## 核心伏笔与终点
```

`templates/outline/章节卡.md`：

```markdown
---
类型: 章节卡
状态: 待确认
版本: 1
章节: 1
召回文件:
  - 小说记忆/00_当前上下文/最近剧情.md
  - 小说记忆/02_角色记忆/角色当前状态.md
---
# 第001章

## 场景与在场人物
## 本章任务
## 核心冲突
## 信息投放
## 情绪走向
## 伏笔操作
## 章末钩子
## 字数与节奏
```

`templates/memory/角色当前状态.md`：

```markdown
---
类型: 角色状态
状态: 待确认
版本: 1
更新至章节: 0
依据:
---
# 角色当前状态

| 角色 | 位置 | 身体与能力 | 心理与目标 | 关系变化 | 已知信息 | 依据 |
|---|---|---|---|---|---|---|
```

`templates/memory/伏笔台账.md`：

```markdown
---
类型: 伏笔台账
状态: 待确认
版本: 1
更新至章节: 0
依据:
---
# 伏笔台账

| ID | 内容 | 状态 | 重要度 | 埋设章节 | 计划回收 | 实际回收 | 关联对象 | 依据 |
|---|---|---|---|---|---|---|---|---|
```

`templates/memory/阶段摘要.md`：

```markdown
---
类型: 阶段摘要
状态: 待确认
版本: 1
章节范围: 1-10
依据:
---
# 阶段摘要

## 关键事件与因果
## 角色状态变化
## 世界状态变化
## 新增与回收线索
## 未解决问题
## 依据
```

`templates/chapter/章节草稿.md`：

```markdown
---
类型: 章节草稿
状态: 草稿
版本: 1
章节: 1
依据:
---
# 第001章

```

`templates/review/审校报告.md`：

```markdown
---
类型: 审校报告
状态: 待确认
版本: 1
章节: 1
结论: 需修改
依据:
---
# 章节审校

## 逻辑与设定
## 角色与认知
## 节奏与情绪
## 文笔与可读性
## 商业与合规
## 必须修改项
## 发布判断与依据
```

- [ ] **Step 4: 运行模板测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.TemplateContractTest -v
```

Expected: 3 tests，全部 `OK`。

---

### Task 4: 显式引用驱动的召回包

**Files:**
- Create: `novel_tools/recall.py`
- Create: `tools/build_recall_pack.py`
- Create: `tests/test_build_recall_pack.py`

- [ ] **Step 1: 写召回边界失败测试**

```python
# tests/test_build_recall_pack.py
import tempfile
import unittest
from pathlib import Path

from novel_tools.recall import build_recall_pack
from tests.helpers import make_minimal_project, write_document


class RecallPackTest(unittest.TestCase):
    def test_reads_only_explicit_project_relative_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            write_document(root / "小说设定/核心设定.md", {"类型": "核心设定", "状态": "已确认", "版本": 1}, "# 核心设定\n灵能有代价。\n")
            write_document(root / "小说设定/无关设定.md", {"类型": "世界观", "状态": "已确认", "版本": 1}, "# 不应加载\n")
            card = root / "小说大纲/章节卡/第001章.md"
            write_document(
                card,
                {"类型": "章节卡", "状态": "已确认", "版本": 1, "章节": 1, "召回文件": ["小说设定/核心设定.md"]},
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
                {"类型": "章节卡", "状态": "已确认", "版本": 1, "召回文件": ["../secret.md"]},
                "# 第001章\n",
            )
            with self.assertRaisesRegex(ValueError, "项目外部"):
                build_recall_pack(root, card)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_build_recall_pack -v
```

Expected: 导入 `novel_tools.recall` 失败。

- [ ] **Step 3: 实现显式召回**

```python
# novel_tools/recall.py
from pathlib import Path

from novel_tools.document import parse_document


def _resolve_inside(root: Path, reference: str) -> Path:
    root = root.resolve()
    candidate = (root / reference).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError(f"引用指向项目外部: {reference}")
    return candidate


def build_recall_pack(root: Path, chapter_card: Path) -> str:
    card = parse_document(chapter_card.read_text(encoding="utf-8"))
    references = card.metadata.get("召回文件", [])
    if not isinstance(references, list):
        raise ValueError("召回文件必须是列表")

    sections = ["# 本章召回包\n", "## 已确认章节卡\n", card.body]
    for reference in references:
        path = _resolve_inside(root, str(reference))
        if not path.is_file():
            raise FileNotFoundError(f"召回文件不存在: {reference}")
        document = parse_document(path.read_text(encoding="utf-8"))
        sections.extend([f"\n## 来源：{reference}\n", document.body])
    return "".join(sections)
```

```python
# tools/build_recall_pack.py
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.recall import build_recall_pack


def main() -> int:
    parser = argparse.ArgumentParser(description="从章节卡显式引用构建本章召回包")
    parser.add_argument("project", type=Path)
    parser.add_argument("chapter_card", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    content = build_recall_pack(args.project, args.chapter_card)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 运行测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_build_recall_pack -v
```

Expected: 2 tests，全部 `OK`。

---

### Task 5: 一致性检查与冲突报告

**Files:**
- Create: `novel_tools/consistency.py`
- Create: `tools/check_consistency.py`
- Create: `tests/test_check_consistency.py`

- [ ] **Step 1: 写冲突检测失败测试**

```python
# tests/test_check_consistency.py
import tempfile
import unittest
from pathlib import Path

from novel_tools.consistency import check_consistency, render_conflict_report
from tests.helpers import make_minimal_project, write_document


class ConsistencyTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_check_consistency -v
```

Expected: 导入 `novel_tools.consistency` 失败。

- [ ] **Step 3: 实现确定性一致性检查**

```python
# novel_tools/consistency.py
import re
from collections import Counter
from pathlib import Path

from novel_tools.document import parse_document
from novel_tools.issues import Issue

FORESHADOW_ID = re.compile(r"\bF\d{3,}\b")


def check_consistency(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root).as_posix()
        try:
            document = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        sources = document.metadata.get("依据", [])
        if isinstance(sources, list):
            for source in sources:
                if source and not (root / str(source)).is_file():
                    issues.append(Issue("C501", "error", relative, f"依据文件不存在: {source}"))
        ids = FORESHADOW_ID.findall(document.body)
        for item, count in Counter(ids).items():
            if count > 1:
                issues.append(Issue("C502", "warning", relative, f"同一文件重复出现伏笔 ID {item}: {count} 次"))
    return issues


def render_conflict_report(issues: list[Issue]) -> str:
    lines = [
        "# 一致性冲突报告\n\n",
        "## 处理原则\n\n",
        "按事实优先级定位依据；不得自动修改定稿正文、核心设定或已确认大纲。\n\n",
        "## 问题\n\n",
    ]
    lines.extend(f"- [{issue.severity}] {issue.code} `{issue.path}`：{issue.message}\n" for issue in issues)
    return "".join(lines)
```

```python
# tools/check_consistency.py
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.consistency import check_consistency, render_conflict_report


def main() -> int:
    parser = argparse.ArgumentParser(description="检查小说项目中的确定性文件冲突")
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    issues = check_consistency(args.project)
    report = render_conflict_report(issues)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    return 1 if any(issue.severity == "error" for issue in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 运行测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_check_consistency -v
```

Expected: 1 test，`OK`。

---

### Task 6: 只生成建议的记忆压缩工具

**Files:**
- Create: `novel_tools/compaction.py`
- Create: `tools/compact_memory.py`
- Create: `tests/test_compact_memory.py`

- [ ] **Step 1: 写压缩边界失败测试**

```python
# tests/test_compact_memory.py
import tempfile
import unittest
from pathlib import Path

from novel_tools.compaction import build_compaction_report
from tests.helpers import make_minimal_project, write_document


class CompactionTest(unittest.TestCase):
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
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_compact_memory -v
```

Expected: 导入 `novel_tools.compaction` 失败。

- [ ] **Step 3: 实现只读压缩报告**

```python
# novel_tools/compaction.py
from pathlib import Path

from novel_tools.document import parse_document

LIMITS = {"阶段摘要": 800, "卷级摘要": 3000, "全书摘要": 3000}


def build_compaction_report(root: Path) -> str:
    findings: list[str] = []
    memory_root = root / "小说记忆"
    for path in sorted(memory_root.rglob("*.md")) if memory_root.exists() else []:
        try:
            document = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        kind = str(document.metadata.get("类型", ""))
        limit = LIMITS.get(kind)
        if limit and len(document.body) > limit:
            relative = path.relative_to(root).as_posix()
            findings.append(f"- `{relative}`：{kind}正文 {len(document.body)} 字符，超过{kind}建议上限 {limit}。\n")
    if not findings:
        findings.append("- 未发现需要压缩的摘要文件。\n")
    return "# 记忆压缩建议\n\n" + "".join(findings)
```

```python
# tools/compact_memory.py
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.compaction import build_compaction_report


def main() -> int:
    parser = argparse.ArgumentParser(description="生成记忆压缩建议，不修改原文件")
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_compaction_report(args.project)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 运行测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_compact_memory -v
```

Expected: 1 test，`OK`。

---

### Task 7: 章节创建与人工确认门禁

**Files:**
- Create: `novel_tools/lifecycle.py`
- Create: `tools/new_chapter.py`
- Create: `tools/finalize_chapter.py`
- Create: `tests/test_chapter_lifecycle.py`

- [ ] **Step 1: 写章节生命周期失败测试**

```python
# tests/test_chapter_lifecycle.py
import tempfile
import unittest
from pathlib import Path

from novel_tools.lifecycle import create_chapter, finalize_chapter
from tests.helpers import make_minimal_project, write_document


class ChapterLifecycleTest(unittest.TestCase):
    def test_create_chapter_creates_card_draft_and_review_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            paths = create_chapter(root, 1, 1, "雨夜来客")
            self.assertEqual(len(paths), 3)
            self.assertTrue(all(path.is_file() for path in paths))
            with self.assertRaises(FileExistsError):
                create_chapter(root, 1, 1, "重复创建")

    def test_finalize_requires_confirmed_review_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第一卷/第001章-雨夜来客.md"
            review = root / "创作审校/章节审校/第一卷/第001章.md"
            write_document(revision, {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1}, "# 第001章\n正文\n")
            write_document(review, {"类型": "审校报告", "状态": "待确认", "版本": 1, "章节": 1, "结论": "可发布"}, "# 审校\n")
            with self.assertRaisesRegex(ValueError, "人工确认"):
                finalize_chapter(root, revision, review)
            review.write_text(review.read_text(encoding="utf-8").replace("状态: 待确认", "状态: 已确认"), encoding="utf-8")
            final = finalize_chapter(root, revision, review)
            self.assertTrue(final.is_file())
            with self.assertRaises(FileExistsError):
                finalize_chapter(root, revision, review)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_chapter_lifecycle -v
```

Expected: 导入 `novel_tools.lifecycle` 失败。

- [ ] **Step 3: 实现章节状态流转**

```python
# novel_tools/lifecycle.py
import re
from pathlib import Path

from novel_tools.document import Document, parse_document, render_document


def _safe_title(title: str) -> str:
    value = re.sub(r'[\\/:*?"<>|]', "-", title).strip()
    if not value:
        raise ValueError("章节标题不能为空")
    return value


def create_chapter(root: Path, volume: int, chapter: int, title: str) -> list[Path]:
    safe_title = _safe_title(title)
    volume_name = f"第{volume:02d}卷"
    stem = f"第{chapter:03d}章-{safe_title}"
    entries = [
        (
            root / "小说大纲/章节卡" / volume_name / f"{stem}.md",
            Document({"类型": "章节卡", "状态": "待确认", "版本": 1, "章节": chapter, "召回文件": []}, f"# {stem}\n\n## 本章任务\n"),
        ),
        (
            root / "小说章节/草稿" / volume_name / f"{stem}.md",
            Document({"类型": "章节草稿", "状态": "草稿", "版本": 1, "章节": chapter, "依据": []}, f"# {stem}\n\n"),
        ),
        (
            root / "创作审校/章节审校" / volume_name / f"第{chapter:03d}章.md",
            Document({"类型": "审校报告", "状态": "待确认", "版本": 1, "章节": chapter, "结论": "需修改", "依据": []}, f"# 第{chapter:03d}章审校\n\n"),
        ),
    ]
    if any(path.exists() for path, _ in entries):
        raise FileExistsError("章节相关文件已存在")
    for path, document in entries:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_document(document), encoding="utf-8")
    return [path for path, _ in entries]


def finalize_chapter(root: Path, revision: Path, review: Path) -> Path:
    review_document = parse_document(review.read_text(encoding="utf-8"))
    if review_document.metadata.get("状态") != "已确认" or review_document.metadata.get("结论") != "可发布":
        raise ValueError("定稿前必须完成人工确认且审校结论为可发布")
    revision_document = parse_document(revision.read_text(encoding="utf-8"))
    relative = revision.relative_to(root / "小说章节/修订稿")
    final = root / "小说章节/定稿" / relative
    if final.exists():
        raise FileExistsError(f"定稿已存在: {final}")
    metadata = dict(revision_document.metadata)
    metadata["类型"] = "章节定稿"
    metadata["状态"] = "已确认"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text(render_document(Document(metadata, revision_document.body)), encoding="utf-8")
    return final
```

```python
# tools/new_chapter.py
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.lifecycle import create_chapter


def main() -> int:
    parser = argparse.ArgumentParser(description="创建章节卡、草稿和审校文件骨架")
    parser.add_argument("project", type=Path)
    parser.add_argument("volume", type=int)
    parser.add_argument("chapter", type=int)
    parser.add_argument("title")
    args = parser.parse_args()
    root = args.project.resolve()
    for path in create_chapter(root, args.volume, args.chapter, args.title):
        print(path.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

```python
# tools/finalize_chapter.py
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.lifecycle import finalize_chapter


def main() -> int:
    parser = argparse.ArgumentParser(description="通过人工审校门禁后生成章节定稿")
    parser.add_argument("project", type=Path)
    parser.add_argument("revision", type=Path)
    parser.add_argument("review", type=Path)
    args = parser.parse_args()
    root = args.project.resolve()
    final = finalize_chapter(root, args.revision.resolve(), args.review.resolve())
    print(final.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 运行测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_chapter_lifecycle -v
```

Expected: 2 tests，全部 `OK`。

---

### Task 8: 共享协议与六层 Prompt

**Files:**
- Create: `shared/principles.md`
- Create: `shared/file-protocol.md`
- Create: `shared/conflict-protocol.md`
- Create: `shared/prompt-assembly.md`
- Create: `shared/quality-standards.md`
- Modify: `tests/test_skills_and_templates.py`

- [ ] **Step 1: 添加共享协议失败测试**

将以下测试加入 `tests/test_skills_and_templates.py`：

```python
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
        forbidden = ("OpenAI", "Claude", "Gemini", "/Users/", "C:\\\\")
        for path in (ROOT / "shared").glob("*.md"):
            content = path.read_text(encoding="utf-8")
            for term in forbidden:
                self.assertNotIn(term, content)
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.SharedProtocolTest -v
```

Expected: `shared/principles.md` 不存在。

- [ ] **Step 3: 写入共享协议**

`shared/principles.md`：

```markdown
# 通用创作原则

1. 作者拥有核心创意、审美、事实修改和发布决策权。
2. 已确认事实优先于计划和推断；AI 不得擅自补全缺失事实。
3. 每次任务只读取完成目标所需的最小上下文。
4. 新内容先进入草稿、建议或待确认状态。
5. 修改核心设定、已确认大纲和定稿章节必须获得人工确认。
6. 发现高影响冲突时停止生成，输出来源和影响范围。
7. 所有项目引用使用相对路径，所有文本使用 UTF-8。
8. 正文是已发生事实，设定是规则，大纲是计划，记忆是变化和索引。
```

`shared/file-protocol.md`：

```markdown
# 文件协议

## Frontmatter

主要文件必须包含：`类型`、`状态`、`版本`。事实和记忆文件应包含 `依据`。

允许状态：`草稿`、`待确认`、`已确认`、`已失效`、`已归档`。

## 事实优先级

用户本轮明确决定 > 人工确认记录 > 定稿章节 > 核心设定 > 已确认大纲 > 小说记忆 > 未确认草稿 > AI 推断。

## 读写规则

- 所有引用使用小说项目内相对路径。
- 不覆盖核心设定、已确认大纲和定稿章节。
- 新内容默认写入草稿、修订稿、报告或建议文件。
- 定稿章节与大纲冲突时，保留定稿并提出修纲建议。
- 记忆只保存变化、摘要、开放线索和索引，不复制完整正文。
- 失效内容保留原因与替代来源，不直接删除历史依据。
```

`shared/conflict-protocol.md`：

```markdown
# 冲突处理协议

## 类型

- C1 设定冲突：世界规则、力量、地理或历史不一致。
- C2 角色冲突：行为、能力、关系或认知边界不一致。
- C3 时序冲突：时间、年龄、距离、位置或行程矛盾。
- C4 规划冲突：定稿正文偏离已确认大纲。
- C5 记忆冲突：记忆与事实源不一致、重复或失效。

## 自动处理白名单

仅允许修正重复记忆、失效索引、旧状态未归档、格式编号错误，以及与定稿正文冲突的记忆。

## 人工确认

修改核心设定、角色核心动机、主线终点、角色生死、伏笔含义、已确认大纲或定稿章节，必须人工确认。

## 报告格式

- 冲突编号与类型
- 事实 A、来源 A
- 事实 B、来源 B
- 优先依据
- 影响范围
- 建议处理
- 是否需要人工确认
```

`shared/prompt-assembly.md`：

```markdown
# Prompt 组装协议

# P0 通用原则
{{通用原则}}

# P1 当前职责
{{Skill职责与禁止行为}}

# P2 项目约束
{{平台、风格与合规约束}}

# P3 已确认事实
{{本次任务召回内容}}

# P4 当前任务
{{目标、输入、输出路径与格式}}

# P5 输出前自检
{{冲突、遗漏与质量检查表}}

## 组装规则

1. P0、P1 不得被后续层覆盖。
2. P2 只加载当前任务相关的项目约束。
3. P3 不注入全书正文或全部设定。
4. P4 只定义一个主任务，并明确输出路径和格式。
5. P5 在输出前执行；高影响冲突会中止生成。
```

`shared/quality-standards.md`：

```markdown
# 质量标准

## 逻辑与时序
- 因果成立，时间、位置、距离和能力规则一致。

## 角色
- 行为符合目标、动机、底线和认知边界。
- 对话保留角色语言指纹。

## 节奏与情绪
- 本章至少推进剧情、角色或情感之一。
- 信息投放不过量，章末形成有效期待。

## 文笔与可读性
- 使用具体动作和感官，避免空泛总结与整齐重复句式。
- 段落适合移动端阅读。

## 商业与合规
- 检查目标读者期待、平台禁忌、内容红线和争议风险。
- 不以即时刺激破坏长期角色与主线逻辑。
```

- [ ] **Step 4: 运行共享协议测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.SharedProtocolTest -v
```

Expected: 2 tests，全部 `OK`。

---

### Task 9: `1+8` Skill 与专项 Prompt

**Files:**
- Create: `skills/novel-orchestrator/SKILL.md`
- Create: `skills/novel-project-init/SKILL.md`
- Create: `skills/novel-positioning/SKILL.md`
- Create: `skills/novel-setting/SKILL.md`
- Create: `skills/novel-outline/SKILL.md`
- Create: `skills/novel-chapter/SKILL.md`
- Create: `skills/novel-review/SKILL.md`
- Create: `skills/novel-memory/SKILL.md`
- Create: `skills/novel-serial/SKILL.md`
- Create: `skills/*/prompts/*.md`
- Modify: `tests/test_skills_and_templates.py`

- [ ] **Step 1: 添加 Skill 契约失败测试**

```python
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
            self.assertNotIn("C:\\\\", content)
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.SkillContractTest -v
```

Expected: `skills` 目录不存在或 Skill 集合为空。

- [ ] **Step 3: 创建九个 Skill 入口**

`skills/novel-orchestrator/SKILL.md`：

```markdown
---
name: novel-orchestrator
description: 编排网络小说从策划到完结的完整流程。Use when 用户启动、继续、检查或恢复小说创作项目。
---
# Novel Orchestrator
## 触发条件
- 启动、继续、恢复或检查小说创作流程。
## 必须读取
- `shared/principles.md`、`创作状态.md`、`人工确认记录.md`。
## 执行
1. 使用 `prompts/route-workflow.md` 判断阶段和前置条件。
2. 选择唯一下一子 Skill，并列出人工确认点。
## 输出
- 阶段判断、调用顺序、阻塞项和下一步。
## 禁止行为
- 不直接生成正文，不绕过人工确认。
## 完成标准
- 路由与创作状态一致，输入和输出路径明确。
```

`skills/novel-project-init/SKILL.md`：

```markdown
---
name: novel-project-init
description: 初始化可迁移的小说项目目录和基础状态。Use when 用户新建小说、迁移旧稿或修复缺失项目结构。
---
# Novel Project Init
## 触发条件
- 新建或迁移小说项目。
## 必须读取
- `shared/file-protocol.md`、`templates/project/`。
## 执行
1. 使用 `prompts/initialize-project.md` 收集书名、平台、体量和边界。
2. 创建缺失目录与基础文件，已有文件只报告不覆盖。
## 输出
- 标准目录、创作状态、人工确认记录和缺失项。
## 禁止行为
- 不覆盖已有项目内容，不代替作者确定核心创意。
## 完成标准
- 项目通过 `validate_project.py`。
```

`skills/novel-positioning/SKILL.md`：

```markdown
---
name: novel-positioning
description: 形成小说定位、卖点、书名简介和商业风险报告。Use when 用户讨论选题、赛道、受众、差异化或开书方案。
---
# Novel Positioning
## 触发条件
- 选择题材、目标平台、读者或差异化方向。
## 必须读取
- `shared/principles.md`、作者输入、已存在的 `小说设定/作品定位.md`。
## 执行
1. 使用 `prompts/position-work.md` 生成多方案和证据边界。
2. 将选定方案标记待确认。
## 输出
- 定位报告、卖点、书名简介、标签和风险清单。
## 禁止行为
- 不伪造实时榜单、市场数据或平台政策。
## 完成标准
- 卖点可一句话表达，风险和待确认项明确。
```

`skills/novel-setting/SKILL.md`：

```markdown
---
name: novel-setting
description: 设计并校验小说世界观、规则、角色和关系。Use when 用户创建或修改世界设定、力量体系、角色档案或势力。
---
# Novel Setting
## 触发条件
- 设计世界观、角色、力量、地点、势力或历史。
## 必须读取
- 已确认定位、现有设定、`shared/conflict-protocol.md`。
## 执行
1. 使用 `prompts/design-setting.md` 生成设定草稿。
2. 校验代价、限制、因果和角色独立动机。
## 输出
- 设定草稿、自洽检查和待确认决策。
## 禁止行为
- 不修改定稿章节，不把未确认设定写入事实记忆。
## 完成标准
- 设定边界、代价、来源和状态完整。
```

`skills/novel-outline/SKILL.md`：

```markdown
---
name: novel-outline
description: 设计总纲、卷纲、细纲、章节卡和黄金三章。Use when 用户规划剧情、拆章、修纲或检查长线结构。
---
# Novel Outline
## 触发条件
- 创建或调整任意层级大纲。
## 必须读取
- 已确认设定、相关定稿、剧情记忆和线索记忆。
## 执行
1. 使用 `prompts/design-outline.md` 选择目标层级。
2. 检查目标、冲突、情绪、伏笔和衔接。
## 输出
- 对应层级大纲草稿和冲突说明。
## 禁止行为
- 不改写定稿事实，不直接确认重大修纲。
## 完成标准
- 每个计划项有目标、因果、约束和状态。
```

`skills/novel-chapter/SKILL.md`：

```markdown
---
name: novel-chapter
description: 依据已确认章节卡和召回包生成小说章节初稿。Use when 用户要求写新章节、扩写章节或继续正文。
---
# Novel Chapter
## 触发条件
- 生成、续写或扩写章节正文。
## 必须读取
- `shared/principles.md`、风格与禁忌、已确认章节卡、本章召回包。
## 执行
1. 使用 `prompts/draft-chapter.md` 生成初稿。
2. 发现 C1-C4 冲突时停止并报告。
## 输出
- 章节初稿、事实使用清单和待确认项。
## 禁止行为
- 不修改设定、大纲、记忆或定稿章节。
## 完成标准
- 完成本章任务且未违反召回包硬约束。
```

`skills/novel-review/SKILL.md`：

```markdown
---
name: novel-review
description: 审校小说章节并生成修订稿和发布判断。Use when 用户要求审稿、润色、去机械感、检查逻辑或判断能否发布。
---
# Novel Review
## 触发条件
- 审校章节初稿或修订稿。
## 必须读取
- 待审章节、本章召回包、`shared/quality-standards.md`。
## 执行
1. 使用 `prompts/review-chapter.md` 提供证据化问题。
2. 修订稿另存，不覆盖输入文件。
## 输出
- 分级审校报告、修订稿和发布判断。
## 禁止行为
- 不直接覆盖初稿或定稿，不虚构冲突证据。
## 完成标准
- 每个高优问题有位置、影响和修改方案。
```

`skills/novel-memory/SKILL.md`：

```markdown
---
name: novel-memory
description: 构建召回包并维护增量记忆、伏笔、摘要和索引。Use when 写章前召回、定稿后更新记忆或执行阶段压缩。
---
# Novel Memory
## 触发条件
- 写章前召回、定稿后更新、伏笔盘点或摘要压缩。
## 必须读取
- 定稿章节、相关旧记忆、章节卡和 `shared/file-protocol.md`。
## 执行
1. 使用 `prompts/update-memory.md` 提取变化。
2. 只更新相关记忆，保留来源章节。
## 输出
- 召回包、增量建议、摘要和索引更新。
## 禁止行为
- 不复制完整正文，不把计划写成已发生事实。
## 完成标准
- 新事实可追溯，重复和失效状态已处理。
```

`skills/novel-serial/SKILL.md`：

```markdown
---
name: novel-serial
description: 分析连载反馈并执行卷末体检、修纲建议和完结检查。Use when 用户复盘数据、处理读者反馈、结束一卷或准备完结。
---
# Novel Serial
## 触发条件
- 连载复盘、卷末维护、反馈分析或完结收束。
## 必须读取
- 数据记录、读者反馈、卷级摘要、伏笔台账和相关大纲。
## 执行
1. 使用 `prompts/review-serial.md` 区分事实、样本和推断。
2. 只提出修纲建议，重大变化等待人工确认。
## 输出
- 数据分析、卷末体检、修纲建议或完结清单。
## 禁止行为
- 不依据单条反馈改变主线，不自动改已确认大纲。
## 完成标准
- 建议说明证据、影响范围、风险和确认点。
```

- [ ] **Step 4: 为每个 Skill 创建六层 Prompt**

Prompt 文件名固定为：

```text
novel-orchestrator/prompts/route-workflow.md
novel-project-init/prompts/initialize-project.md
novel-positioning/prompts/position-work.md
novel-setting/prompts/design-setting.md
novel-outline/prompts/design-outline.md
novel-chapter/prompts/draft-chapter.md
novel-review/prompts/review-chapter.md
novel-memory/prompts/update-memory.md
novel-serial/prompts/review-serial.md
```

`route-workflow.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
仅判断阶段、门禁和下一子 Skill，不创作正文。
# P2 项目约束
{{创作状态}}{{人工确认记录}}
# P3 已确认事实
{{当前阶段相关文件状态}}
# P4 当前任务
输出阶段、前置缺失、唯一下一 Skill、输入文件、输出文件和人工确认点。
# P5 输出前自检
检查是否跳过召回、章节卡、审校、人工终审或记忆更新。
```

`initialize-project.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
创建可迁移目录和基础文件，不覆盖已有内容。
# P2 项目约束
{{书名}}{{平台}}{{预计体量}}{{作者边界}}
# P3 已确认事实
{{现有目录与文件检查结果}}
# P4 当前任务
输出需创建目录、基础文件内容、保留文件和冲突项。
# P5 输出前自检
检查四类核心目录、相对路径、UTF-8、Frontmatter 和人工确认记录。
```

`position-work.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
生成定位候选，不伪造实时市场事实。
# P2 项目约束
{{目标平台}}{{目标读者}}{{作者优势}}{{内容禁区}}
# P3 已确认事实
{{用户创意}}{{已有作品定位}}
# P4 当前任务
输出三组差异化方案、评分依据、书名简介、标签、风险和推荐。
# P5 输出前自检
区分已知事实与推断；检查一句话卖点、长线空间、同质化和合规风险。
```

`design-setting.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
设计世界和角色草稿，不越过人工确认。
# P2 项目约束
{{作品定位}}{{风格与禁忌}}
# P3 已确认事实
{{现有核心设定}}{{相关角色与规则}}
# P4 当前任务
{{设定类型}}{{目标输出文件}}{{具体设计目标}}
# P5 输出前自检
检查代价、限制、成长空间、因果、角色独立动机、认知边界和 C1-C3 冲突。
```

`design-outline.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
规划尚未发生的剧情，不改写定稿事实。
# P2 项目约束
{{总纲约束}}{{平台节奏}}{{风格边界}}
# P3 已确认事实
{{相关设定}}{{定稿摘要}}{{角色状态}}{{伏笔台账}}
# P4 当前任务
{{大纲层级}}{{目标章节范围}}{{输出模板}}
# P5 输出前自检
检查目标、冲突、因果、情绪、信息投放、伏笔、章末钩子和前后衔接。
```

`draft-chapter.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
只生成章节初稿，不修改事实源。
# P2 项目约束
{{风格与禁忌}}{{平台要求}}
# P3 已确认事实
{{本章召回包}}
# P4 当前任务
{{已确认章节卡}}{{字数要求}}{{输出路径}}
# P5 输出前自检
检查设定、角色认知、时间位置、伏笔操作、段落可读性和章末钩子；冲突时停止正文。
```

`review-chapter.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
提供证据化审校和另存修订稿。
# P2 项目约束
{{quality-standards.md}}{{风格与禁忌}}
# P3 已确认事实
{{本章召回包}}{{待审章节}}
# P4 当前任务
输出问题等级、原文位置、影响、修改方案、修订稿和发布判断。
# P5 输出前自检
逐项检查逻辑、角色认知、时序、节奏、情绪、文笔、商业、合规和移动端可读性。
```

`update-memory.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
只记录定稿产生的变化、摘要、开放线索和索引。
# P2 项目约束
{{file-protocol.md}}{{记忆分类与压缩规则}}
# P3 已确认事实
{{定稿章节}}{{相关旧记忆}}{{章节卡}}
# P4 当前任务
输出各记忆文件的增量变更、来源章节、失效项和索引更新。
# P5 输出前自检
检查来源章节、重复事实、计划事实混入、已失效状态、伏笔生命周期和索引更新。
```

`review-serial.md`：

```markdown
# P0 通用原则
{{shared/principles.md}}
# P1 当前职责
分析连载阶段和卷末状态，只提出建议。
# P2 项目约束
{{作品定位}}{{总纲}}{{平台目标}}
# P3 已确认事实
{{卷级摘要}}{{数据记录}}{{读者反馈}}{{伏笔台账}}
# P4 当前任务
输出趋势、样本限制、问题、影响、修纲建议、人工确认点或完结清单。
# P5 输出前自检
检查是否以单条反馈代替趋势、是否破坏主线、是否遗漏重要伏笔和角色结局。
```

- [ ] **Step 5: 运行 Skill 测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.SkillContractTest -v
```

Expected: 3 tests，全部 `OK`。

---

### Task 10: 跨目录迁移与长篇规模端到端验证

**Files:**
- Create: `tests/test_portability.py`
- Create: `novel_tools/portability.py`

- [ ] **Step 1: 写迁移和非全量扫描失败测试**

```python
# tests/test_portability.py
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
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            path = root / "小说设定/核心设定.md"
            write_document(
                path,
                {"类型": "核心设定", "状态": "已确认", "版本": 1},
                "# 核心设定\n错误引用：/Users/example/novel/file.md\n",
            )
            self.assertIn("X001", {issue.code for issue in validate_portability(root)})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_portability -v
```

Expected: 导入 `novel_tools.portability` 失败。

- [ ] **Step 3: 实现可移植性校验**

```python
# novel_tools/portability.py
import re
from pathlib import Path

from novel_tools.issues import Issue

ABSOLUTE_PATH = re.compile(r"(?<![\w])(?:/[A-Za-z0-9_.-]+/|[A-Za-z]:\\\\)")


def validate_portability(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    for path in sorted(root.rglob("*.md")):
        content = path.read_text(encoding="utf-8")
        if ABSOLUTE_PATH.search(content):
            issues.append(
                Issue(
                    "X001",
                    "error",
                    path.relative_to(root).as_posix(),
                    "文件包含绝对路径引用",
                )
            )
    return issues
```

`validate_portability` 可以扫描项目 Markdown；`build_recall_pack` 仍不得调用 `rglob`、`glob("**/*")` 或遍历 `小说章节/`。

- [ ] **Step 4: 运行迁移测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_portability -v
```

Expected: 3 tests，全部 `OK`。

---

### Task 11: README、完整验证与交付检查

**Files:**
- Create: `README.md`
- Modify: `tests/test_skills_and_templates.py`

- [ ] **Step 1: 写文档覆盖失败测试**

```python
class ReadmeTest(unittest.TestCase):
    def test_readme_contains_required_workflows(self):
        content = (ROOT / "README.md").read_text(encoding="utf-8")
        for heading in ("安装与迁移", "初始化小说", "单章创作", "卷末维护", "普通对话式 AI", "运行测试"):
            self.assertIn(heading, content)
        for command in (
            "python3 tools/validate_project.py",
            "python3 tools/build_recall_pack.py",
            "python3 -m unittest discover -s tests -v",
        ):
            self.assertIn(command, content)
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.ReadmeTest -v
```

Expected: `README.md` 不存在。

- [ ] **Step 3: 编写 README**

````markdown
# 可迁移网络小说全流程 Skill 工具包

以 Markdown Skill、Prompt 和小说项目文件为核心的长篇网络小说创作工作流。工具包不依赖数据库、向量服务、云存储或特定 AI 供应商。

## 能力结构

`novel-orchestrator` 负责路由，八个子 Skill 分别负责项目初始化、定位、设定、大纲、章节、审校、记忆和连载维护。

## 安装与迁移

前提：Python 3.11+，文件系统使用 UTF-8。macOS、Linux 和 Windows 均使用项目内相对路径。

1. 复制整个工具包到任意工作目录。
2. 复制整个小说文件夹，不要只复制章节。
3. 在新路径执行：

```bash
python3 tools/validate_project.py "小说文件夹"
```

工具不会连接外部服务。迁移前建议对小说文件夹做完整备份。

## 在不同 AI 工具中使用

- 支持 Skill：复制 `skills/`、`shared/` 和 `templates/`。
- 支持自定义指令：加载目标 `SKILL.md` 及其 Prompt。
- 普通对话式 AI：按 P0-P5 顺序粘贴 Prompt 和相关文件。
- Agent/API：读取 Markdown，自行组装消息；不得改变事实优先级。

## 初始化小说

使用 `novel-project-init` 创建设定、大纲、章节和记忆四类核心目录，再由作者确认 `创作状态.md` 和 `人工确认记录.md`。已有文件只报告，不覆盖。

创建首章文件骨架：

```bash
python3 tools/new_chapter.py "小说文件夹" 1 1 "雨夜来客"
```

## 单章创作

1. 人工确认章节卡。
2. 构建召回包：

```bash
python3 tools/build_recall_pack.py "小说文件夹" \
  "小说文件夹/小说大纲/章节卡/第01卷/第001章-雨夜来客.md" \
  --output "小说文件夹/小说记忆/00_当前上下文/本章召回包.md"
```

3. 使用 `novel-chapter` 生成初稿。
4. 使用 `novel-review` 生成审校报告和修订稿。
5. 人工把审校状态改为 `已确认`，结论改为 `可发布`。
6. 生成定稿：

```bash
python3 tools/finalize_chapter.py "小说文件夹" \
  "小说文件夹/小说章节/修订稿/第01卷/第001章-雨夜来客.md" \
  "小说文件夹/创作审校/章节审校/第01卷/第001章.md"
```

7. 使用 `novel-memory` 提取增量记忆并更新索引。

## 卷末维护

使用 `novel-serial` 完成卷末体检，再运行：

```bash
python3 tools/compact_memory.py "小说文件夹" \
  --output "小说文件夹/创作审校/卷末体检/记忆压缩建议.md"
python3 tools/check_consistency.py "小说文件夹" \
  --output "小说文件夹/创作审校/冲突报告/卷末一致性.md"
```

压缩工具只生成建议，不修改原记忆。大纲调整必须经过人工确认。

## 工具边界

| 命令 | 写入行为 |
|---|---|
| `validate_project.py` | 只读 |
| `build_recall_pack.py` | 仅在指定 `--output` 写召回包 |
| `compact_memory.py` | 仅在指定 `--output` 写建议 |
| `check_consistency.py` | 仅在指定 `--output` 写报告 |
| `new_chapter.py` | 只创建不存在的章节骨架 |
| `finalize_chapter.py` | 通过人工门禁后创建不存在的定稿 |

## 人工确认门禁

核心设定、已确认大纲、定稿章节、角色生死、伏笔含义和主线终点不得自动修改。工具不会覆盖已有定稿。

## 运行测试

全量测试：

```bash
python3 -m unittest discover -s tests -v
```

单项测试：

```bash
python3 -m unittest tests.test_build_recall_pack -v
```
````

- [ ] **Step 4: 运行 README 测试并确认 GREEN**

Run:

```bash
python3 -m unittest tests.test_skills_and_templates.ReadmeTest -v
```

Expected: 1 test，`OK`。

- [ ] **Step 5: 运行完整测试套件**

Run:

```bash
python3 -m unittest discover -s tests -v
```

Expected: 所有测试 `OK`，无错误和失败。

- [ ] **Step 6: 执行语法和 CLI 冒烟验证**

Run:

```bash
python3 -m compileall -q novel_tools tools tests
python3 tools/validate_project.py tests
python3 tools/compact_memory.py tests
```

Expected:

- `compileall` 退出码为 0。
- 对 `tests` 执行项目校验时输出缺失项目结构错误并返回 1。
- 压缩工具输出“未发现需要压缩的摘要文件”并返回 0。

- [ ] **Step 7: 对照设计文档执行最终验收**

逐项核对：

- `skills/` 中恰好存在 9 个 Skill。
- 每个 `SKILL.md` 不超过 100 行且描述包含触发条件。
- 每个 Skill 至少有一个包含 P0-P5 的 Prompt。
- `templates/` 中 10 个核心模板全部可解析。
- 六个工具均只依赖 Python 标准库。
- 召回工具不遍历章节树。
- 压缩工具不修改原文件。
- 定稿工具拒绝未人工确认的审校报告和已有定稿。
- 项目复制到新绝对路径后验证通过。
- README 覆盖迁移、初始化、单章创作和卷末维护。

---

## 2. 推荐执行顺序

```text
Task 1 文档协议
→ Task 2 项目校验
→ Task 3 内容模板
→ Task 4 召回包
→ Task 5 一致性检查
→ Task 6 记忆压缩建议
→ Task 7 章节生命周期
→ Task 8 共享协议
→ Task 9 九个 Skill
→ Task 10 迁移与规模测试
→ Task 11 文档与完整验收
```

Task 4、5、6 在 Task 1、2 完成后可并行；Task 8、9 在 Task 3 完成后可并行。Task 10 和 Task 11 必须在其余任务完成后执行。

## 3. 完成定义

只有同时满足以下条件才可声明实现完成：

1. 完整测试套件通过。
2. 语法编译检查通过。
3. 九个 Skill 和十个核心模板通过结构检查。
4. 六个工具符合只读或受控写入边界。
5. 端到端迁移测试证明不存在绝对路径依赖。
6. 人工确认门禁能够阻止未审校章节定稿。
7. README 中的命令与实际 CLI 一致。
