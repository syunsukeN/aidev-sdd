# AIDev SDD

AIDev SDDは、[cc-sdd](https://github.com/gotalab/cc-sdd)による仕様作成とAI実装に、仕様根拠、人間承認、検証証拠、変更Closureを追加するChange Control拡張です。現在の版は`0.2.0-rc.1`です。

cc-sddをフォークせず、単一Specの次の成果物を正本として読み取ります。

```text
.kiro/specs/<feature>/
├── requirements.md
├── design.md
├── tasks.md
└── spec.json              # 存在する場合は生成状態も検査
```

人間が読む説明は日本語を基本にします。YAMLキー、ID、ファイル名、コマンドなど、機械が参照する名前は英語で固定します。

## 役割分担

| レイヤー | 責任 |
|---|---|
| cc-sdd | Discovery、Requirements、Design、Tasks、自律実装、レビュー、デバッグ |
| AIDev SDD | Specification Basis、revision固定の人間承認、Verification Record、Closure |

AIDev SDDは要求生成、設計生成、タスク分解、実装オーケストレーションを再実装しません。cc-sddが作った成果物を検査し、「何を承認したか」「何を証拠に完了としたか」を追跡します。

## MVPフロー

```text
cc-sddで単一Specを作成
  ↓
aidev validate <spec>
  ↓
aidev approve <spec> --by <human>
  ↓
cc-sddで実装（tasks.mdのチェックボックスを更新）
  ↓
Verification Recordを記録
  ↓
aidev close <spec>
```

`validate`は以下を検査し、成功時に`.aidev/change-control/<spec>/approval.json`を`ready_for_approval`で作成します。

- `requirements.md`、`design.md`、`tasks.md`が存在し空でない
- cc-sddテンプレートのplaceholderが残っていない
- Requirementが数値IDを持ち、番号付きAcceptance Criteriaがある
- `tasks.md`が全Requirementを参照する
- `spec.json`がある場合、JSONとして正しく3成果物がgeneratedである
- `existing`または`hybrid`のSpecification Basisに実在する仕様ソースがある

`approve`はProject Profileの`decision_makers`に含まれる人間だけを受け付け、承認対象revisionをSHA-256で固定します。`requirements.md`または`design.md`の変更、`tasks.md`の説明・境界・依存関係の変更はrevision不一致になります。実装進捗として行う`tasks.md`の`[ ]`から`[x]`への更新だけは意味変更として扱いません。

`close`は次をすべて満たす場合だけClosureを作成します。

- 現在のSpec内容が承認revisionと一致する
- `tasks.md`の必須タスクがすべて完了している
- 全Acceptance Criteriaが`completed`かつ`passed`のVerification Recordで覆われている
- Verification Recordに実行者、タイムゾーン付き日時、対象revision、解決可能な証拠参照がある

## 導入

最初にcc-sddを対象プロジェクトへ導入し、通常の手順でSpecを作成します。AIDev SDDはcc-sddを同梱しません。

このリポジトリのcheckoutまたはrelease archiveから実行します。

```bash
./scripts/install /path/to/target-project
./scripts/check-installation /path/to/target-project
```

Installerは既存の`AGENTS.md`と`CLAUDE.md`を置き換えず、専用の管理ブロックだけを追加または更新します。壊れたマーカー、複数ブロック、導入後に手動変更された管理ブロックを検出すると、対象へ書き込む前に停止します。

Project Profileを対象プロジェクトに合わせます。

```yaml
specification_sources:
  - README.md
  - docs/

decision_makers:
  - project-owner

paths:
  cc_sdd_specs: .kiro/specs
  change_controls: .aidev/change-control
  closures: .aidev/closures
  verification: .aidev/verification

cc_sdd:
  default_specification_basis: hybrid
```

導入後のCLIは固定スナップショット内にあります。

```bash
./.aidev/framework/scripts/aidev --project . validate account-lock
./.aidev/framework/scripts/aidev --project . approve account-lock --by project-owner
./.aidev/framework/scripts/aidev --project . close account-lock
```

詳細な一周の例は[Quickstart](docs/quickstart.md)、責任境界とデータ構造は[Architecture](docs/architecture.md)、安全な配布方法は[Installation](docs/installation.md)を参照してください。

## Specification Basis

cc-sdd成果物が何を根拠に作られたかを、Change Control記録へ次のいずれかで保存します。

- `existing`: 信頼できる現行仕様を基準にした
- `hybrid`: 現行仕様を基準にしつつ、コード・テスト・運用証拠で補った
- `reconstructed`: 信頼できる現行仕様がなく、観測結果と人間判断から再構成した

既定値はProject Profileの`cc_sdd.default_specification_basis`です。Specごとに変更する場合は`aidev validate <spec> --basis reconstructed`のように指定します。

## Verification Record

テンプレートは[cc-sdd-verification-record.md](templates/cc-sdd-verification-record.md)です。cc-sddのAcceptance Criteriaは`Requirement番号.項目番号`で参照します。例えばRequirement 1の2番目のACは`1.2`です。

ローカル証拠は実在する相対パス、外部証拠は`https://`、`run:`、`ci:`、`git:`で始まる参照を使用します。「テスト済み」のような自己申告だけではClosureできません。

## 既存v0.1フローとの互換性

従来の`FEATURE-*` Feature Change Spec、Work Item、Planner/Implementer/Verifier Skillは移行のため残しています。`.kiro/specs/<name>/`が存在する引数はcc-sdd連携へ、存在しない`FEATURE-*`は従来フローへルーティングされます。

v0.2の主要経路はcc-sdd連携です。新しいプロジェクトでは独自Feature Change Specを別途作らず、cc-sdd成果物を正本にしてください。

## リポジトリ構成

```text
scripts/aidev                 CLI
scripts/aidev_cc_sdd.py       cc-sddアダプターとChange Control Gate
scripts/aidev_spec.py         v0.1 Feature Change互換Gate
templates/                    Profile、Verification Record、互換テンプレート
core/workflows/               Change Controlワークフロー
distribution/                 安全な固定スナップショット配布
tests/                        CLI、Gate、Installerの回帰テスト
docs/                         Quickstart、Architecture、設計判断
```

## 非目標

- cc-sddのフォークまたは再配布
- 独自の要求・設計・タスク生成
- 独自の自律実装エンジン
- AIによる人間承認の代替
- 自動マージ、デプロイ、highリスク変更の自動承認

`approved_by`は承認記録であり本人認証ではありません。本人性が必要な運用では、署名付きGitコミットや認証済みPRレビューなどの外部証拠と組み合わせてください。
