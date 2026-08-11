#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.consistency import check_consistency, render_conflict_report


def validate_output(project: Path, output: Path) -> None:
    try:
        relative = output.resolve().relative_to(project.resolve())
    except ValueError as error:
        raise ValueError("--output 必须位于项目内的 创作审校/冲突报告/") from error
    if relative.parts[:2] != ("创作审校", "冲突报告"):
        raise ValueError("--output 必须位于项目内的 创作审校/冲突报告/")


def main() -> int:
    parser = argparse.ArgumentParser(description="检查小说项目中的确定性文件冲突")
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        try:
            validate_output(args.project, args.output)
        except ValueError as error:
            parser.error(str(error))
    issues = check_consistency(args.project)
    report = render_conflict_report(issues)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    return 1 if any(issue.severity == "error" for issue in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
