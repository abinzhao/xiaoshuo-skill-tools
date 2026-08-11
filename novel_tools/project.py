from pathlib import Path

from novel_tools.document import parse_document
from novel_tools.issues import Issue
from novel_tools.portability import validate_portability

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
    root_resolved = root.resolve()
    for name in REQUIRED_DIRECTORIES:
        if not (root / name).is_dir():
            issues.append(Issue("P001", "error", name, f"缺少核心目录: {name}"))
    for name in REQUIRED_FILES:
        if not (root / name).is_file():
            issues.append(Issue("P002", "error", name, f"缺少核心文件: {name}"))

    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() and root_resolved not in path.resolve().parents:
            issues.append(Issue("P003", "error", relative, "符号链接指向项目外"))
            continue
        try:
            document = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            issues.append(Issue("D001", "error", relative, str(exc)))
            continue
        for key in ("类型", "状态", "版本"):
            if key not in document.metadata:
                issues.append(Issue("D002", "error", relative, f"缺少字段: {key}"))
        status = document.metadata.get("状态")
        if status is not None and status not in ALLOWED_STATUSES:
            issues.append(Issue("D003", "error", relative, f"非法状态: {status}"))
    issues.extend(validate_portability(root))
    return issues
