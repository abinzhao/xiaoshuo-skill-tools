import re
from collections import Counter
from pathlib import Path, PureWindowsPath

from novel_tools.document import Document, parse_document, render_document
from novel_tools.issues import Issue

FORESHADOW_ID = re.compile(r"\bF\d{3,}\b")
CHAPTER_NUMBER = re.compile(r"^第(\d+)章(?:-|$)")


def _is_inside(root: Path, path: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _fact_conflict_code(kind: object) -> str:
    value = str(kind)
    if "角色" in value:
        return "C201"
    if "时序" in value or "时间线" in value:
        return "C301"
    if any(name in value for name in ("大纲", "总纲", "卷纲", "细纲", "章节卡", "定稿")):
        return "C401"
    if any(name in value for name in ("设定", "地点", "势力")):
        return "C101"
    return "C501"


def check_consistency(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    root_resolved = root.resolve()
    locations: dict[tuple[str, str], tuple[str, str]] = {}
    facts: dict[str, tuple[str, str]] = {}
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root).as_posix()
        try:
            document = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        sources = document.metadata.get("依据", [])
        if isinstance(sources, list):
            for source in sources:
                source_text = str(source)
                if not source_text:
                    continue
                if Path(source_text).is_absolute() or PureWindowsPath(source_text).is_absolute():
                    issues.append(Issue("C501", "error", relative, f"依据不得使用绝对路径: {source}"))
                    continue
                source_path = (root / source_text).resolve()
                if not _is_inside(root_resolved, source_path):
                    issues.append(Issue("C501", "error", relative, f"依据指向项目外: {source}"))
                    continue
                if not source_path.is_file():
                    issues.append(Issue("C501", "error", relative, f"依据文件不存在: {source}"))

        chapter = document.metadata.get("章节")
        chapter_match = CHAPTER_NUMBER.match(path.stem)
        if chapter_match and isinstance(chapter, int):
            filename_chapter = int(chapter_match.group(1))
            if filename_chapter != chapter:
                issues.append(
                    Issue(
                        "C501",
                        "error",
                        relative,
                        f"文件名章节编号 {filename_chapter} 与 metadata 章节 {chapter} 不一致",
                    )
                )

        character = document.metadata.get("角色")
        time = document.metadata.get("时间")
        location = document.metadata.get("位置")
        if document.metadata.get("状态") == "已确认" and character and time and location:
            location_key = (str(character), str(time))
            previous_location = locations.get(location_key)
            if previous_location and previous_location[0] != str(location):
                issues.append(
                    Issue(
                        "C301",
                        "error",
                        relative,
                        f"角色 {character} 在 {time} 出现不同位置: "
                        f"{previous_location[0]} ({previous_location[1]}) / {location} ({relative})",
                    )
                )
            else:
                locations[location_key] = (str(location), relative)

        if document.metadata.get("状态") == "已确认":
            fact_id = document.metadata.get("事实ID")
            fact_value = document.metadata.get("事实值")
            if fact_id and fact_value is not None:
                fact_key = str(fact_id)
                previous_fact = facts.get(fact_key)
                if previous_fact and previous_fact[0] != str(fact_value):
                    issues.append(
                        Issue(
                            _fact_conflict_code(document.metadata.get("类型", "")),
                            "error",
                            relative,
                            f"事实 {fact_key} 存在不同值: "
                            f"{previous_fact[0]} ({previous_fact[1]}) / {fact_value} ({relative})",
                        )
                    )
                else:
                    facts[fact_key] = (str(fact_value), relative)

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
    return render_document(
        Document(
            {"类型": "冲突报告", "状态": "待确认", "版本": 1, "依据": []},
            "".join(lines),
        )
    )
