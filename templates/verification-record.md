---
schema_version: 1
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

# Verification Record: 確認内容へ置き換える

## Why Automation Is Not Practical

自動化できない具体的な制約と、代替となる手動確認が十分な理由を書く。

## Preconditions

- 確認前に必要な状態

## Procedure

1. 人間が再現できる確認手順を書く。

## Expected Evidence

- 期待する結果と保存する証拠

## Result

- 実際の結果、観測内容、期待との差を書く。
- 実行前はfrontmatterを`status: planned`、`result: not_run`のままにする。
- 成功時だけ`status: completed`、`result: passed`へ更新し、実行者、実行日時、対象revision、証拠を具体値へ置き換える。
- 失敗時は`status: completed`、`result: failed`とし、証拠を残して前工程へ戻す。
