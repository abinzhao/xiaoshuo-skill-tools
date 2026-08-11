from pathlib import Path

from novel_tools.document import Document, parse_document, render_document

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
    return render_document(
        Document(
            {"类型": "记忆压缩建议", "状态": "待确认", "版本": 1, "依据": []},
            "# 记忆压缩建议\n\n" + "".join(findings),
        )
    )
