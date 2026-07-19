---
schema_version: 1
id: FEATURE-001
title: 変更内容を表すタイトルへ置き換える
status: draft
risk_level: medium
specification_basis: hybrid
---

# Feature Change: タイトルへ置き換える

## Background

この変更を検討する理由を書きます。

## Objective

ユーザーまたはシステムから見えるゴールを、1〜2文で書きます。

## Specification Basis

`existing`、`hybrid`、`reconstructed`のいずれかを選び、選択理由と根拠を書く。

- `existing`：信頼できる現行仕様があり、それを変更の基準にできる。
- `hybrid`：現行仕様はあるが、実装や運用上の挙動から補う必要がある。
- `reconstructed`：信頼できる現行仕様がなく、観測した挙動と人間の判断から再構成する。

## Observed Behavior

現在確認できる挙動だけを、その証拠と一緒に書きます。期待や提案を混ぜません。

## Expected Behavior

この変更後に期待する挙動を書きます。Observed Behaviorとの差が分かるようにします。

## Evidence and Reasoning

### Facts

- リポジトリ、実行結果、文書、利用者報告から確認できた事実と証拠

### Decisions

- 人間または権限を持つ判断者が決めた内容と理由

### Assumptions

- まだ事実として確認できない仮定、影響、解消方法

## Specification Loop

| 回 | 契機 | 調査範囲 | 新しい証拠 | Specへの影響 |
|---|---|---|---|---|
| 1 | 初回要求 | 関連する仕様、実装、テスト、履歴 | 確認した事実 | 質問または暫定差分 |
| 2 | 回答後の再調査 | 回答が影響する範囲 | 追加で確認した事実 | 更新した差分 |

## Scope

- 今回含める挙動

## Out of Scope

- 今回は含めない挙動

## Decisions

- 決定内容と短い理由

## Open Questions

| 質問 | 分類 | 判断者 | 解決内容 |
|---|---|---|---|
| 解決するか行を削除する | `blocking`、`non_blocking`、`deferred` | 人間または役割 | 決定、仮定、先送り先 |

## Requirements

### REQ-F001-01

実装方法を含めず、1つの要求を書きます。

## Acceptance Criteria

### AC-F001-01

入力、結果、エラー、状態、権限、性能など、外から確認できる正しい挙動を書きます。

## Verification Strategy

| AC ID | 検証方法 | 証拠の保存先 | 補足 |
|---|---|---|
| AC-F001-01 | 自動テスト、または自動化できない理由を伴う手動確認 | テストパス、または`.aidev/verification/`配下の記録 | この方法を選ぶ理由 |

## Risk Summary

- 挙動が誤っていた場合の影響
- 認可、データ、互換性、性能、復旧に関する注意
