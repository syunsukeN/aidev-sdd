# Medium Feature Changeワークフロー

RC4.1で実装・検証する唯一のワークフローです。役割を分けることは、3つのAgentを同時に動かすことではありません。同じモデルを別セッションで使うこともできます。

## 全体の流れ

```text
要求
  -> aidev change（discovery）
  -> Specification Loop
  -> Feature Change Spec
  -> aidev validate（ready_for_approval）
  -> Verifier: spec_gate
  -> 人間: aidev approve（approved）
  -> Work Item分解と検証設計
  -> Planner: Implementation Plan
  -> Verifier: 自動テストまたはVerification Record
  -> Implementer
  -> 自動検証
  -> Verifier: change_gate
  -> 人間レビューと手動動作確認
  -> Task Closure Note
  -> 必要な場合だけProject Learning Candidate
```

## 1. Feature Change Spec

入力：曖昧な要求、既存仕様、リポジトリから確認した事実、人間の判断。

出力：Requirement IDとAC-IDがプロジェクト内で重複しない、承認済みFeature Change Spec。

最初にSpecification Basisを決めます。

- `existing`：信頼できる現行仕様を基準に差分を定義できる。
- `hybrid`：現行仕様を基準にしつつ、実装・テスト・運用証拠から不足を補う。
- `reconstructed`：信頼できる現行仕様がなく、観測した挙動と人間の判断から仕様を再構成する。

Basisは情報量ではなく、何を正しさの基準にできるかで選びます。実装がそう動くという事実だけで、期待仕様とは判断しません。

### Specification Loop

1. 要求に関係する仕様、実装、テスト、履歴を調査する。
2. Observed Behaviorと証拠、Expected Behaviorとの差、未決事項を人間へ提示する。
3. 判断が必要な質問をする。Facts、Decisions、Assumptionsを混ぜない。
4. 回答を受けたら、`answer_impact`を`none`、`localized`、`material`から判定する。
5. `none`なら理由を記録して再調査を省略する。`localized`または`material`なら、影響する仕様、実装、テストだけを再調査する。
6. 新しい証拠による差分と残る質問を提示し、blocking事項がなくなるまで繰り返す。

`answer_impact`と再調査は、`none`なら`no`、`localized`または`material`なら`yes`の組み合わせにします。`none`では不要理由を、その他では再調査範囲と新しい証拠を記録します。`pending`のままGateへ進めません。

回答はそのまま事実として転記せず、まず影響を判定します。影響がある場合だけ差分を再調査してSpecと証拠の整合性を確認します。Observed Behaviorには確認済みの事実だけ、Expected Behaviorには承認された判断だけを書き、未確認事項はAssumptionsへ残します。

終了条件：

- Objective、Scope、Out of Scopeが明確である。
- Specification Basisと、その根拠が明確である。
- Observed BehaviorとExpected Behaviorが分離され、Observed BehaviorとFactsに具体的な証拠参照がある。
- Facts、Decisions、Assumptionsが証拠付きで分離されている。
- 回答の影響判定と、必要な場合の差分再調査がSpecification Loopに記録されている。
- blockingの質問が解決し、non-blockingまたはdeferredには解決内容か先送り先がある。
- ACがテスト可能である。
- Verification Strategyが全ACを扱い、自動テストのパス、または自動化しない理由とVerification Record予定パスがある。
- リスクが`medium`として記録されている。

要求、AC、Scope、リスクが不明または変更されたらここへ戻ります。

内容と構造が揃ったら`aidev validate FEATURE-ID`を実行します。このコマンドは検査成功時に状態を`ready_for_approval`へ変更します。

## 2. `spec_gate`と人間承認

Verifierを新しいセッションで実行します。Implementation Planや実装コードは渡しません。

終了条件：blocking指摘がなくなり、Project Profileの`decision_makers`に含まれる人間がSpec契約を確認し、`aidev approve FEATURE-ID --by DECISION-MAKER`を実行する。

承認後は`status: approved`、`approved_by`、`approved_at`、`approved_revision`がSpecに記録されます。承認対象の内容が変わるとrevision検査が失敗するため、Specを`discovery`へ戻して再承認します。AI自身を人間承認者として記録しません。`approved_by`は承認記録であり、本人認証ではありません。

挙動の不足や矛盾があればFeature Change Specへ戻ります。

## 3. Work Itemと検証設計

技術レイヤー単位やACごとに機械的分割せず、独立して実装・検証できる縦の変更単位へ分けます。

出力：

- 全ACが少なくとも1つのWork Itemへ割り当てられている。
- 各Work Itemに1つの目的、Scope、Out of Scope、依存関係、検証対応がある。
- 安全を守る横断条件が、保護対象の挙動と同時に提供される。
- 循環依存や曖昧な検証責任がない。

Work Itemを独立実装・検証できない場合は分解へ戻ります。

## 4. Implementation Plan

Plannerがコードを編集せずリポジトリを調査し、Work Item内の計画を記入します。

終了条件：Spec契約を変更せず、Existing Design、Expected Changes、Execution Order、Verification、Risks and Uncertaintiesが示されている。

計画の誤りはWork Itemへ戻します。契約変更が必要ならSpecへ戻します。

## 5. 検証ファースト

Verifierの`acceptance_test`を新しいセッションで実行します。

各ACについて、まず自動化可能な最小の受入・契約・統合テストを選びます。ブラウザ外部状態、物理機器、法的判断などの理由で自動化できない場合は、`.aidev/verification/`へVerification Recordを作り、理由、前提、再現手順、期待する証拠、結果を記録します。「目視で確認する」だけでは検証計画になりません。

終了条件：

- 自動テストまたはVerification RecordがAC-IDを参照する。
- 全ACに検証参照がある。
- 自動化するACでは、新しいテストが実装前に失敗する。
- 失敗理由が未実装の挙動であり、構文、環境、セットアップ不良ではない。
- 自動化しないACでは、その理由と人間が再現できる証拠取得手順がある。
- 自動化しないACの実行後は、Verification Recordが`status: completed`、`result: passed`となり、実行者、実行日時、対象revision、具体的な証拠を持つ。`planned`、`not_run`、`failed`は完了証拠として扱わない。

契約が誤っていればSpec、検証境界が誤っていればWork Item、失敗方法が誤っていればテストへ戻ります。

## 6. 実装

Implementerへ承認済み成果物と失敗中のテストを渡します。

終了条件：

- 担当ACのテストが成功する。
- 対象プロジェクトのBuild、Lint、Type Check、Testが必要に応じて成功する。
- 大きな計画逸脱がPlan Amendmentsで説明されている。
- 未解決のScope変更やリスク上昇がない。

通常のテスト失敗は実装へ戻します。Scope、契約、依存関係、データモデル、リスクが変わる場合は止まって再計画します。

## 7. `change_gate`

Verifierを別の新しいセッションで実行します。

終了条件：

- 全ACに証拠付きの判定がある。
- blockingとなる不一致、不足テスト、危険な途中状態、Scope外変更がない。
- 検証証拠を確認できる。

指摘内容に応じてSpec、Work Item、テスト、Implementerへ戻ります。

## 8. 人間レビューと手動動作確認

人間が業務上の意図、重要な指摘、実際の挙動を確認します。AIの自己申告だけでは完了できません。

終了条件：人間が変更を承認する、または前工程へ戻す。

## 9. Task Closure Note

Spec、Work Item、対象リビジョン、検証、実際の変更、計画差分、指摘、未解決事項を参照するClosureを1つ作ります。

証拠と一致しなければClosure Noteを修正します。

## 10. 任意のProject Learning Candidate

再利用できるプロジェクト改善がある場合だけ、別の候補を作ります。毎回無理に学びを作りません。正式採用には、後で人間の確認が必要です。
