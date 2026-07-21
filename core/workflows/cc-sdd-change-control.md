# cc-sdd Change Controlワークフロー

## 責任境界

cc-sddをDiscovery、仕様作成、設計、タスク分解、実装、レビューの実行エンジンとする。AIDev SDDはその成果物を複製せず、根拠、承認、証拠、Closureだけを管理する。

## 1. Validate

cc-sddの単一Specに`requirements.md`、`design.md`、`tasks.md`を生成する。Project ProfileでSpecification Basis、仕様ソース、判断者を設定し、`aidev validate <spec>`を実行する。

終了条件：成果物が構造検査を通り、全RequirementにAcceptance CriteriaとTask参照があり、Change Control記録が`ready_for_approval`である。各Acceptance Criteriaの`provenance.json`に由来の種類と解決可能な参照元がある。

## 2. Human Approval

Project Profileの`decision_makers`に含まれる人間が3成果物とClaim Provenanceを直接レビューし、`aidev approve <spec> --by <human>`を実行する。Claim Provenanceを直した場合は先に再validateする。

終了条件：承認者、承認日時、SpecとClaim Provenanceの承認revisionが記録される。`approved_by`は本人認証ではないため、必要なら署名付きコミットや認証済みPRレビューと組み合わせる。

## 3. cc-sdd Implementation

承認済みSpecをcc-sddで実装する。タスクの完了チェックは承認revisionを変えない。要求、設計、タスクの意味内容を変える必要が出た場合は実装を止め、再validateと再承認へ戻る。

終了条件：必須タスクが完了し、対象プロジェクトの機械チェックが成功している。

## 4. Verification Record

Requirement NのM番目のAcceptance Criteriaを`N.M`としてVerification Recordから参照する。自動テストも含め、何をいつ、誰が、どのrevisionで実行し、どこに証拠があるかを記録する。

終了条件：全Acceptance Criteriaが`completed`かつ`passed`の記録で覆われ、証拠参照が解決できる。

## 5. Closure

`aidev close <spec>`を実行する。承認revision、タスク完了、Verification Recordを再検査し、すべて成功した場合だけClosure Noteを生成する。

失敗した場合はClosureを作らず、revision変更は承認、未完了タスクは実装、証拠不足は検証へ戻る。

## 6. Attestation

`aidev attest <spec>`を実行し、仕様、由来、承認、検証証拠、ClosureをChange Packetへまとめる。Verification Recordの`source_revision`は検証したGit commitを指す必要がある。

終了条件：全収録ファイルにSHA-256があり、claimから証拠まで追跡でき、検証対象commit以降に実装変更がない。非Git環境の例外は検証目的の`--allow-unversioned`だけとする。

## 7. Re-verification

共有・保管・監査時に`aidev verify-attestation <spec>`を実行する。Manifest自身と収録ファイルを再計算し、不一致ならChange Packetを信頼しない。外部参照は内容を固定できないため警告として残し、参照先を別途確認する。
