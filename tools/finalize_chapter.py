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
    parser.add_argument("--dry-run", action="store_true", help="仅显示定稿路径，不写入磁盘")
    args = parser.parse_args()
    root = args.project.resolve()
    final = finalize_chapter(root, args.revision.resolve(), args.review.resolve(), dry_run=args.dry_run)
    print(final.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
