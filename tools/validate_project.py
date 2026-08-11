#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novel_tools.project import validate_project


def main() -> int:
    parser = argparse.ArgumentParser(description="校验小说项目结构和 Markdown 协议")
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    issues = validate_project(args.project.resolve())
    for issue in issues:
        print(f"{issue.severity.upper()} {issue.code} {issue.path}: {issue.message}")
    return 1 if any(issue.severity == "error" for issue in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
