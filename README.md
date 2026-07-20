# AIDev SDD

CodexとClaudeで同じ開発契約を使い、要求から検証までを追跡するための小さな実験用フレームワークです。現在の版は `0.1.0-rc.4.1` です。

人間が読む説明は日本語を基本にします。YAMLキー、ID、ファイル名、Skill名、コマンドなど、機械が安定して参照する名前は英語で固定します。

## 今回のゴール

小さなmediumリスクの機能変更を、次の順番で一周できるか実プロジェクトで確かめます。

```text
曖昧な要求
  → `aidev change`とSpecification Loop
  → Feature Change Spec
  → `aidev validate`
  → spec_gate
  → 人間承認と`aidev approve`
  → Work ItemとImplementation Plan
  → 自動テストまたはVerification Record
  → 実装
  → 機械検証
  → change_gate
  → 人間レビュー
  → Task Closure Note
```

ここでいう「契約」とは、次の工程へ渡す入力、期待する出力、完了条件、問題があったときの戻り先です。モデルが「完了した」と言うこと自体は証拠にしません。

## RC4.1が持つ責任

- Feature Change Spec、Work Item、Closureの最小テンプレート
- Planner、Implementer、Verifierという3つの役割契約
- mediumリスクの一気通貫ワークフロー
- CodexとClaude向けの薄い入口と共通Skill
- `change`、`status`、`validate`、`approve`を持つ薄いCLIとFeature Change状態管理
- 既存仕様と観測結果を区別し、回答の影響がある場合だけ再調査するSpecification Loop
- 判断者、承認時刻、承認対象revisionを固定する人間承認記録
- placeholder、未解決質問、調査記録、検証計画を内容単位で確認するSpec Gate
- 自動化できないACの理由と証拠を`.aidev/verification/`へ残す検証ファースト
- 既存プロジェクト指示を保護する冪等Installerと導入専用チェック
- ファイルとAC参照のつながりを確認するdoctor
- 実プロジェクトでの評価チェックリスト

自動更新、自動マージ・デプロイ、複雑な複数Agent制御、low/high運用の実証は責任外です。

## リポジトリ構成

```text
core/          共通ワークフロー、役割、安全ルール
templates/     プロジェクトが作る成果物のひな形
skills/        CodexとClaudeで共有する作業手順
adapters/      各ツールから共通部分へ入る薄い接続
distribution/ 導入する設定と管理ブロック
scripts/       CLIと構造検査
eval/          RCごとの成功条件
docs/          導入、更新、設計判断
```

## 導入

Installerは既存の`AGENTS.md`と`CLAUDE.md`を置き換えず、専用の管理ブロックだけを追加または更新します。

```bash
./scripts/install /path/to/target-project
./scripts/check-installation /path/to/target-project
```

壊れたマーカー、複数の管理ブロック、導入後に手動変更された管理ブロックを見つけた場合は、対象へ書き込む前に停止します。詳しくは[導入手順](docs/installation.md)を参照してください。

導入後に実行します。

```bash
./scripts/doctor /path/to/target-project
```

Feature Changeを開始します。

```bash
./scripts/aidev --project /path/to/target-project change FEATURE-001 \
  --title "変更タイトル" --intent "実現する挙動" --basis hybrid
./scripts/aidev --project /path/to/target-project validate FEATURE-001
./scripts/aidev --project /path/to/target-project approve FEATURE-001 --by project-owner
```

`validate`は検査だけでなく、成功した`discovery`のSpecを`ready_for_approval`へ変更します。生成直後のSpecには意図的にplaceholderが残るため、調査・質問・影響判定・検証設計を記録するまでは成功しません。

`existing`と`hybrid`ではProject Profileに指定した仕様ソースが少なくとも1つ実在する必要があります。`reconstructed`では正式仕様ソースがなくても開始できますが、コード、テスト、実行結果、または人間判断の調査証拠をSpecへ記録する必要があります。

`approved_by`は人間による承認の記録であり、コマンド実行者の本人認証を提供するものではありません。本人性が必要な運用では、署名付きGitコミットや認証済みPRレビューなどの外部証拠と組み合わせてください。

更新は[更新手順](docs/update.md)、検証は[RC4.1チェックリスト](eval/rc4-1-checklist.md)、判断の背景は[設計ログ](docs/DESIGN_LOG.md)を参照してください。

## Skillの配置

正本は`skills/universal/`です。対象プロジェクトでは同じSkillフォルダを次の両方へコピーします。

```text
.agents/skills/  Codex用
.claude/skills/  Claude用
```

Installerが導入・更新時にCanonical Skillを両方へコピーします。各Skillの正本は引き続き`skills/universal/`です。

## 公式仕様へのリンク

- [Codex: AGENTS.md](https://developers.openai.com/codex/guides/agents-md/)
- [Codex: Agent Skills](https://developers.openai.com/codex/skills/)
- [Claude Code: memory and CLAUDE.md](https://code.claude.com/docs/en/memory)
- [Claude Code: skills](https://code.claude.com/docs/en/slash-commands)
