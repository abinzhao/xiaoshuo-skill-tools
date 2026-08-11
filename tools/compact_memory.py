#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.compaction import build_compaction_report


def validate_output(project: Path, output: Path) -> None:
    try:
        relative = output.resolve().relative_to(project.resolve())
    except ValueError as error:
        raise ValueError("--output 必须位于项目内的 创作审校/卷末体检/") from error
    if relative.parts[:2] != ("创作审校", "卷末体检"):
        raise ValueError("--output 必须位于项目内的 创作审校/卷末体检/")


def main() -> int:
    parser = argparse.ArgumentParser(description="生成记忆压缩建议，不修改原文件")
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        try:
            validate_output(args.project, args.output)
        except ValueError as error:
            parser.error(str(error))
    report = build_compaction_report(args.project)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
