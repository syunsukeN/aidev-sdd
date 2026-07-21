from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AIDEV = ROOT / "scripts" / "aidev"
INSTALLER = ROOT / "scripts" / "install"


class CCSDDChangeControlTest(unittest.TestCase):
    def make_project(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.write(
            root,
            ".aidev/project/profile.yml",
            """schema_version: 1
project_id: example
specification_sources:
  - README.md
decision_makers:
  - project-owner
paths:
  cc_sdd_specs: .kiro/specs
  change_controls: .aidev/change-control
  closures: .aidev/closures
  verification: .aidev/verification
cc_sdd:
  default_specification_basis: hybrid
""",
        )
        self.write(root, "README.md", "# Existing specification\n")
        self.write_cc_sdd_spec(root, "account-lock")
        return root

    def write(self, root: Path, relative: str, content: str) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def write_cc_sdd_spec(self, root: Path, name: str) -> None:
        base = f".kiro/specs/{name}"
        self.write(
            root,
            f"{base}/requirements.md",
            """# Requirements Document

## Requirements

### Requirement 1: Account lock

**Objective:** As a user, I want repeated failures to lock the account.

#### Acceptance Criteria
1. When five failures occur, the system shall lock the account
2. When the lock expires, the system shall allow another attempt
""",
        )
        self.write(
            root,
            f"{base}/design.md",
            """# Design Document

## Overview

The authentication service owns lock transitions.

## Boundary Commitments

The account lock state is owned by the authentication service.

## Testing Strategy

Contract tests cover locking and expiry.
""",
        )
        self.write(
            root,
            f"{base}/tasks.md",
            """# Implementation Plan

- [ ] 1. Implement account lock transitions
  - Add deterministic failure counting and expiry.
  - _Requirements: 1.1, 1.2_
""",
        )
        metadata = {
            "feature_name": name,
            "phase": "tasks-generated",
            "approvals": {
                artifact: {"generated": True, "approved": False}
                for artifact in ("requirements", "design", "tasks")
            },
            "ready_for_implementation": False,
        }
        self.write(
            root,
            f"{base}/spec.json",
            json.dumps(metadata, indent=2) + "\n",
        )

    def run_cli(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(AIDEV), "--project", str(root), *arguments],
            text=True,
            capture_output=True,
            check=False,
        )

    def approve(self, root: Path, name: str = "account-lock") -> str:
        validated = self.run_cli(root, "validate", name)
        self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)
        approved = self.run_cli(root, "approve", name, "--by", "project-owner")
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        return approved.stdout

    def complete_tasks(self, root: Path, name: str = "account-lock") -> None:
        path = root / f".kiro/specs/{name}/tasks.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("- [ ] 1.", "- [x] 1."),
            encoding="utf-8",
        )

    def write_verification(self, root: Path, name: str = "account-lock") -> None:
        self.write(
            root,
            "tests/account_lock_test.py",
            "# Evidence produced by the account-lock verification run.\n",
        )
        self.write(
            root,
            f".aidev/verification/{name}/VERIFY-001.md",
            f"""---
schema_version: 1
id: VERIFY-001
feature_spec: {name}
acceptance_criteria:
  - 1.1
  - 1.2
status: completed
result: passed
executed_by: verifier@example.com
executed_at: 2026-07-21T12:00:00+09:00
source_revision: abc123
evidence:
  - tests/account_lock_test.py
---

# Verification Record

Both acceptance criteria passed in the account lock contract test.
""",
        )

    def test_validate_approve_and_close_cc_sdd_spec(self) -> None:
        root = self.make_project()

        output = self.approve(root)

        self.assertIn("approved\taccount-lock\tproject-owner\tsha256:", output)
        approval_path = root / ".aidev/change-control/account-lock/approval.json"
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        self.assertEqual(approval["integration"], "cc-sdd")
        self.assertEqual(approval["specification_basis"], "hybrid")
        self.assertEqual(approval["status"], "approved")

        self.complete_tasks(root)
        status = self.run_cli(root, "status", "account-lock")
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("account-lock\tapproved\tsha256:", status.stdout)

        without_evidence = self.run_cli(root, "close", "account-lock")
        self.assertEqual(without_evidence.returncode, 1)
        self.assertIn("検証証拠が不十分", without_evidence.stderr)

        self.write_verification(root)
        closed = self.run_cli(root, "close", "account-lock")
        self.assertEqual(closed.returncode, 0, closed.stdout + closed.stderr)
        closure_path = root / ".aidev/closures/account-lock.md"
        self.assertTrue(closure_path.is_file())
        closure = closure_path.read_text(encoding="utf-8")
        self.assertIn("status: closed", closure)
        self.assertIn("| 1.1 | passed |", closure)
        self.assertIn("| 1.2 | passed |", closure)
        self.assertEqual(
            json.loads(approval_path.read_text(encoding="utf-8"))["status"], "closed"
        )

    def test_close_rejects_incomplete_required_tasks(self) -> None:
        root = self.make_project()
        self.approve(root)
        self.write_verification(root)

        closed = self.run_cli(root, "close", "account-lock")

        self.assertEqual(closed.returncode, 1)
        self.assertIn("未完了の必須タスク", closed.stderr)
        self.assertFalse((root / ".aidev/closures/account-lock.md").exists())

    def test_semantic_change_after_approval_is_rejected(self) -> None:
        root = self.make_project()
        self.approve(root)
        requirements = root / ".kiro/specs/account-lock/requirements.md"
        requirements.write_text(
            requirements.read_text(encoding="utf-8").replace(
                "five failures", "three failures"
            ),
            encoding="utf-8",
        )

        status = self.run_cli(root, "status", "account-lock")
        validation = self.run_cli(root, "validate", "account-lock")

        self.assertIn("approved:revision_mismatch", status.stdout)
        self.assertEqual(validation.returncode, 1)
        self.assertIn("承認後にcc-sdd Specの意味内容が変更", validation.stderr)

    def test_validate_rejects_missing_artifact_and_placeholder(self) -> None:
        root = self.make_project()
        (root / ".kiro/specs/account-lock/design.md").unlink()
        tasks = root / ".kiro/specs/account-lock/tasks.md"
        tasks.write_text("- [ ] {{TASK_DESCRIPTION}}\n", encoding="utf-8")

        result = self.run_cli(root, "validate", "account-lock")

        self.assertEqual(result.returncode, 1)
        self.assertIn("design.mdがありません", result.stderr)
        self.assertIn("template placeholder", result.stderr)

    def test_validate_rejects_incomplete_cc_sdd_metadata(self) -> None:
        root = self.make_project()
        metadata = root / ".kiro/specs/account-lock/spec.json"
        metadata.write_text('{"feature_name": "account-lock"}\n', encoding="utf-8")

        result = self.run_cli(root, "validate", "account-lock")

        self.assertEqual(result.returncode, 1)
        self.assertIn("approvals objectがありません", result.stderr)

    def test_validate_accepts_compact_japanese_headings(self) -> None:
        root = self.make_project()
        requirements = root / ".kiro/specs/account-lock/requirements.md"
        requirements.write_text(
            requirements.read_text(encoding="utf-8")
            .replace("### Requirement 1:", "### 要件1:")
            .replace("#### Acceptance Criteria", "#### 受け入れ基準"),
            encoding="utf-8",
        )

        result = self.run_cli(root, "validate", "account-lock")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_validate_accepts_cc_sdd_sample_directory_suffix(self) -> None:
        root = self.make_project()
        metadata = root / ".kiro/specs/account-lock/spec.json"
        data = json.loads(metadata.read_text(encoding="utf-8"))
        data["feature_name"] = "account"
        metadata.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

        result = self.run_cli(root, "validate", "account-lock")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_approve_rejects_unknown_decision_maker(self) -> None:
        root = self.make_project()
        self.assertEqual(self.run_cli(root, "validate", "account-lock").returncode, 0)

        result = self.run_cli(root, "approve", "account-lock", "--by", "agent")

        self.assertEqual(result.returncode, 1)
        self.assertIn("判断者ではありません", result.stderr)

    def test_installed_snapshot_runs_cc_sdd_adapter(self) -> None:
        root = self.make_project()
        installed = subprocess.run(
            [str(INSTALLER), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)

        result = subprocess.run(
            [
                str(root / ".aidev/framework/scripts/aidev"),
                "--project",
                str(root),
                "validate",
                "account-lock",
            ],
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ready_for_approval", result.stdout)

    def test_closure_references_configured_cc_sdd_directory(self) -> None:
        root = self.make_project()
        (root / ".kiro/specs").rename(root / "specifications")
        profile = root / ".aidev/project/profile.yml"
        profile.write_text(
            profile.read_text(encoding="utf-8").replace(
                "cc_sdd_specs: .kiro/specs", "cc_sdd_specs: specifications"
            ),
            encoding="utf-8",
        )
        self.approve(root)
        tasks = root / "specifications/account-lock/tasks.md"
        tasks.write_text(
            tasks.read_text(encoding="utf-8").replace("- [ ] 1.", "- [x] 1."),
            encoding="utf-8",
        )
        self.write_verification(root)

        result = self.run_cli(root, "close", "account-lock")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        closure = (root / ".aidev/closures/account-lock.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("`specifications/account-lock/requirements.md`", closure)


if __name__ == "__main__":
    unittest.main()
