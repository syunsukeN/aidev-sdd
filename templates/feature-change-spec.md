---
schema_version: 2
id: FEATURE-001
title: 変更内容を表すタイトルへ置き換える
status: discovery
risk_level: medium
specification_basis: hybrid
approved_by: null
approved_at: null
approved_revision: null
---

# Feature Change: タイトルへ置き換える

## Background

この変更を検討する理由を書きます。

## Objective

ユーザーまたはシステムから見えるゴールを、1〜2文で書きます。

## Specification Basis

`existing`、`hybrid`、`reconstructed`のいずれかを選び、Project Profileの`specification_sources`を使って選択理由と根拠を書く。

- `existing`：信頼できる現行仕様があり、それを変更の基準にできる。
- `hybrid`：現行仕様はあるが、実装や運用上の挙動から補う必要がある。
- `reconstructed`：信頼できる現行仕様がなく、観測した挙動と人間の判断から再構成する。

- basis: `hybrid`
- rationale: 調査して確定した選択理由へ置き換える。
- sources: 実在する仕様ソース、または再構成に使ったコード・テスト・実行結果・人間判断を列挙する。

## Observed Behavior

- behavior: 未調査。現在確認できる挙動へ置き換える。
- evidence: replace-with-observation-reference

## Expected Behavior

この変更後に期待する挙動を書きます。Observed Behaviorとの差が分かるようにします。

## Evidence Classification

### Facts

- fact: 確認した事実を記録する。
- evidence: replace-with-fact-reference

### Decisions

- Project Profileの判断者が決めた内容と理由

### Assumptions

- まだ事実として確認できない仮定、影響、解消方法

## Specification Loop

| iteration | trigger | findings | answer_impact | re_investigation_required | re_investigation_scope | new_evidence | result |
|---|---|---|---|---|---|---|---|
| 1 | initial_request | 初回調査結果 | pending | pending | pending | pending | 質問または暫定差分 |
| 2 | human_answer | 回答内容 | pending | pending | pending | pending | 理由または再調査差分 |

回答ごとに影響を判定します。`answer_impact: none`なら`re_investigation_required: no`とし、再調査欄を`not_required`にして理由を`result`へ記録します。`localized`または`material`なら`yes`とし、再調査範囲と新しい証拠を記録します。`pending`行は承認できません。

## Scope

- 今回含める挙動

## Out of Scope

- 今回は含めない挙動

## Open Questions

| question | classification | decision_maker | resolution |
|---|---|---|---|
| 解決するか行を削除する | `blocking`、`non_blocking`、`deferred` | Project Profileの判断者 | 決定、仮定、先送り先 |

## Requirements

### REQ-F001-01

実装方法を含めず、1つの要求を書きます。

## Acceptance Criteria

### AC-F001-01

入力、結果、エラー、状態、権限、性能など、外から確認できる正しい挙動を書きます。

## Verification Strategy

| AC ID | 検証方法 | 証拠の保存先 | 補足 |
|---|---|---|---|
| AC-F001-01 | automated or verification record | replace-with-path | 自動化可能性を先に評価する |

## Risk Summary

- 挙動が誤っていた場合の影響
- 認可、データ、互換性、性能、復旧に関する注意
