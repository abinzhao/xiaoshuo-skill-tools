import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "installer.py"
SKILL_NAMES = {path.name for path in (ROOT / "skills").iterdir() if path.is_dir()}


class InstallerTest(unittest.TestCase):
    def run_installer(self, *args: str, expected: int = 0) -> subprocess.CompletedProcess:
        result = subprocess.run(
            [sys.executable, str(INSTALLER), *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def assert_installed_bundle(self, skill_root: Path) -> None:
        self.assertTrue((skill_root / "SKILL.md").is_file())
        self.assertTrue((skill_root / "prompts").is_dir())
        self.assertTrue((skill_root / "shared/principles.md").is_file())
        self.assertTrue((skill_root / "templates/project/创作状态.md").is_file())
        self.assertTrue((skill_root / "tools/validate_project.py").is_file())
        self.assertTrue((skill_root / "novel_tools/document.py").is_file())
        marker = json.loads((skill_root / ".novel-skill-tools.json").read_text(encoding="utf-8"))
        self.assertEqual(marker["repository"], "abinzhao/xiaoshuo-skill-tools")

    def test_default_user_install_supports_all_tools_without_opencode_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_installer("install", "--home", str(home))

            roots = [
                home / ".claude/skills",
                home / ".agents/skills",
                home / ".trae/skills",
            ]
            for root in roots:
                self.assertEqual({path.name for path in root.iterdir()}, SKILL_NAMES)
                self.assert_installed_bundle(root / "novel-orchestrator")
            self.assertFalse((home / ".config/opencode/skills").exists())

    def test_managed_install_is_idempotent_and_unmanaged_install_is_protected(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            args = ("install", "--home", str(home), "--tools", "claude")
            self.run_installer(*args)
            skill = home / ".claude/skills/novel-chapter"
            (skill / "SKILL.md").write_text("stale", encoding="utf-8")

            self.run_installer(*args)
            self.assertIn("name: novel-chapter", (skill / "SKILL.md").read_text(encoding="utf-8"))

            unmanaged = home / ".claude/skills/novel-memory"
            marker = unmanaged / ".novel-skill-tools.json"
            marker.unlink()
            sentinel = unmanaged / "keep.txt"
            sentinel.write_text("keep", encoding="utf-8")
            self.run_installer(*args, expected=2)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")

    def test_force_install_backs_up_unmanaged_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            target = home / ".trae/skills/novel-review"
            target.mkdir(parents=True)
            (target / "custom.txt").write_text("user data", encoding="utf-8")

            self.run_installer(
                "install",
                "--home",
                str(home),
                "--tools",
                "trae",
                "--force",
            )

            self.assert_installed_bundle(target)
            backups = list(target.parent.glob("novel-review.backup-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "custom.txt").read_text(encoding="utf-8"), "user data")

    def test_project_scope_dry_run_and_custom_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "book"
            custom = root / "custom-skills"
            project.mkdir()

            result = self.run_installer(
                "install",
                "--scope",
                "project",
                "--project-dir",
                str(project),
                "--tools",
                "claude",
                "codex",
                "trae",
                "opencode",
                "--target-dir",
                str(custom),
                "--dry-run",
            )
            self.assertIn("[dry-run]", result.stdout)
            self.assertEqual(list(project.iterdir()), [])
            self.assertFalse(custom.exists())

            self.run_installer(
                "install",
                "--scope",
                "project",
                "--project-dir",
                str(project),
                "--tools",
                "opencode",
                "--target-dir",
                str(custom),
            )
            self.assert_installed_bundle(project / ".opencode/skills/novel-orchestrator")
            self.assert_installed_bundle(custom / "novel-orchestrator")

    def test_status_and_uninstall_only_remove_managed_skills(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            common = ("--home", str(home), "--tools", "codex")
            self.run_installer("install", *common)

            status = self.run_installer("status", *common)
            self.assertIn("9/9", status.stdout)

            unmanaged = home / ".agents/skills/custom-skill"
            unmanaged.mkdir(parents=True)
            (unmanaged / "SKILL.md").write_text("custom", encoding="utf-8")
            self.run_installer("uninstall", *common)

            self.assertTrue(unmanaged.is_dir())
            self.assertEqual(
                {path.name for path in (home / ".agents/skills").iterdir()},
                {"custom-skill"},
            )

    def test_bootstrap_scripts_call_the_shared_installer(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            result = subprocess.run(
                [
                    "bash",
                    str(ROOT / "install.sh"),
                    "--dry-run",
                    "--home",
                    str(home),
                    "--tools",
                    "claude",
                    "codex",
                    "trae",
                    "opencode",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("codex+opencode", result.stdout)
            self.assertEqual(list(home.iterdir()), [])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "source.tar.gz"
            with tarfile.open(archive, "w:gz") as package:
                for name in (
                    "installer.py",
                    "skills",
                    "shared",
                    "templates",
                    "tools",
                    "novel_tools",
                ):
                    package.add(ROOT / name, arcname=f"package/{name}")

            fake_bin = root / "bin"
            fake_bin.mkdir()
            fake_curl = fake_bin / "curl"
            fake_curl.write_text('#!/bin/sh\ncat "$FAKE_ARCHIVE"\n', encoding="utf-8")
            fake_curl.chmod(0o755)
            remote_home = root / "remote-home"
            remote_home.mkdir()
            environment = os.environ.copy()
            environment["FAKE_ARCHIVE"] = str(archive)
            environment["PATH"] = f"{fake_bin}{os.pathsep}{environment['PATH']}"
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    (ROOT / "install.sh").read_text(encoding="utf-8"),
                    "remote-bootstrap",
                    "--dry-run",
                    "--home",
                    str(remote_home),
                    "--tools",
                    "claude",
                ],
                cwd=root,
                env=environment,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("[dry-run]", result.stdout)
            self.assertEqual(list(remote_home.iterdir()), [])

        powershell = (ROOT / "install.ps1").read_text(encoding="utf-8")
        self.assertIn("archive/refs/heads/$Ref.zip", powershell)
        self.assertIn('"installer.py"', powershell)
        self.assertIn("@InstallerArgs", powershell)


if __name__ == "__main__":
    unittest.main()
