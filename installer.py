#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence


REPOSITORY = "abinzhao/xiaoshuo-skill-tools"
MARKER_NAME = ".novel-skill-tools.json"
PACKAGE_VERSION = 1
SUPPORTED_TOOLS = ("claude", "codex", "trae", "opencode")
COMMON_DIRECTORIES = ("shared", "templates", "tools", "novel_tools")


class InstallerError(RuntimeError):
    pass


@dataclass(frozen=True)
class Destination:
    tools: tuple[str, ...]
    path: Path

    @property
    def label(self) -> str:
        return "+".join(self.tools)


def _absolute(path: Path) -> Path:
    return Path(os.path.abspath(path.expanduser()))


def _expand_tools(tools: Sequence[str]) -> tuple[str, ...]:
    if not tools or "all" in tools:
        return SUPPORTED_TOOLS
    return tuple(dict.fromkeys(tools))


def resolve_destinations(
    tools: Sequence[str],
    scope: str,
    home: Path,
    project_dir: Path,
    custom_targets: Sequence[Path] = (),
) -> list[Destination]:
    selected = _expand_tools(tools)
    base = _absolute(home if scope == "user" else project_dir)
    suffixes = {
        "user": {
            "claude": Path(".claude/skills"),
            "codex": Path(".agents/skills"),
            "trae": Path(".trae/skills"),
            "opencode": Path(".config/opencode/skills"),
        },
        "project": {
            "claude": Path(".claude/skills"),
            "codex": Path(".agents/skills"),
            "trae": Path(".trae/skills"),
            "opencode": Path(".opencode/skills"),
        },
    }

    destinations: list[Destination] = []
    shared_agent_path = "codex" in selected and "opencode" in selected
    for tool in selected:
        if tool == "opencode" and shared_agent_path:
            continue
        labels = (tool,)
        if tool == "codex" and shared_agent_path:
            labels = ("codex", "opencode")
        destinations.append(Destination(labels, base / suffixes[scope][tool]))

    for target in custom_targets:
        destinations.append(Destination(("custom",), _absolute(target)))

    deduplicated: dict[Path, Destination] = {}
    for destination in destinations:
        existing = deduplicated.get(destination.path)
        if existing:
            labels = tuple(dict.fromkeys(existing.tools + destination.tools))
            deduplicated[destination.path] = Destination(labels, destination.path)
        else:
            deduplicated[destination.path] = destination
    return list(deduplicated.values())


def _source_root() -> Path:
    root = Path(__file__).resolve().parent
    required = (root / "skills", *(root / name for name in COMMON_DIRECTORIES))
    missing = [str(path) for path in required if not path.is_dir()]
    if missing:
        raise InstallerError(f"source package is incomplete: {', '.join(missing)}")
    return root


def _skill_names(source_root: Path) -> list[str]:
    return sorted(
        path.name
        for path in (source_root / "skills").iterdir()
        if path.is_dir() and (path / "SKILL.md").is_file()
    )


def _lexists(path: Path) -> bool:
    return os.path.lexists(path)


def _read_marker(target: Path) -> dict[str, object] | None:
    if target.is_symlink() or not target.is_dir():
        return None
    marker = target / MARKER_NAME
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, UnicodeError, json.JSONDecodeError):
        return None
    return data if data.get("repository") == REPOSITORY else None


def _is_managed(target: Path) -> bool:
    return _read_marker(target) is not None


def _copy_ignore(_directory: str, names: list[str]) -> set[str]:
    return {
        name
        for name in names
        if name == "__pycache__" or name == ".DS_Store" or name.endswith((".pyc", ".pyo"))
    }


def _build_bundle(source_root: Path, skill_name: str, destination_root: Path) -> Path:
    staging = Path(
        tempfile.mkdtemp(prefix=f".{skill_name}.staging-", dir=str(destination_root))
    )
    try:
        shutil.copytree(
            source_root / "skills" / skill_name,
            staging,
            dirs_exist_ok=True,
            copy_function=shutil.copy2,
            ignore=_copy_ignore,
        )
        for name in COMMON_DIRECTORIES:
            shutil.copytree(
                source_root / name,
                staging / name,
                copy_function=shutil.copy2,
                ignore=_copy_ignore,
            )
        marker = {
            "repository": REPOSITORY,
            "package_version": PACKAGE_VERSION,
            "skill": skill_name,
            "installed_at": datetime.now(timezone.utc).isoformat(),
        }
        (staging / MARKER_NAME).write_text(
            json.dumps(marker, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return staging
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _backup_path(target: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    candidate = target.with_name(f"{target.name}.backup-{timestamp}")
    counter = 1
    while _lexists(candidate):
        candidate = target.with_name(f"{target.name}.backup-{timestamp}-{counter}")
        counter += 1
    return candidate


def _preflight_install(
    destinations: Iterable[Destination],
    skill_names: Iterable[str],
    force: bool,
) -> None:
    conflicts = []
    for destination in destinations:
        for skill_name in skill_names:
            target = destination.path / skill_name
            if _lexists(target) and not _is_managed(target) and not force:
                conflicts.append(str(target))
    if conflicts:
        joined = "\n  - ".join(conflicts)
        raise InstallerError(
            "refusing to replace unmanaged skill directories; use --force to keep backups:\n"
            f"  - {joined}"
        )


def _install_one(
    source_root: Path,
    destination: Destination,
    skill_name: str,
    force: bool,
) -> str:
    destination.path.mkdir(parents=True, exist_ok=True)
    target = destination.path / skill_name
    managed = _is_managed(target)
    staging = _build_bundle(source_root, skill_name, destination.path)
    displaced: Path | None = None
    keep_backup = False
    try:
        if _lexists(target):
            managed = _is_managed(target)
            if not managed and not force:
                raise InstallerError(f"refusing to replace unmanaged skill: {target}")
            if managed:
                displaced = target.with_name(
                    f".{target.name}.replaced-{uuid.uuid4().hex}"
                )
            else:
                displaced = _backup_path(target)
                keep_backup = True
            target.rename(displaced)
        staging.rename(target)
    except Exception:
        if _lexists(target) and displaced and not _lexists(displaced):
            target.rename(displaced)
        if displaced and _lexists(displaced) and not _lexists(target):
            displaced.rename(target)
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if displaced and not keep_backup:
        shutil.rmtree(displaced, ignore_errors=True)
    action = "updated" if managed else "installed"
    if keep_backup and displaced:
        return f"{action} {target} (backup: {displaced})"
    return f"{action} {target}"


def install(
    source_root: Path,
    destinations: Sequence[Destination],
    force: bool = False,
    dry_run: bool = False,
) -> list[str]:
    skill_names = _skill_names(source_root)
    _preflight_install(destinations, skill_names, force)
    messages = []
    for destination in destinations:
        for skill_name in skill_names:
            target = destination.path / skill_name
            if dry_run:
                action = "update" if _is_managed(target) else "install"
                messages.append(f"[dry-run] {action} {target} for {destination.label}")
            else:
                messages.append(
                    f"[{destination.label}] "
                    + _install_one(source_root, destination, skill_name, force)
                )
    return messages


def uninstall(destinations: Sequence[Destination], dry_run: bool = False) -> list[str]:
    messages = []
    for destination in destinations:
        if not destination.path.is_dir():
            continue
        for target in sorted(destination.path.iterdir()):
            if not _is_managed(target):
                continue
            if dry_run:
                messages.append(f"[dry-run] remove {target}")
            else:
                shutil.rmtree(target)
                messages.append(f"[{destination.label}] removed {target}")
    return messages


def status(
    source_root: Path,
    destinations: Sequence[Destination],
) -> tuple[list[str], bool]:
    skill_names = _skill_names(source_root)
    messages = []
    complete = True
    for destination in destinations:
        installed = sum(
            _is_managed(destination.path / skill_name) for skill_name in skill_names
        )
        messages.append(
            f"[{destination.label}] {installed}/{len(skill_names)} installed: "
            f"{destination.path}"
        )
        complete = complete and installed == len(skill_names)
    return messages, complete


def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--tools",
        nargs="+",
        choices=(*SUPPORTED_TOOLS, "all"),
        default=["all"],
        help="target tools; default: all",
    )
    parser.add_argument(
        "--scope",
        choices=("user", "project"),
        default="user",
        help="install globally for the user or into one project",
    )
    parser.add_argument(
        "--home",
        type=Path,
        default=Path.home(),
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path.cwd(),
        help="project root used with --scope project",
    )
    parser.add_argument(
        "--target-dir",
        type=Path,
        action="append",
        default=[],
        help="additional Agent Skills directory; repeatable",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Install the portable novel workflow into Agent Skills tools."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {PACKAGE_VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    install_parser = subparsers.add_parser("install", help="install or update skills")
    _add_common_arguments(install_parser)
    install_parser.add_argument(
        "--force",
        action="store_true",
        help="replace unmanaged same-name skills after preserving backups",
    )
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show changes without writing files",
    )

    status_parser = subparsers.add_parser("status", help="show installation status")
    _add_common_arguments(status_parser)

    uninstall_parser = subparsers.add_parser(
        "uninstall", help="remove only skills managed by this installer"
    )
    _add_common_arguments(uninstall_parser)
    uninstall_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show changes without writing files",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        source_root = _source_root()
        destinations = resolve_destinations(
            args.tools,
            args.scope,
            args.home,
            args.project_dir,
            args.target_dir,
        )
        if args.command == "install":
            messages = install(source_root, destinations, args.force, args.dry_run)
            complete = True
        elif args.command == "uninstall":
            messages = uninstall(destinations, args.dry_run)
            complete = True
        else:
            messages, complete = status(source_root, destinations)
        for message in messages:
            print(message)
        return 0 if complete else 1
    except InstallerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
