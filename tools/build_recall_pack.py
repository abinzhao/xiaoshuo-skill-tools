#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.recall import build_recall_pack


OUTPUT_PATH = Path("小说记忆/00_当前上下文/本章召回包.md")


def main() -> int:
    parser = argparse.ArgumentParser(description="从章节卡显式引用构建本章召回包")
    parser.add_argument("project", type=Path)
    parser.add_argument("chapter_card", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        expected_output = args.project.resolve() / OUTPUT_PATH
        if args.output.resolve() != expected_output:
            parser.error(f"输出路径只能是项目内 {OUTPUT_PATH}")
    content = build_recall_pack(args.project, args.chapter_card)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
