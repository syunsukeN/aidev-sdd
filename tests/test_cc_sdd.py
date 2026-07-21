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
  change_packets: .aidev/changes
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

    def run_git(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(root), *arguments],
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

    def close(self, root: Path, name: str = "account-lock") -> None:
        self.approve(root, name)
        self.complete_tasks(root, name)
        self.write_verification(root, name)
        result = self.run_cli(root, "close", name)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_validate_approve_and_close_cc_sdd_spec(self) -> None:
        root = self.make_project()

        output = self.approve(root)

        self.assertIn("approved\taccount-lock\tproject-owner\tsha256:", output)
        approval_path = root / ".aidev/change-control/account-lock/approval.json"
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        self.assertEqual(approval["integration"], "cc-sdd")
        self.assertEqual(approval["specification_basis"], "hybrid")
        self.assertEqual(approval["status"], "approved")
        provenance_path = root / ".aidev/change-control/account-lock/provenance.json"
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        self.assertEqual([claim["id"] for claim in provenance["claims"]], ["1.1", "1.2"])
        self.assertTrue(
            all(
                claim["decision"]["status"] == "ratified"
                and claim["decision"]["by"] == "project-owner"
                for claim in provenance["claims"]
            )
        )
        self.assertTrue(approval["approved_provenance_revision"].startswith("sha256:"))
        self.assertNotEqual(
            approval["candidate_provenance_revision"],
            approval["approved_provenance_revision"],
        )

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

    def test_claim_provenance_change_after_approval_is_rejected(self) -> None:
        root = self.make_project()
        self.approve(root)
        provenance_path = root / ".aidev/change-control/account-lock/provenance.json"
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        provenance["claims"][0]["origin"]["type"] = "reconstructed"
        provenance_path.write_text(
            json.dumps(provenance, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        result = self.run_cli(root, "validate", "account-lock")
        status = self.run_cli(root, "status", "account-lock")

        self.assertEqual(result.returncode, 1)
        self.assertIn("承認後にClaim Provenanceが変更", result.stderr)
        self.assertIn("approved:provenance_mismatch", status.stdout)

    def test_provenance_edit_requires_revalidation_before_approval(self) -> None:
        root = self.make_project()
        validated = self.run_cli(root, "validate", "account-lock")
        self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)
        provenance_path = root / ".aidev/change-control/account-lock/provenance.json"
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        provenance["claims"][0]["origin"]["type"] = "reconstructed"
        provenance_path.write_text(
            json.dumps(provenance, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        rejected = self.run_cli(
            root, "approve", "account-lock", "--by", "project-owner"
        )
        revalidated = self.run_cli(root, "validate", "account-lock")
        approved = self.run_cli(
            root, "approve", "account-lock", "--by", "project-owner"
        )

        self.assertEqual(rejected.returncode, 1)
        self.assertIn("再度validate", rejected.stderr)
        self.assertEqual(revalidated.returncode, 0, revalidated.stdout + revalidated.stderr)
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)

    def test_v02_approval_can_be_migrated_to_claim_provenance(self) -> None:
        root = self.make_project()
        self.approve(root)
        approval_path = root / ".aidev/change-control/account-lock/approval.json"
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        approval.pop("approved_provenance_revision")
        approval.pop("candidate_provenance_revision")
        approval.pop("provenance")
        approval_path.write_text(json.dumps(approval, indent=2) + "\n", encoding="utf-8")
        (root / ".aidev/change-control/account-lock/provenance.json").unlink()

        migrated = self.run_cli(root, "validate", "account-lock")

        self.assertEqual(migrated.returncode, 0, migrated.stdout + migrated.stderr)
        self.assertIn("ready_for_approval", migrated.stdout)
        migrated_approval = json.loads(approval_path.read_text(encoding="utf-8"))
        self.assertIn("candidate_provenance_revision", migrated_approval)
        self.assertTrue(
            (root / ".aidev/change-control/account-lock/provenance.json").is_file()
        )

    def test_attest_and_verify_unversioned_change_packet(self) -> None:
        root = self.make_project()
        self.close(root)

        rejected = self.run_cli(root, "attest", "account-lock")
        attested = self.run_cli(
            root, "attest", "account-lock", "--allow-unversioned"
        )
        verified = self.run_cli(root, "verify-attestation", "account-lock")

        self.assertEqual(rejected.returncode, 1)
        self.assertIn("Git revisionが必要", rejected.stderr)
        self.assertEqual(attested.returncode, 0, attested.stdout + attested.stderr)
        self.assertIn("Git revisionを固定できない", attested.stderr)
        self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)
        manifest_path = root / ".aidev/changes/account-lock/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "unversioned")
        self.assertEqual(manifest["source"]["kind"], "unversioned")
        self.assertEqual([claim["id"] for claim in manifest["claims"]], ["1.1", "1.2"])
        included = {entry["path"] for entry in manifest["files"]}
        self.assertIn("tests/account_lock_test.py", included)
        self.assertIn(
            ".aidev/change-control/account-lock/provenance.json", included
        )

    def test_verify_attestation_rejects_evidence_tampering(self) -> None:
        root = self.make_project()
        self.close(root)
        attested = self.run_cli(
            root, "attest", "account-lock", "--allow-unversioned"
        )
        self.assertEqual(attested.returncode, 0, attested.stdout + attested.stderr)
        evidence = root / "tests/account_lock_test.py"
        evidence.write_text("# Tampered after attestation.\n", encoding="utf-8")

        result = self.run_cli(root, "verify-attestation", "account-lock")

        self.assertEqual(result.returncode, 1)
        self.assertIn("hashが一致しません：tests/account_lock_test.py", result.stderr)

    def test_verify_attestation_rejects_manifest_tampering(self) -> None:
        root = self.make_project()
        self.close(root)
        attested = self.run_cli(
            root, "attest", "account-lock", "--allow-unversioned"
        )
        self.assertEqual(attested.returncode, 0, attested.stdout + attested.stderr)
        manifest_path = root / ".aidev/changes/account-lock/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["status"] = "forged"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        result = self.run_cli(root, "verify-attestation", "account-lock")

        self.assertEqual(result.returncode, 1)
        self.assertIn("attestation_digestが一致しません", result.stderr)

    def test_external_evidence_is_explicitly_unpinned(self) -> None:
        root = self.make_project()
        self.approve(root)
        self.complete_tasks(root)
        self.write_verification(root)
        record = root / ".aidev/verification/account-lock/VERIFY-001.md"
        record.write_text(
            record.read_text(encoding="utf-8").replace(
                "tests/account_lock_test.py", "https://ci.example/runs/123"
            ),
            encoding="utf-8",
        )
        closed = self.run_cli(root, "close", "account-lock")
        self.assertEqual(closed.returncode, 0, closed.stdout + closed.stderr)

        result = self.run_cli(
            root, "attest", "account-lock", "--allow-unversioned"
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("外部evidence", result.stderr)
        manifest = json.loads(
            (root / ".aidev/changes/account-lock/manifest.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            manifest["status"], "unversioned_with_external_references"
        )
        self.assertEqual(
            manifest["external_references"], ["https://ci.example/runs/123"]
        )

    def test_git_attestation_binds_verified_revision(self) -> None:
        root = self.make_project()
        self.approve(root)
        self.complete_tasks(root)
        self.write_verification(root)
        self.assertEqual(self.run_git(root, "init").returncode, 0)
        self.assertEqual(
            self.run_git(root, "config", "user.email", "test@example.com").returncode,
            0,
        )
        self.assertEqual(
            self.run_git(root, "config", "user.name", "AIDev Test").returncode,
            0,
        )
        self.assertEqual(self.run_git(root, "add", ".").returncode, 0)
        committed = self.run_git(root, "commit", "-m", "verified implementation")
        self.assertEqual(committed.returncode, 0, committed.stdout + committed.stderr)
        revision = self.run_git(root, "rev-parse", "HEAD").stdout.strip()
        record = root / ".aidev/verification/account-lock/VERIFY-001.md"
        record.write_text(
            record.read_text(encoding="utf-8").replace("abc123", revision),
            encoding="utf-8",
        )
        closed = self.run_cli(root, "close", "account-lock")
        self.assertEqual(closed.returncode, 0, closed.stdout + closed.stderr)

        result = self.run_cli(root, "attest", "account-lock")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads(
            (root / ".aidev/changes/account-lock/manifest.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(manifest["source"]["kind"], "git")
        self.assertEqual(manifest["source"]["revision"], revision)
        self.assertEqual(manifest["source"]["repository_revision"], revision)
        self.assertEqual(self.run_git(root, "add", ".").returncode, 0)
        packet_commit = self.run_git(root, "commit", "-m", "record change packet")
        self.assertEqual(
            packet_commit.returncode, 0, packet_commit.stdout + packet_commit.stderr
        )
        verified = self.run_cli(root, "verify-attestation", "account-lock")
        self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)
        self.write(root, "src/changed_after_packet.py", "changed = True\n")
        self.run_git(root, "add", ".")
        changed = self.run_git(root, "commit", "-m", "change after packet")
        self.assertEqual(changed.returncode, 0, changed.stdout + changed.stderr)
        rejected = self.run_cli(root, "verify-attestation", "account-lock")
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("Change Packet生成後に収録外の変更", rejected.stderr)
        self.assertIn("src/changed_after_packet.py", rejected.stderr)

    def test_git_attestation_rejects_changes_after_verified_revision(self) -> None:
        root = self.make_project()
        self.approve(root)
        self.complete_tasks(root)
        self.write_verification(root)
        self.assertEqual(self.run_git(root, "init").returncode, 0)
        self.run_git(root, "config", "user.email", "test@example.com")
        self.run_git(root, "config", "user.name", "AIDev Test")
        self.run_git(root, "add", ".")
        self.run_git(root, "commit", "-m", "verified implementation")
        revision = self.run_git(root, "rev-parse", "HEAD").stdout.strip()
        record = root / ".aidev/verification/account-lock/VERIFY-001.md"
        record.write_text(
            record.read_text(encoding="utf-8").replace("abc123", revision),
            encoding="utf-8",
        )
        self.write(root, "src/changed_after_verification.py", "changed = True\n")
        self.run_git(root, "add", ".")
        changed = self.run_git(root, "commit", "-m", "change after verification")
        self.assertEqual(changed.returncode, 0, changed.stdout + changed.stderr)
        closed = self.run_cli(root, "close", "account-lock")
        self.assertEqual(closed.returncode, 0, closed.stdout + closed.stderr)

        result = self.run_cli(root, "attest", "account-lock")

        self.assertEqual(result.returncode, 1)
        self.assertIn("検証対象revision以降に実装が変更", result.stderr)
        self.assertIn("src/changed_after_verification.py", result.stderr)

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
