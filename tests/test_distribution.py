from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DistributionTest(unittest.TestCase):
    def test_all_versioned_entrypoints_match_version(self) -> None:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        lock = (ROOT / "distribution/project/.aidev/framework.lock").read_text(
            encoding="utf-8"
        )
        self.assertRegex(lock, rf"(?m)^\s+version:\s*{re.escape(version)}$")

        for name in ("AGENTS.md", "CLAUDE.md"):
            block = (ROOT / "distribution/managed-blocks" / name).read_text(
                encoding="utf-8"
            )
            self.assertIn(f"aidev-managed:start version={version}", block)
            self.assertEqual(block.count("aidev-managed:start"), 1)
            self.assertEqual(block.count("aidev-managed:end"), 1)

    def test_project_profile_distribution_matches_template(self) -> None:
        template = (ROOT / "templates/project-profile.yml").read_text(encoding="utf-8")
        distributed = (
            ROOT / "distribution/project/.aidev/project/profile.yml"
        ).read_text(encoding="utf-8")
        self.assertEqual(distributed, template)

    def test_each_universal_skill_has_codex_metadata(self) -> None:
        skill_root = ROOT / "skills/universal"
        skill_directories = sorted(path for path in skill_root.iterdir() if path.is_dir())
        self.assertEqual(len(skill_directories), 5)
        for directory in skill_directories:
            self.assertTrue((directory / "SKILL.md").is_file(), directory.name)
            self.assertTrue((directory / "agents/openai.yaml").is_file(), directory.name)

        self.assertTrue((ROOT / "scripts/aidev").is_file())
        self.assertTrue((ROOT / "scripts/aidev").stat().st_mode & 0o111)


if __name__ == "__main__":
    unittest.main()
