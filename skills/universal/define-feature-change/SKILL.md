---
name: define-feature-change
description: 曖昧な機能要求を、レビュー可能なFeature Change Specへ整理する。実装前に挙動、Scope、Acceptance Criteria、検証方法、リスクについて人間とAIで合意するときに使う。
---

# Feature Changeを定義する

## ゴール

実装方法を決めすぎず、人間とAIが「何を満たせば正しいか」を同じように判断できるFeature Change Specを1つ作ります。

## 最初に読むファイル

プロジェクトルートから、存在する次の導入済みファイルを読みます。

- `.aidev/framework/core/workflows/medium-feature-change.md`
- `.aidev/framework/core/policies/safety-baseline.md`
- `.aidev/framework/core/policies/risk-levels.md`
- `.aidev/framework/templates/feature-change-spec.md`
- `.aidev/project/profile.yml`

フレームワークリポジトリ自体を開発している場合は、`core/`と`templates/`の対応ファイルを使います。

## 手順

1. `scripts/aidev change`で`discovery`状態のFeature Changeを作り、信頼できる現行仕様の有無からSpecification Basisを選ぶ。
2. 要求に関係する仕様、実装、テスト、履歴を調査する。`existing`と`hybrid`では実在する仕様ソースを、`reconstructed`ではコード、テスト、実行結果、人間判断の証拠を残す。
3. Observed Behaviorと証拠、Expected Behaviorとの差、未決事項を実装前に人間へ提示する。
4. 確認済みのFacts、人間のDecisions、Assumptions、未決事項を分ける。
5. blockingとなる判断を一度に1つずつ質問する。用語を簡単に説明し、その場のゴールを示す。
6. 回答を受けたら影響を`none`、`localized`、`material`から判定する。`none`なら`no`と不要理由を記録し、それ以外なら`yes`、再調査範囲、新しい証拠を記録する。
7. blocking事項がなくなるまで提示、質問、影響判定、必要な再調査を繰り返し、Specification Loopへ記録する。
8. Background、Objective、Observed Behavior、Expected Behavior、Scope、Out of Scopeを書く。
9. Requirementと外から確認できるACを、プロジェクト内で重複しないID付きで書く。
10. 全ACへ検証方法を割り当てる。自動テストはテストパスを指定し、自動化できないACは理由と`.aidev/verification/`の記録予定パスを指定する。
11. リスクと不確実性を記録する。安全基準を弱めない。
12. placeholder、`pending`、未解決のblocking質問がないことを確認する。`scripts/aidev validate`は成功時に`ready_for_approval`へ変更するため、その後に独立`spec_gate`と人間の`aidev approve`を完了し、`approved`になるまでImplementation Planやコード変更へ進まない。

## 必要な出力

Project Profileの`paths.specs`へ、Feature Change Specテンプレートを使って1つ保存します。

次を満たした場合だけ`spec_gate`へ進めます。

- blockingの質問が解決している。
- Specification Basisと根拠がある。
- Observed Behavior、Expected Behavior、Facts、Decisions、Assumptionsが分離されている。
- 回答の影響判定と、必要な場合の差分再調査が記録されている。
- Project Profileの判断者による`approved_by`、`approved_at`、`approved_revision`がある。
- ScopeとOut of Scopeが矛盾していない。
- 全ACが外から確認でき、テスト可能である。
- 全ACに自動テストまたはVerification RecordのVerification Strategyがある。
- Requirement IDとAC-IDが重複していない。
- リスクに理由がある。

## 注意事項

- 不足しているプロダクト判断を作り上げない。
- 観測した実装挙動を、そのまま期待仕様と扱わない。
- 質問前の調査を省略せず、回答後は影響判定なしに再調査の要否を決めない。
- 不確実性を自信のある文章の中へ隠さない。
- ファイル単位の実装手順や詳しいコード設計を書かない。
- 同じ要求を少しずつ変えて複数ACへ重複させない。
- AIの承認を人間の承認として扱わない。
