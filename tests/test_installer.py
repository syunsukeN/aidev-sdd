from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "scripts" / "install"
CHECK_INSTALLATION = ROOT / "scripts" / "check-installation"


class InstallerTest(unittest.TestCase):
    def make_project(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name)

    def run_installer(self, root: Path, installer: Path = INSTALLER) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(installer), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_fresh_install_creates_snapshot_skills_and_managed_files(self) -> None:
        root = self.make_project()
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(
            (root / ".aidev/framework/VERSION").read_text(encoding="utf-8"),
            (ROOT / "VERSION").read_text(encoding="utf-8"),
        )
        for name in ("define-feature-change", "verify-feature-change"):
            self.assertTrue((root / ".agents/skills" / name / "SKILL.md").is_file())
            self.assertTrue((root / ".claude/skills" / name / "SKILL.md").is_file())
        self.assertIn("sha256:", (root / ".aidev/framework.lock").read_text(encoding="utf-8"))
        self.assertTrue((root / ".aidev/verification").is_dir())

    def test_existing_project_instructions_are_preserved(self) -> None:
        root = self.make_project()
        agents = root / "AGENTS.md"
        claude = root / "CLAUDE.md"
        agents.write_text("Keep this agent rule.\n", encoding="utf-8")
        claude.write_text("Keep this Claude rule.\n", encoding="utf-8")
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(agents.read_text(encoding="utf-8").startswith("Keep this agent rule.\n"))
        self.assertTrue(claude.read_text(encoding="utf-8").startswith("Keep this Claude rule.\n"))

    def test_second_install_is_content_idempotent(self) -> None:
        root = self.make_project()
        self.assertEqual(self.run_installer(root).returncode, 0)
        tracked = (root / "AGENTS.md", root / "CLAUDE.md", root / ".aidev/framework.lock")
        before = {path: path.read_bytes() for path in tracked}
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(before, {path: path.read_bytes() for path in tracked})

    def test_broken_start_marker_stops_before_writing(self) -> None:
        root = self.make_project()
        agents = root / "AGENTS.md"
        agents.write_text("<!-- aidev-managed:start version=0.1.0-rc.3 -->\n", encoding="utf-8")
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("完全なaidev管理ブロック", result.stderr)
        self.assertFalse((root / ".aidev").exists())

    def test_broken_marker_syntax_stops_before_writing(self) -> None:
        root = self.make_project()
        agents = root / "AGENTS.md"
        agents.write_text("<!-- aidev-managed:start version=0.1.0-rc.3\n", encoding="utf-8")
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("壊れたaidev管理マーカー", result.stderr)
        self.assertFalse((root / ".aidev").exists())

    def test_multiple_managed_blocks_stop_before_writing(self) -> None:
        root = self.make_project()
        block = (ROOT / "distribution/managed-blocks/AGENTS.md").read_text(encoding="utf-8")
        (root / "AGENTS.md").write_text(block + block, encoding="utf-8")
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("1つだけ必要", result.stderr)
        self.assertFalse((root / ".aidev").exists())

    def test_manual_managed_block_change_is_not_overwritten(self) -> None:
        root = self.make_project()
        self.assertEqual(self.run_installer(root).returncode, 0)
        agents = root / "AGENTS.md"
        changed = agents.read_text(encoding="utf-8").replace("ゴール：", "手動変更：", 1)
        agents.write_text(changed, encoding="utf-8")
        lock_before = (root / ".aidev/framework.lock").read_bytes()
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("導入後に変更", result.stderr)
        self.assertEqual(agents.read_text(encoding="utf-8"), changed)
        self.assertEqual((root / ".aidev/framework.lock").read_bytes(), lock_before)

    def test_existing_project_profile_is_not_overwritten(self) -> None:
        root = self.make_project()
        profile = root / ".aidev/project/profile.yml"
        profile.parent.mkdir(parents=True)
        profile.write_text("project_id: keep-me\n", encoding="utf-8")
        result = self.run_installer(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(profile.read_text(encoding="utf-8"), "project_id: keep-me\n")

    def test_check_installation_does_not_require_feature_artifacts(self) -> None:
        root = self.make_project()
        self.assertEqual(self.run_installer(root).returncode, 0)
        result = subprocess.run(
            [str(CHECK_INSTALLATION), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("結果：失敗0件", result.stdout)
        self.assertNotIn("Feature Change Specがありません", result.stdout)

    def test_check_installation_detects_managed_block_change(self) -> None:
        root = self.make_project()
        self.assertEqual(self.run_installer(root).returncode, 0)
        agents = root / "AGENTS.md"
        agents.write_text(
            agents.read_text(encoding="utf-8").replace("ゴール：", "手動変更：", 1),
            encoding="utf-8",
        )
        result = subprocess.run(
            [str(CHECK_INSTALLATION), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("lockのハッシュと一致しません", result.stdout)

    def test_installed_installer_can_be_rerun(self) -> None:
        root = self.make_project()
        self.assertEqual(self.run_installer(root).returncode, 0)
        lock_before = (root / ".aidev/framework.lock").read_bytes()
        installed = root / ".aidev/framework/scripts/install"
        result = self.run_installer(root, installed)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((root / ".aidev/framework.lock").read_bytes(), lock_before)


if __name__ == "__main__":
    unittest.main()
