import re
from pathlib import Path

from novel_tools.issues import Issue

ABSOLUTE_PATH = re.compile(
    r"(?<![\w:/.])(?:"
    r"/(?=[^\s/\\])"
    r"|[A-Za-z]:[\\/]"
    r"|\\\\(?=[^\\/\s]+[\\/])"
    r")"
)


def validate_portability(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    root_resolved = root.resolve()
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() and root_resolved not in path.resolve().parents:
            issues.append(Issue("X002", "error", relative, "符号链接指向项目外"))
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as exc:
            issues.append(Issue("X002", "error", relative, str(exc)))
            continue
        if ABSOLUTE_PATH.search(content):
            issues.append(
                Issue(
                    "X001",
                    "error",
                    relative,
                    "文件包含绝对路径引用",
                )
            )
    return issues
