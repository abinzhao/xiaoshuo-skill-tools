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
