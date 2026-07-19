from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from rc4_fixture import complete_generated_spec


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DOCTOR = REPOSITORY_ROOT / "scripts" / "doctor"
AIDEV = REPOSITORY_ROOT / "scripts" / "aidev"


class DoctorTest(unittest.TestCase):
    def make_project(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)

        self.write(root, ".aidev/framework.lock", """\
schema_version: 1
framework:
  version: 0.1.0-rc.2
  commit: abc123
""")
        self.write(root, ".aidev/framework/VERSION", "0.1.0-rc.2\n")
        self.write(root, ".aidev/framework/skills/universal/example/SKILL.md", "# Skill\n")
        self.write(root, ".agents/skills/example/SKILL.md", "# Skill\n")
        self.write(root, ".claude/skills/example/SKILL.md", "# Skill\n")
        self.write(root, ".aidev/project/profile.yml", """\
paths:
  specs: .aidev/specs
  work_items: .aidev/work-items
  closures: .aidev/closures
  tests:
    - tests
""")
        managed = """\
Project instructions.
<!-- aidev-managed:start version=0.1.0-rc.2 -->
Framework entry.
<!-- aidev-managed:end -->
"""
        self.write(root, "AGENTS.md", managed)
        self.write(root, "CLAUDE.md", managed)
        self.write(root, ".aidev/specs/FEATURE-001.md", """\
---
id: FEATURE-001
---
# Feature

## Acceptance Criteria

### AC-F001-01

The behavior is observable.
""")
        self.write(root, ".aidev/work-items/WORK-F001-01.md", """\
---
id: WORK-F001-01
feature_spec: FEATURE-001
---
# Work

## Assigned Acceptance Criteria

- AC-F001-01

## Implementation Plan

Plan grounded in the repository.
""")
        self.write(root, "tests/feature_test.py", "def test_ac_f001_01():  # AC-F001-01\n    pass\n")
        self.write(root, ".aidev/closures/CLOSURE-F001.md", """\
---
id: CLOSURE-F001
feature_spec: FEATURE-001
work_items:
  - WORK-F001-01
source_revision: abc123
---
# Closure
""")
        return root

    def write(self, root: Path, relative: str, content: str) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def run_doctor(self, root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(DOCTOR), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_valid_closed_project_passes(self) -> None:
        result = self.run_doctor(self.make_project())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("結果：失敗0件", result.stdout)

    def test_missing_test_reference_fails(self) -> None:
        root = self.make_project()
        (root / "tests/feature_test.py").write_text("def test_feature():\n    pass\n", encoding="utf-8")
        result = self.run_doctor(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("テストソースから参照されていないAC：AC-F001-01", result.stdout)

    def test_duplicate_ac_fails(self) -> None:
        root = self.make_project()
        self.write(root, ".aidev/specs/FEATURE-002.md", """\
---
id: FEATURE-002
---
# Another Feature

### AC-F001-01

Duplicate ID.
""")
        result = self.run_doctor(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("AC-ID AC-F001-01が重複しています", result.stdout)

    def test_schema_2_spec_is_strictly_checked_independent_of_framework_version(self) -> None:
        root = self.make_project()
        lock = root / ".aidev/framework.lock"
        lock.write_text(
            lock.read_text(encoding="utf-8").replace("0.1.0-rc.2", "0.1.0-rc.5"),
            encoding="utf-8",
        )
        (root / ".aidev/framework/VERSION").write_text("0.1.0-rc.5\n", encoding="utf-8")
        for name in ("AGENTS.md", "CLAUDE.md"):
            path = root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("0.1.0-rc.2", "0.1.0-rc.5"),
                encoding="utf-8",
            )
        profile = root / ".aidev/project/profile.yml"
        profile.write_text(
            profile.read_text(encoding="utf-8")
            + """
specification_sources:
  - README.md
decision_makers:
  - project-owner
""",
            encoding="utf-8",
        )
        (root / "README.md").write_text("# Existing specification\n", encoding="utf-8")
        (root / ".aidev/specs/FEATURE-001.md").unlink()
        change = [
            str(AIDEV),
            "--project",
            str(root),
            "change",
            "FEATURE-001",
            "--title",
            "RC4.1 feature",
            "--intent",
            "RC4.1 behavior is observable",
            "--basis",
            "hybrid",
        ]
        result = subprocess.run(change, text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        complete_generated_spec(root / ".aidev/specs/FEATURE-001.md")
        commands = (
            [str(AIDEV), "--project", str(root), "validate", "FEATURE-001"],
            [
                str(AIDEV),
                "--project",
                str(root),
                "approve",
                "FEATURE-001",
                "--by",
                "project-owner",
            ],
        )
        for command in commands:
            result = subprocess.run(command, text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        valid = self.run_doctor(root)
        self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
        spec = root / ".aidev/specs/FEATURE-001.md"
        spec.write_text(
            spec.read_text(encoding="utf-8") + "\n## Decisions\n\nDuplicate.\n",
            encoding="utf-8",
        )
        invalid = self.run_doctor(root)
        self.assertEqual(invalid.returncode, 1)
        self.assertIn("Evidence Classificationへ統合", invalid.stdout)
        self.assertIn("approved_revision", invalid.stdout)

    def test_verification_record_can_cover_non_automated_ac(self) -> None:
        root = self.make_project()
        (root / "tests/feature_test.py").unlink()
        self.write(root, ".aidev/verification/VERIFY-F001-01.md", """\
---
id: VERIFY-F001-01
feature_spec: FEATURE-001
acceptance_criteria:
  - AC-F001-01
status: completed
result: passed
executed_by: verifier@example.com
executed_at: 2026-07-19T12:00:00+09:00
source_revision: abc123
evidence:
  - evidence/manual-check.txt
---
# Verification

## Why Automation Is Not Practical

External physical device behavior.
""")
        result = self.run_doctor(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verification Record 1件", result.stdout)

    def test_planned_verification_record_does_not_cover_ac(self) -> None:
        root = self.make_project()
        (root / "tests/feature_test.py").unlink()
        self.write(root, ".aidev/verification/VERIFY-F001-01.md", """\
---
id: VERIFY-F001-01
feature_spec: FEATURE-001
acceptance_criteria:
  - AC-F001-01
status: planned
result: not_run
executed_by: replace-with-name
executed_at: replace-with-iso8601
source_revision: replace-with-commit-or-revision
evidence:
  - replace-with-evidence-reference
---
# Verification
""")

        result = self.run_doctor(root)

        self.assertEqual(result.returncode, 1)
        self.assertIn("statusがcompletedではありません", result.stdout)
        self.assertIn("resultがpassedではありません", result.stdout)
        self.assertIn("参照されていないAC：AC-F001-01", result.stdout)

    def test_ac_mention_outside_verification_frontmatter_does_not_cover_ac(self) -> None:
        root = self.make_project()
        (root / "tests/feature_test.py").unlink()
        self.write(root, ".aidev/verification/VERIFY-F001-01.md", """\
---
id: VERIFY-F001-01
feature_spec: FEATURE-001
status: completed
result: passed
executed_by: verifier@example.com
executed_at: 2026-07-19T12:00:00+09:00
source_revision: abc123
evidence:
  - evidence/manual-check.txt
---
# Verification

The prose mentions AC-F001-01 but frontmatter does not assign it.
""")

        result = self.run_doctor(root)

        self.assertEqual(result.returncode, 1)
        self.assertIn("acceptance_criteriaがありません", result.stdout)
        self.assertIn("参照されていないAC：AC-F001-01", result.stdout)


if __name__ == "__main__":
    unittest.main()
