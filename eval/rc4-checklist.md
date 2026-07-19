# AIDev SDD RC4評価チェックリスト

## ゴール

Feature Changeの開始から人間承認までを薄いCLIで追跡し、回答影響に応じたSpecification LoopとRC4構造検査を実プロジェクトで評価します。

## CLIと状態

- [ ] `aidev change`が`discovery`状態のRC4 Specを作った。
- [ ] `aidev status`がFeature ID、状態、承認revisionを表示した。
- [ ] `aidev validate`がRC4構造を検査し、成功時だけ`ready_for_approval`へ進めた。
- [ ] `aidev approve`がProject Profileにない判断者を拒否した。
- [ ] 人間承認後に`approved_by`、`approved_at`、`approved_revision`が記録された。
- [ ] 承認後にSpecを変更すると、CLIとDoctorがrevision不一致を検出した。

## Specification Loop

- [ ] `specification_sources`から初回調査の根拠を選んだ。
- [ ] Observed BehaviorとExpected Behavior、FactsとDecisionsとAssumptionsを分離した。
- [ ] 回答ごとに`answer_impact`を`none`、`localized`、`material`から判定した。
- [ ] `none`では再調査しない理由を記録した。
- [ ] `localized`または`material`では、影響する範囲だけ差分再調査した。
- [ ] Feature Specに重複するトップレベル`Decisions`がない。

## Doctorと導入

- [ ] Doctorがschema version、状態、Basis、必須セクション、Requirement、ACを検査した。
- [ ] Doctorが仕様ソース、判断者、承認記録、承認revisionを検査した。
- [ ] Installerが`scripts/aidev`とRC4テンプレートを固定スナップショットへ含めた。
- [ ] `check-installation`がFeature成果物なしで成功した。

## 自動検証

- [ ] ローカルのPython構文検査が成功した。
- [ ] 全単体テストが成功した。
- [ ] GitHub Actionsで同じ構文検査と単体テストが成功した。

## 人間の負担

- [ ] 次回もそのまま使いたい。
- [ ] 具体的な修正後なら使いたい。
- [ ] 負担が大きく、次回は使いたくない。
