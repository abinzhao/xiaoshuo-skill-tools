import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from novel_tools.lifecycle import create_chapter, finalize_chapter
from tests.helpers import make_minimal_project, write_document


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class ChapterLifecycleTest(unittest.TestCase):
    def test_create_chapter_creates_card_draft_and_review_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            paths = create_chapter(root, 1, 1, "雨夜来客")
            self.assertEqual(len(paths), 3)
            self.assertTrue(all(path.is_file() for path in paths))
            with self.assertRaises(FileExistsError):
                create_chapter(root, 1, 1, "重复创建")

    def test_create_chapter_refuses_dangling_symlink_at_each_target_and_preserves_it(self):
        for target_index in range(3):
            with self.subTest(target_index=target_index), tempfile.TemporaryDirectory() as directory:
                root = make_minimal_project(Path(directory))
                targets = create_chapter(root, 1, 1, "雨夜来客", dry_run=True)
                target = targets[target_index]
                target.parent.mkdir(parents=True, exist_ok=True)
                link_destination = Path("missing-target.md")
                target.symlink_to(link_destination)

                with self.assertRaises(FileExistsError):
                    create_chapter(root, 1, 1, "雨夜来客")

                self.assertTrue(target.is_symlink())
                self.assertEqual(target.readlink(), link_destination)

    def test_create_chapter_rolls_back_when_second_commit_fails_and_can_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            real_link = __import__("os").link
            commit_count = 0

            def fail_second_commit(source, destination):
                nonlocal commit_count
                commit_count += 1
                if commit_count == 2:
                    raise OSError("injected commit failure")
                real_link(source, destination)

            with patch("os.link", side_effect=fail_second_commit):
                with self.assertRaisesRegex(OSError, "injected commit failure"):
                    create_chapter(root, 1, 1, "雨夜来客")

            expected_paths = create_chapter(root, 1, 1, "雨夜来客", dry_run=True)
            self.assertTrue(all(not path.exists() for path in expected_paths))
            self.assertFalse(any(path.name.startswith(".") for path in root.rglob("*") if path.is_file()))

            retried_paths = create_chapter(root, 1, 1, "雨夜来客")
            self.assertTrue(all(path.is_file() for path in retried_paths))

    def test_finalize_requires_confirmed_review_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第一卷/第001章-雨夜来客.md"
            review = root / "创作审校/章节审校/第一卷/第001章.md"
            write_document(
                revision,
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "# 第001章\n正文\n",
            )
            write_document(
                review,
                {"类型": "审校报告", "状态": "待确认", "版本": 1, "章节": 1, "结论": "可发布"},
                "# 审校\n",
            )
            with self.assertRaisesRegex(ValueError, "人工确认"):
                finalize_chapter(root, revision, review)
            review.write_text(
                review.read_text(encoding="utf-8").replace("状态: 待确认", "状态: 已确认"),
                encoding="utf-8",
            )
            final = finalize_chapter(root, revision, review)
            self.assertTrue(final.is_file())
            with self.assertRaises(FileExistsError):
                finalize_chapter(root, revision, review)

    def test_finalize_refuses_dangling_symlink_at_final_target_and_preserves_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第一卷/第001章-雨夜来客.md"
            review = root / "创作审校/章节审校/第一卷/第001章.md"
            write_document(
                revision,
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "# 第001章\n正文\n",
            )
            write_document(
                review,
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
                "# 审校\n",
            )
            final = root / "小说章节/定稿/第一卷/第001章-雨夜来客.md"
            final.parent.mkdir(parents=True, exist_ok=True)
            link_destination = Path("missing-final.md")
            final.symlink_to(link_destination)

            with self.assertRaises(FileExistsError):
                finalize_chapter(root, revision, review)

            self.assertTrue(final.is_symlink())
            self.assertEqual(final.readlink(), link_destination)

    def test_finalize_removes_failed_commit_and_can_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第一卷/第001章-雨夜来客.md"
            review = root / "创作审校/章节审校/第一卷/第001章.md"
            write_document(
                revision,
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "# 第001章\n正文\n",
            )
            write_document(
                review,
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
                "# 审校\n",
            )

            with patch("os.link", side_effect=OSError("injected commit failure")):
                with self.assertRaisesRegex(OSError, "injected commit failure"):
                    finalize_chapter(root, revision, review)

            final = finalize_chapter(root, revision, review, dry_run=True)
            self.assertFalse(final.exists())
            self.assertFalse(any(path.name.startswith(".") for path in final.parent.glob("*")))

            retried_final = finalize_chapter(root, revision, review)
            self.assertTrue(retried_final.is_file())

    def test_finalize_rejects_wrong_document_types_or_chapter_mismatches(self):
        cases = [
            (
                "修订稿类型错误",
                "小说章节/修订稿/第一卷/第001章-雨夜来客.md",
                {"类型": "章节草稿", "状态": "待确认", "版本": 1, "章节": 1},
                "创作审校/章节审校/第一卷/第001章.md",
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
            ),
            (
                "审校类型错误",
                "小说章节/修订稿/第一卷/第001章-雨夜来客.md",
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "创作审校/章节审校/第一卷/第001章.md",
                {"类型": "冲突报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
            ),
            (
                "metadata 章节不一致",
                "小说章节/修订稿/第一卷/第001章-雨夜来客.md",
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "创作审校/章节审校/第一卷/第002章.md",
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 2, "结论": "可发布"},
            ),
            (
                "修订稿路径章节错误",
                "小说章节/修订稿/第一卷/第002章-雨夜来客.md",
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "创作审校/章节审校/第一卷/第001章.md",
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
            ),
            (
                "审校路径章节错误",
                "小说章节/修订稿/第一卷/第001章-雨夜来客.md",
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "创作审校/章节审校/第一卷/第002章.md",
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
            ),
        ]
        for name, revision_path, revision_metadata, review_path, review_metadata in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = make_minimal_project(Path(directory))
                revision = root / revision_path
                review = root / review_path
                write_document(revision, revision_metadata, "# 第001章\n正文\n")
                write_document(review, review_metadata, "# 审校\n")

                with self.assertRaises(ValueError):
                    finalize_chapter(root, revision, review)

                self.assertFalse(any((root / "小说章节/定稿").rglob("*.md")))

    def test_finalize_rejects_review_from_a_different_volume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第二卷/第001章-雨夜来客.md"
            review = root / "创作审校/章节审校/第一卷/第001章.md"
            write_document(
                revision,
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "# 第001章\n正文\n",
            )
            write_document(
                review,
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
                "# 审校\n",
            )

            with self.assertRaises(ValueError):
                finalize_chapter(root, revision, review)

            self.assertFalse(any((root / "小说章节/定稿").rglob("*.md")))

    def test_finalize_rejects_review_outside_project(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as external_directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第一卷/第001章-雨夜来客.md"
            review = Path(external_directory) / "第一卷/第001章.md"
            write_document(
                revision,
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "# 第001章\n正文\n",
            )
            write_document(
                review,
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
                "# 审校\n",
            )

            with self.assertRaises(ValueError):
                finalize_chapter(root, revision, review)

            self.assertFalse(any((root / "小说章节/定稿").rglob("*.md")))

    def test_new_chapter_cli_dry_run_does_not_write_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            result = subprocess.run(
                [
                    sys.executable,
                    str(REPOSITORY_ROOT / "tools/new_chapter.py"),
                    str(root),
                    "1",
                    "1",
                    "雨夜来客",
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(any((root / "小说大纲/章节卡").rglob("*.md")))
            self.assertFalse(any((root / "小说章节/草稿").rglob("*.md")))
            self.assertFalse(any((root / "创作审校/章节审校").rglob("*.md")))

    def test_finalize_chapter_cli_dry_run_does_not_write_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_minimal_project(Path(directory))
            revision = root / "小说章节/修订稿/第一卷/第001章-雨夜来客.md"
            review = root / "创作审校/章节审校/第一卷/第001章.md"
            write_document(
                revision,
                {"类型": "章节修订稿", "状态": "待确认", "版本": 1, "章节": 1},
                "# 第001章\n正文\n",
            )
            write_document(
                review,
                {"类型": "审校报告", "状态": "已确认", "版本": 1, "章节": 1, "结论": "可发布"},
                "# 审校\n",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(REPOSITORY_ROOT / "tools/finalize_chapter.py"),
                    str(root),
                    str(revision),
                    str(review),
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(any((root / "小说章节/定稿").rglob("*.md")))


if __name__ == "__main__":
    unittest.main()
