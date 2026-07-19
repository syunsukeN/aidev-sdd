# AIDev SDD RC4.1評価チェックリスト

## ゴール

構造だけ整った未確定Specを承認できず、調査・対話・検証設計が具体化したSpecだけが承認待ちへ進むことを評価します。

## 未確定状態の拒否

- [ ] `aidev change`直後のSpecが`validate`に失敗し、`discovery`のまま残った。
- [ ] Observed BehaviorとFactsに具体的な証拠参照がなければ失敗した。
- [ ] `pending`、`未調査`、`replace-with-`などの対象セクション内placeholderが失敗した。
- [ ] 未解決の`blocking`質問が失敗した。
- [ ] `non_blocking`と`deferred`は、解決内容または先送り先がある場合だけ成功した。

## Specification Loop

- [ ] `none`と`no`、`localized`または`material`と`yes`の組み合わせだけが成功した。
- [ ] `none`では再調査不要の理由が記録された。
- [ ] `localized`と`material`では再調査範囲と新しい証拠が記録された。
- [ ] 回答後の行に`pending`が残ると失敗した。

## 検証計画と仕様ソース

- [ ] 全ACに自動テストの予定パス、またはVerification Recordの予定パスがある。
- [ ] Verification Recordを選んだACに自動化しない理由がある。
- [ ] `existing`と`hybrid`で実在する仕様ソースが1つもなければ失敗した。
- [ ] `reconstructed`でコード、テスト、実行結果、人間判断の調査証拠がなければ失敗した。

## CLI、Doctor、文書

- [ ] CLIとDoctorが同じschema version 2検査を実行した。
- [ ] framework versionを上げてもschema version 2の厳格検査が有効だった。
- [ ] `validate`が成功時に`ready_for_approval`へ変更することをhelpとREADMEで確認した。
- [ ] `approved_by`が承認記録であり本人認証ではないとREADMEに明記されている。

## 自動検証

- [ ] Python構文検査が成功した。
- [ ] 全単体テストが成功した。
- [ ] GitHub Actionsで同じ検査が成功した。
