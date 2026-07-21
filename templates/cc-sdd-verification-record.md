---
schema_version: 1
id: VERIFY-001
feature_spec: replace-with-cc-sdd-spec-name
acceptance_criteria:
  - 1.1
status: planned
result: not_run
executed_by: replace-with-name
executed_at: replace-with-iso8601
source_revision: replace-with-commit-or-revision
evidence:
  - replace-with-existing-path-or-external-reference
---

# Verification Record: 確認内容へ置き換える

## Method

自動テスト、CI、または手動確認の方法と、この方法でAcceptance Criteriaを十分に確認できる理由を書く。

## Preconditions

- 確認前に必要な状態

## Procedure

1. 人間が再現できる実行手順を書く。

## Result

- 実行前は`status: planned`、`result: not_run`のままにする。
- 成功時だけ`status: completed`、`result: passed`へ更新する。
- `executed_by`、タイムゾーン付き`executed_at`、`source_revision`を具体値にする。
- `evidence`には実在するローカルパス、または`https:`、`run:`、`ci:`、`git:`参照を書く。
- 失敗時は`status: completed`、`result: failed`として証拠を残し、前工程へ戻す。
