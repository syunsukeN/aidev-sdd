from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from rc4_fixture import complete_generated_spec


ROOT = Path(__file__).resolve().parents[1]
AIDEV = ROOT / "scripts" / "aidev"


class AIDevCLITest(unittest.TestCase):
    def make_project(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        profile = root / ".aidev/project/profile.yml"
        profile.parent.mkdir(parents=True)
        profile.write_text(
            """schema_version: 1
project_id: example
paths:
  specs: .aidev/specs
specification_sources:
  - README.md
  - docs/
decision_makers:
  - project-owner
""",
            encoding="utf-8",
        )
        (root / "README.md").write_text("# Existing specification\n", encoding="utf-8")
        return root

    def run_cli(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(AIDEV), "--project", str(root), *arguments],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_change_validate_approve_and_status(self) -> None:
        root = self.make_project()
        created = self.run_cli(
            root,
            "change",
            "FEATURE-001",
            "--title",
            "ログイン失敗時のロック",
            "--intent",
            "一定回数失敗した場合にアカウントを一時ロックする",
            "--basis",
            "reconstructed",
        )
        self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
        self.assertIn("discovery", created.stdout)

        placeholder = self.run_cli(root, "validate", "FEATURE-001")
        self.assertEqual(placeholder.returncode, 1)
        self.assertIn("未解決placeholder", placeholder.stdout)
        self.assertIn("Specification Loop", placeholder.stdout)
        self.assertIn("Verification Strategy", placeholder.stdout)
        self.assertIn("FEATURE-001\tdiscovery", self.run_cli(root, "status").stdout)

        complete_generated_spec(root / ".aidev/specs/FEATURE-001.md")
        validated = self.run_cli(root, "validate", "FEATURE-001")
        self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)
        approved = self.run_cli(
            root, "approve", "FEATURE-001", "--by", "project-owner"
        )
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)

        spec = (root / ".aidev/specs/FEATURE-001.md").read_text(encoding="utf-8")
        self.assertIn("status: approved", spec)
        self.assertIn("approved_by: project-owner", spec)
        self.assertRegex(spec, r"(?m)^approved_at: \d{4}-\d{2}-\d{2}T")
        self.assertRegex(spec, r"(?m)^approved_revision: sha256:[0-9a-f]{64}$")
        self.assertNotIn("\n## Decisions\n", spec)

        status = self.run_cli(root, "status", "FEATURE-001")
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("FEATURE-001\tapproved\tsha256:", status.stdout)
        revalidated = self.run_cli(root, "validate", "FEATURE-001")
        self.assertEqual(revalidated.returncode, 0, revalidated.stdout + revalidated.stderr)

    def test_approval_requires_configured_human_and_detects_changed_spec(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-002",
                "--title",
                "設定変更",
                "--intent",
                "設定を変更する",
                "--basis",
                "existing",
            ).returncode,
            0,
        )
        complete_generated_spec(root / ".aidev/specs/FEATURE-002.md")
        self.assertEqual(self.run_cli(root, "validate", "FEATURE-002").returncode, 0)
        rejected = self.run_cli(root, "approve", "FEATURE-002", "--by", "unknown")
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("判断者ではありません", rejected.stderr)

        self.assertEqual(
            self.run_cli(
                root, "approve", "FEATURE-002", "--by", "project-owner"
            ).returncode,
            0,
        )
        path = root / ".aidev/specs/FEATURE-002.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "対象機能の期待挙動を外部から検証可能にする。",
                "別の期待挙動を外部から検証可能にする。",
                1,
            ),
            encoding="utf-8",
        )
        changed = self.run_cli(root, "validate", "FEATURE-002")
        self.assertEqual(changed.returncode, 1)
        self.assertIn("approved_revision", changed.stdout)
        status = self.run_cli(root, "status", "FEATURE-002")
        self.assertIn("approved:revision_mismatch", status.stdout)

    def test_specification_loop_requires_consistent_impact_and_reinvestigation(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-003",
                "--title",
                "局所変更",
                "--intent",
                "局所的な挙動を変更する",
                "--basis",
                "hybrid",
            ).returncode,
            0,
        )
        path = root / ".aidev/specs/FEATURE-003.md"
        complete_generated_spec(path)
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "| none | no | not_required | not_required |",
                "| localized | no | not_required | not_required |",
            ),
            encoding="utf-8",
        )

        invalid = self.run_cli(root, "validate", "FEATURE-003")

        self.assertEqual(invalid.returncode, 1)
        self.assertIn("re_investigation_required=yes", invalid.stdout)
        self.assertIn("再調査範囲がありません", invalid.stdout)
        self.assertIn("新しい証拠がありません", invalid.stdout)

    def test_resolved_reinvestigation_and_non_blocking_question_can_validate(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-004",
                "--title",
                "回答反映",
                "--intent",
                "回答に基づき再調査する",
                "--basis",
                "hybrid",
            ).returncode,
            0,
        )
        path = root / ".aidev/specs/FEATURE-004.md"
        complete_generated_spec(path)
        text = path.read_text(encoding="utf-8").replace(
            "| none | no | not_required | not_required | 回答は調査済み範囲を変更しないため再調査は不要 |",
            "| localized | yes | src/feature.pyと関連テスト | tests/feature_test.py:20 | 再調査で局所差分を反映した |",
        )
        text = text.replace(
            "|---|---|---|---|\n\n## Requirements",
            "|---|---|---|---|\n| 将来の表示文言は統一するか | deferred | project-owner | FEATURE-010で判断する |\n\n## Requirements",
        )
        path.write_text(text, encoding="utf-8")

        validated = self.run_cli(root, "validate", "FEATURE-004")

        self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)

    def test_unresolved_blocking_question_is_rejected(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-005",
                "--title",
                "未決質問",
                "--intent",
                "判断待ちを検出する",
                "--basis",
                "reconstructed",
            ).returncode,
            0,
        )
        path = root / ".aidev/specs/FEATURE-005.md"
        complete_generated_spec(path)
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "|---|---|---|---|\n\n## Requirements",
                "|---|---|---|---|\n| 状態を公開するか | blocking | project-owner | |\n\n## Requirements",
            ),
            encoding="utf-8",
        )

        invalid = self.run_cli(root, "validate", "FEATURE-005")

        self.assertEqual(invalid.returncode, 1)
        self.assertIn("未解決のblocking質問", invalid.stdout)

    def test_manual_verification_requires_record_path_and_reason(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-006",
                "--title",
                "手動検証",
                "--intent",
                "手動検証計画を検査する",
                "--basis",
                "reconstructed",
            ).returncode,
            0,
        )
        path = root / ".aidev/specs/FEATURE-006.md"
        complete_generated_spec(path)
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "| AC-F006-01 | automated acceptance test | tests/feature_test.py | 状態遷移は決定的で自動実行できる |",
                "| AC-F006-01 | manual verification record | evidence/check.txt | |",
            ),
            encoding="utf-8",
        )

        invalid = self.run_cli(root, "validate", "FEATURE-006")

        self.assertEqual(invalid.returncode, 1)
        self.assertIn(".aidev/verification/配下", invalid.stdout)
        self.assertIn("自動化しない理由", invalid.stdout)

    def test_existing_basis_requires_an_existing_specification_source(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-007",
                "--title",
                "仕様ソース",
                "--intent",
                "仕様ソースの存在を検査する",
                "--basis",
                "existing",
            ).returncode,
            0,
        )
        complete_generated_spec(root / ".aidev/specs/FEATURE-007.md")
        (root / "README.md").unlink()

        invalid = self.run_cli(root, "validate", "FEATURE-007")

        self.assertEqual(invalid.returncode, 1)
        self.assertIn("実在するspecification_sources", invalid.stdout)

    def test_reconstructed_basis_accepts_evidence_without_formal_specification_source(self) -> None:
        root = self.make_project()
        profile = root / ".aidev/project/profile.yml"
        profile.write_text(
            profile.read_text(encoding="utf-8").replace(
                "specification_sources:\n  - README.md\n  - docs/",
                "specification_sources:",
            ),
            encoding="utf-8",
        )
        created = self.run_cli(
            root,
            "change",
            "FEATURE-008",
            "--title",
            "仕様再構成",
            "--intent",
            "実装証拠から仕様を再構成する",
            "--basis",
            "reconstructed",
        )
        self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
        complete_generated_spec(root / ".aidev/specs/FEATURE-008.md")

        validated = self.run_cli(root, "validate", "FEATURE-008")

        self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)

    def test_reconstructed_basis_rejects_unclassified_evidence(self) -> None:
        root = self.make_project()
        self.assertEqual(
            self.run_cli(
                root,
                "change",
                "FEATURE-009",
                "--title",
                "証拠分類",
                "--intent",
                "再構成根拠を検査する",
                "--basis",
                "reconstructed",
            ).returncode,
            0,
        )
        path = root / ".aidev/specs/FEATURE-009.md"
        complete_generated_spec(path)
        path.write_text(
            path.read_text(encoding="utf-8")
            .replace("src/feature.py:10", "reference-one")
            .replace("tests/feature_test.py:1", "reference-two"),
            encoding="utf-8",
        )

        invalid = self.run_cli(root, "validate", "FEATURE-009")

        self.assertEqual(invalid.returncode, 1)
        self.assertIn("コード、テスト、実行結果、または人間判断", invalid.stdout)


if __name__ == "__main__":
    unittest.main()
