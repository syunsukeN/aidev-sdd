<!-- aidev-managed:start version=0.3.0-rc.1 -->

## AIDev SDD

ゴール：cc-sddのSpec作成・実装フローへ、根拠、revision単位の人間承認、検証証拠、Closureを追加する。

- プロジェクト固有指示を、通常のフレームワーク規約より優先する。
- プロジェクトルールは`.aidev/framework/core/policies/safety-baseline.md`を厳しくできるが、弱めることはできない。
- cc-sddの単一Specでは`.aidev/framework/core/workflows/cc-sdd-change-control.md`を使用する。
- `.agents/skills/`に導入されたタスク固有Skillを使用する。
- `.kiro/specs/<feature>/requirements.md`、`design.md`、`tasks.md`を仕様と実装計画の正本にする。
- `scripts/aidev validate/approve/close/attest`でChange Controlの状態とChange Packetを記録する。
- 調査結果を提示し、回答の影響を判定して、必要な場合だけ差分再調査する。
- placeholder、未解決のblocking質問、曖昧な検証計画が残るSpecを承認しない。
- 承認済みrevisionと検証計画が準備できるまでcc-sddの実装を開始しない。
- 全Acceptance Criteriaを覆う完了済みVerification RecordなしにClosureしない。
- Closure後はChange Packetを生成し、共有前に`verify-attestation`で収録ファイルを検査する。
- Scope、契約、依存関係、リスク、本番操作の権限が変わる場合は停止する。

<!-- aidev-managed:end -->
