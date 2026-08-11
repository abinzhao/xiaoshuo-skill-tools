from pathlib import Path

from novel_tools.document import Document, parse_document, render_document


def _ensure_inside(root: Path, candidate: Path, message: str) -> Path:
    root = root.resolve()
    candidate = candidate.resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError(message)
    return candidate


def _resolve_inside(root: Path, reference: str) -> Path:
    return _ensure_inside(root, root / reference, f"引用指向项目外部: {reference}")


def build_recall_pack(root: Path, chapter_card: Path) -> str:
    chapter_card = _ensure_inside(
        root,
        chapter_card,
        f"章节卡指向项目外部: {chapter_card}",
    )
    card = parse_document(chapter_card.read_text(encoding="utf-8"))
    if card.metadata.get("类型") != "章节卡":
        raise ValueError("章节卡类型必须是章节卡")
    if card.metadata.get("状态") != "已确认":
        raise ValueError("章节卡状态必须是已确认")
    references = card.metadata.get("召回文件", [])
    if not isinstance(references, list):
        raise ValueError("召回文件必须是列表")

    chapter_reference = chapter_card.relative_to(root.resolve()).as_posix()
    sources = [chapter_reference]
    sections = ["# 本章召回包\n", "## 已确认章节卡\n", card.body]
    for reference in references:
        path = _resolve_inside(root, str(reference))
        if not path.is_file():
            raise FileNotFoundError(f"召回文件不存在: {reference}")
        document = parse_document(path.read_text(encoding="utf-8"))
        if document.metadata.get("状态") != "已确认":
            raise ValueError(f"召回文件状态必须是已确认: {reference}")
        sources.append(str(reference))
        sections.extend([f"\n## 来源：{reference}\n", document.body])
    return render_document(
        Document(
            {"类型": "本章召回包", "状态": "已确认", "版本": 1, "依据": sources},
            "".join(sections),
        )
    )
