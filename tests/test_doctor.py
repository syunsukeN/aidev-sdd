from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DOCTOR = REPOSITORY_ROOT / "scripts" / "doctor"


class DoctorTest(unittest.TestCase):
    def make_project(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)

        self.write(root, ".aidev/framework.lock", """\
schema_version: 1
framework:
  version: 0.1.0-rc.1
  commit: abc123
""")
        self.write(root, ".aidev/framework/VERSION", "0.1.0-rc.1\n")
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
<!-- aidev-managed:start version=0.1.0-rc.1 -->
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
        self.assertIn("Summary: 0 failure(s)", result.stdout)

    def test_missing_test_reference_fails(self) -> None:
        root = self.make_project()
        (root / "tests/feature_test.py").write_text("def test_feature():\n    pass\n", encoding="utf-8")
        result = self.run_doctor(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("ACs missing from test source: AC-F001-01", result.stdout)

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
        self.assertIn("duplicate AC ID AC-F001-01", result.stdout)


if __name__ == "__main__":
    unittest.main()
