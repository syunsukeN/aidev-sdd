# RC3評価チェックリスト

## ゴール

仕様の発見から検証までを証拠付きで反復でき、Installerが既存プロジェクトを安全に扱えるかを判断します。

## Specification BasisとLoop

- [ ] `existing`、`hybrid`、`reconstructed`のBasisを証拠に基づいて選んだ。
- [ ] 質問前に既存仕様、実装、テスト、履歴を調査した。
- [ ] Observed Behaviorと証拠、Expected Behaviorとの差を人間へ提示した。
- [ ] Facts、Decisions、Assumptionsを分けて記録した。
- [ ] 人間の回答後に影響範囲を再調査し、新しい差分を提示した。
- [ ] blocking事項がなくなるまでSpecification Loopを繰り返した。
- [ ] 独立した`spec_gate`がBasis、証拠分類、質問、ACを確認した。

## 検証ファースト

- [ ] 全ACを少なくとも1つのWork Itemへ割り当てた。
- [ ] 自動化可能なACには、実装前に意図した理由で失敗するテストがある。
- [ ] 自動化できないACには、理由と再現可能な手順を持つ`.aidev/verification/`の記録がある。
- [ ] 全ACがテスト、または完了・成功状態と具体的な実行証拠を持つVerification Recordから参照されている。
- [ ] 実装後にProject Profileの機械検査が成功した。
- [ ] `change_gate`と人間レビューの証拠をTask Closure Noteへ記録した。
- [ ] Closure後に`doctor`が成功した。

## Installer

- [ ] 空の対象プロジェクトへ導入できた。
- [ ] 既存`AGENTS.md`と`CLAUDE.md`の管理ブロック外が一字も変わらなかった。
- [ ] 同じ版を再導入して内容差分が発生しなかった。
- [ ] 壊れたマーカーで、他ファイルへ書き込む前に停止した。
- [ ] 複数の管理ブロックで停止した。
- [ ] 導入後に手動変更した管理ブロックを上書きせず停止した。
- [ ] Feature成果物がない導入直後に`check-installation`が成功した。

## 人間の負担

1つ選び、最も大きな負担を書きます。

- [ ] 次回もそのまま使いたい。
- [ ] 具体的な修正後なら使いたい。
- [ ] 負担が大きく、次回は使いたくない。

各指摘へ、工程、証拠、重要度、回避方法、反映候補、プロジェクト固有かフレームワーク共通かを記録します。
