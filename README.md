# AI Development Framework

CodexとClaudeで同じ開発契約を使い、要求から検証までを追跡するための小さな実験用フレームワークです。現在の版は `0.1.0-rc.2` です。

人間が読む説明は日本語を基本にします。YAMLキー、ID、ファイル名、Skill名、コマンドなど、機械が安定して参照する名前は英語で固定します。

## 今回のゴール

小さなmediumリスクの機能変更を、次の順番で一周できるか実プロジェクトで確かめます。

```text
曖昧な要求
  → Feature Change Spec
  → spec_gate
  → Work ItemとImplementation Plan
  → 先に失敗する受入テスト
  → 実装
  → 機械検証
  → change_gate
  → 人間レビュー
  → Task Closure Note
```

ここでいう「契約」とは、次の工程へ渡す入力、期待する出力、完了条件、問題があったときの戻り先です。モデルが「完了した」と言うこと自体は証拠にしません。

## RC2が持つ責任

- Feature Change Spec、Work Item、Closureの最小テンプレート
- Planner、Implementer、Verifierという3つの役割契約
- mediumリスクの一気通貫ワークフロー
- CodexとClaude向けの薄い入口と共通Skill
- ファイルとAC参照のつながりを確認するdoctor
- 実プロジェクトでの評価チェックリスト

高機能CLI、自動更新、自動マージ・デプロイ、複雑な複数Agent制御、low/high運用の実証は責任外です。

## リポジトリ構成

```text
core/          共通ワークフロー、役割、安全ルール
templates/     プロジェクトが作る成果物のひな形
skills/        CodexとClaudeで共有する作業手順
adapters/      各ツールから共通部分へ入る薄い接続
distribution/ 手動導入する設定と管理ブロック
scripts/       構造検査
eval/          RC2の成功条件
docs/          導入、更新、設計判断
```

## 導入

RC2は自動インストーラーを持ちません。[手動導入手順](docs/installation.md)に従い、対象プロジェクトへ固定版をコピーします。既存の`AGENTS.md`と`CLAUDE.md`は置き換えず、専用の管理ブロックだけを追加します。

導入後に実行します。

```bash
./scripts/doctor /path/to/target-project
```

更新は[更新手順](docs/update.md)、検証は[RC2チェックリスト](eval/rc2-checklist.md)、判断の背景は[設計ログ](docs/DESIGN_LOG.md)を参照してください。

## Skillの配置

正本は`skills/universal/`です。対象プロジェクトでは同じSkillフォルダを次の両方へコピーします。

```text
.agents/skills/  Codex用
.claude/skills/  Claude用
```

RC2では同期の単純さを検証するため、生成処理は導入しません。

## 公式仕様へのリンク

- [Codex: AGENTS.md](https://developers.openai.com/codex/guides/agents-md/)
- [Codex: Agent Skills](https://developers.openai.com/codex/skills/)
- [Claude Code: memory and CLAUDE.md](https://code.claude.com/docs/en/memory)
- [Claude Code: skills](https://code.claude.com/docs/en/slash-commands)
