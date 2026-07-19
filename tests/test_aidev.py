from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path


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
            path.read_text(encoding="utf-8").replace("設定を変更する", "別の設定を変更する", 1),
            encoding="utf-8",
        )
        changed = self.run_cli(root, "validate", "FEATURE-002")
        self.assertEqual(changed.returncode, 1)
        self.assertIn("approved_revision", changed.stdout)
        status = self.run_cli(root, "status", "FEATURE-002")
        self.assertIn("approved:revision_mismatch", status.stdout)


if __name__ == "__main__":
    unittest.main()
