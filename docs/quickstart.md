# cc-sdd Change Control Quickstart

## 前提

- 対象プロジェクトにcc-sddが導入されている
- cc-sddで単一Specの`requirements.md`、`design.md`、`tasks.md`が生成されている
- AIDev SDD Installerを実行済みである
- `.aidev/project/profile.yml`の`specification_sources`と`decision_makers`を設定済みである

以下ではcc-sdd Spec名を`account-lock`、承認者を`project-owner`とします。

## 1. cc-sdd成果物を検査する

```bash
./.aidev/framework/scripts/aidev --project . validate account-lock
```

成功すると次が作成されます。

```text
.aidev/change-control/account-lock/approval.json
```

この時点の状態は`ready_for_approval`です。Specification BasisはProject Profileの既定値を使用します。正式仕様がなくコードやテストから再構成した場合は、明示的に指定できます。

```bash
./.aidev/framework/scripts/aidev --project . \
  validate account-lock --basis reconstructed
```

## 2. 人間承認を記録する

人間がcc-sddの3成果物をレビューした後に実行します。

```bash
./.aidev/framework/scripts/aidev --project . \
  approve account-lock --by project-owner
```

承認者は`.aidev/project/profile.yml`の`decision_makers`に必要です。承認対象のrevision、承認者、承認日時が`approval.json`へ記録されます。

## 3. cc-sddで実装する

通常のcc-sddフローで実装します。cc-sddが`tasks.md`のチェックボックスを`[x]`へ更新しても承認revisionは変わりません。

要求、設計、タスク本文、境界、依存関係を変更した場合はrevision不一致になります。その場合は変更理由をレビューし、もう一度`validate`と`approve`を行ってください。

状態は次で確認できます。

```bash
./.aidev/framework/scripts/aidev --project . status account-lock
```

## 4. 検証証拠を記録する

テンプレートをコピーし、Specごとのディレクトリへ置きます。

```bash
mkdir -p .aidev/verification/account-lock
cp .aidev/framework/templates/cc-sdd-verification-record.md \
  .aidev/verification/account-lock/VERIFY-001.md
```

最低限、次を具体値へ変更します。

```yaml
feature_spec: account-lock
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
```

複数のVerification RecordでAcceptance Criteriaを分担しても構いません。全ACが少なくとも1つの成功記録で覆われる必要があります。

## 5. Closureする

```bash
./.aidev/framework/scripts/aidev --project . close account-lock
```

成功すると`.aidev/closures/account-lock.md`が作成され、Change Control状態が`closed`になります。

次の場合はClosureを作らず停止します。

- 承認後に要求・設計・タスクの意味内容が変わった
- 必須タスクが未完了である
- Verification Recordがない、未実行、失敗、または証拠参照が解決できない
- Acceptance Criteriaの一部が証拠で覆われていない
