from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JAPANESE_RE = re.compile(r"[ぁ-んァ-ヶ一-龠]")


class LocalizationTest(unittest.TestCase):
    def test_human_facing_framework_files_contain_japanese(self) -> None:
        paths = [
            ROOT / "core/workflows/medium-feature-change.md",
            ROOT / "core/policies/safety-baseline.md",
            ROOT / "adapters/codex/bootstrap.md",
            ROOT / "adapters/claude/bootstrap.md",
            ROOT / "templates/feature-change-spec.md",
            ROOT / "eval/rc4-checklist.md",
            ROOT / "eval/rc4-1-checklist.md",
        ]
        paths.extend((ROOT / "skills/universal").glob("*/SKILL.md"))
        paths.extend((ROOT / "skills/universal").glob("*/agents/openai.yaml"))

        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertRegex(text, JAPANESE_RE, str(path.relative_to(ROOT)))

    def test_machine_facing_identifiers_remain_stable(self) -> None:
        feature_template = (ROOT / "templates/feature-change-spec.md").read_text(
            encoding="utf-8"
        )
        work_item_template = (ROOT / "templates/work-item.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("schema_version: 2", feature_template)
        self.assertIn("id: FEATURE-001", feature_template)
        self.assertIn("status: discovery", feature_template)
        self.assertIn("approved_by: null", feature_template)
        self.assertIn("approved_at: null", feature_template)
        self.assertIn("approved_revision: null", feature_template)
        self.assertIn("specification_basis: hybrid", feature_template)
        self.assertIn("`existing`", feature_template)
        self.assertIn("`reconstructed`", feature_template)
        self.assertIn("## Observed Behavior", feature_template)
        self.assertIn("## Expected Behavior", feature_template)
        self.assertIn("## Specification Loop", feature_template)
        self.assertIn("answer_impact", feature_template)
        self.assertIn("re_investigation_required", feature_template)
        self.assertIn("re_investigation_scope", feature_template)
        self.assertIn("new_evidence", feature_template)
        self.assertIn("## Evidence Classification", feature_template)
        self.assertNotIn("\n## Decisions\n", feature_template)
        self.assertIn("### AC-F001-01", feature_template)
        self.assertIn("## Assigned Acceptance Criteria", work_item_template)
        self.assertIn("## Implementation Plan", work_item_template)

        for skill_dir in (ROOT / "skills/universal").iterdir():
            if not skill_dir.is_dir():
                continue
            skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"name: {skill_dir.name}", skill_text)

    def test_doctor_help_is_japanese(self) -> None:
        result = subprocess.run(
            [str(ROOT / "scripts/doctor"), "--help"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("対象プロジェクトのルート", result.stdout)


if __name__ == "__main__":
    unittest.main()
