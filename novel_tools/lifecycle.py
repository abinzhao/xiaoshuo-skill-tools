import os
import re
import tempfile
from pathlib import Path

from novel_tools.document import Document, parse_document, render_document


def _atomic_write_text(path: Path, content: str) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
            temporary.flush()
            os.fsync(temporary.fileno())
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"目标路径已存在: {path}")
        os.link(temporary_path, path)
        temporary_path.unlink()
        temporary_path = None
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def _safe_title(title: str) -> str:
    value = re.sub(r'[\\/:*?"<>|]', "-", title).strip()
    if not value:
        raise ValueError("章节标题不能为空")
    return value


def create_chapter(root: Path, volume: int, chapter: int, title: str, dry_run: bool = False) -> list[Path]:
    safe_title = _safe_title(title)
    volume_name = f"第{volume:02d}卷"
    stem = f"第{chapter:03d}章-{safe_title}"
    entries = [
        (
            root / "小说大纲/章节卡" / volume_name / f"{stem}.md",
            Document(
                {"类型": "章节卡", "状态": "待确认", "版本": 1, "章节": chapter, "召回文件": []},
                f"# {stem}\n\n## 本章任务\n",
            ),
        ),
        (
            root / "小说章节/草稿" / volume_name / f"{stem}.md",
            Document(
                {"类型": "章节草稿", "状态": "草稿", "版本": 1, "章节": chapter, "依据": []},
                f"# {stem}\n\n",
            ),
        ),
        (
            root / "创作审校/章节审校" / volume_name / f"第{chapter:03d}章.md",
            Document(
                {
                    "类型": "审校报告",
                    "状态": "待确认",
                    "版本": 1,
                    "章节": chapter,
                    "结论": "需修改",
                    "依据": [],
                },
                f"# 第{chapter:03d}章审校\n\n",
            ),
        ),
    ]
    if any(path.exists() or path.is_symlink() for path, _ in entries):
        raise FileExistsError("章节相关文件已存在")
    if not dry_run:
        committed_paths = []
        try:
            for path, document in entries:
                path.parent.mkdir(parents=True, exist_ok=True)
                _atomic_write_text(path, render_document(document))
                committed_paths.append(path)
        except Exception:
            for path in reversed(committed_paths):
                path.unlink(missing_ok=True)
            raise
    return [path for path, _ in entries]


def _path_chapter(path: Path) -> int:
    match = re.match(r"^第(\d+)章(?:-|$)", path.stem)
    if not match:
        raise ValueError(f"文件名缺少章节编号: {path}")
    return int(match.group(1))


def finalize_chapter(root: Path, revision: Path, review: Path, dry_run: bool = False) -> Path:
    revision_root = (root / "小说章节/修订稿").resolve()
    review_root = (root / "创作审校/章节审校").resolve()
    try:
        revision_relative = revision.resolve().relative_to(revision_root)
    except ValueError as error:
        raise ValueError("修订稿必须位于小说章节/修订稿内") from error
    try:
        review_relative = review.resolve().relative_to(review_root)
    except ValueError as error:
        raise ValueError("审校报告必须位于创作审校/章节审校内") from error
    if revision_relative.parent != review_relative.parent:
        raise ValueError("修订稿与审校报告的卷级相对父目录必须一致")

    revision_document = parse_document(revision.read_text(encoding="utf-8"))
    review_document = parse_document(review.read_text(encoding="utf-8"))
    if revision_document.metadata.get("类型") != "章节修订稿":
        raise ValueError("修订稿类型必须为章节修订稿")
    if review_document.metadata.get("类型") != "审校报告":
        raise ValueError("审校类型必须为审校报告")

    revision_chapter = revision_document.metadata.get("章节")
    review_chapter = review_document.metadata.get("章节")
    if not isinstance(revision_chapter, int) or not isinstance(review_chapter, int):
        raise ValueError("修订稿与审校报告必须包含整数章节 metadata")
    if revision_chapter != review_chapter:
        raise ValueError("修订稿与审校报告的章节 metadata 必须一致")
    if _path_chapter(revision) != revision_chapter or _path_chapter(review) != review_chapter:
        raise ValueError("路径章节编号必须与章节 metadata 一致")

    if review_document.metadata.get("状态") != "已确认" or review_document.metadata.get("结论") != "可发布":
        raise ValueError("定稿前必须完成人工确认且审校结论为可发布")
    final = root / "小说章节/定稿" / revision_relative
    if final.exists() or final.is_symlink():
        raise FileExistsError(f"定稿已存在: {final}")
    metadata = dict(revision_document.metadata)
    metadata["类型"] = "章节定稿"
    metadata["状态"] = "已确认"
    if not dry_run:
        final.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write_text(final, render_document(Document(metadata, revision_document.body)))
    return final
