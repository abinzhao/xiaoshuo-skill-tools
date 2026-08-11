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
    parser.add_argument("--dry-run", action="store_true", help="仅显示将创建的文件，不写入磁盘")
    args = parser.parse_args()
    root = args.project.resolve()
    for path in create_chapter(root, args.volume, args.chapter, args.title, dry_run=args.dry_run):
        print(path.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
