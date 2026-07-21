# AIDev SDD

AIDev SDDは、[cc-sdd](https://github.com/gotalab/cc-sdd)による仕様作成とAI実装に、要件単位の根拠、人間承認、検証証拠、変更Closureを追加するChange Control拡張です。現在の版は`0.3.0-rc.1`です。

cc-sddが「仕様から実装を進める」ことに集中するのに対し、AIDev SDDは次の問いに答えられる記録を残します。

- この要求は、どの仕様・コード・テスト・人間判断から導かれたか
- 誰が、どの版の仕様と根拠を承認したか
- 各Acceptance Criterionを、誰が、どのGit revisionで、何を証拠に検証したか
- Closure後に仕様・承認記録・証拠ファイルが変更されていないか

最終的に、claimから証拠までをSHA-256で結び付けた、再検証可能なChange Packetを生成します。

```text
Requirement / Acceptance Criterion
              ↓
        Claim Provenance
              ↓
         Human Approval
              ↓
      Verification Record
              ↓
       Local / CI Evidence
              ↓
          Change Packet
```

## cc-sddとの違い

| 観点 | cc-sdd | AIDev SDD |
|---|---|---|
| 主目的 | 仕様作成から実装・レビューまで進める | 変更の根拠・承認・証拠を追跡する |
| 正本 | `requirements.md`、`design.md`、`tasks.md` | cc-sdd成果物をそのまま参照する |
| AIの役割 | Discovery、設計、タスク分解、自律実装 | 成果物検査、証拠照合、Change Packet生成 |
| 人間の役割 | 仕様・設計の確認 | claimの由来確認とrevision単位の承認 |
| 完了判定 | タスク実装・レビュー | 全ACの検証証拠と承認revisionの一致 |
| 追跡性 | Specと実装タスクが中心 | claim → 根拠 → 承認 → 検証 → 証拠 |

AIDev SDDはcc-sddをフォークしません。要求生成、設計生成、タスク分解、自律実装、サブエージェント制御も再実装しません。cc-sddを実行エンジンとして利用し、その外側にガバナンス層を追加します。

## どんな変更に向いているか

次のような、失敗時の影響が無視できない単一Specの変更を対象にしています。

- APIや既存機能の挙動変更
- 複数ファイル・複数レイヤーにまたがる機能追加
- 正式仕様と既存コードが混在する変更
- AIに実装を任せるが、人間の承認責任は残したい変更
- 後から「なぜこの仕様になったか」を説明する必要がある変更
- 自動テスト以外の確認も証拠として残したい変更

次の用途には、現在の版は適していません。

- 文言修正や限定的なCSS変更
- 捨てる前提の短期プロトタイプ
- 複数Spec・複数リポジトリを横断する変更
- 認証・決済・法規制対象など、AIDev SDDだけでは統制が足りないhighリスク変更
- 自動マージや自動デプロイ

## AIDev SDDが止める失敗

| 状況 | 停止するGate |
|---|---|
| cc-sdd成果物が欠けている、空、placeholderが残っている | `validate` |
| Requirementに番号付きACがない | `validate` |
| `tasks.md`がRequirementを参照していない | `validate` |
| claimの根拠が存在しない、または解決できない | `validate` |
| Project Profileにいない人物が承認しようとした | `approve` |
| validate後にSpecまたはClaim Provenanceが変わった | `approve` |
| 承認後にSpecまたはClaim Provenanceが変わった | `status` / `close` / `attest` |
| 必須タスクが未完了 | `close` |
| 全ACを成功済みVerification Recordが覆っていない | `close` |
| Verification Recordに実行者・日時・revision・証拠がない | `close` |
| 複数のVerification Recordが異なるGit commitを参照している | `attest` |
| 検証対象commit以降に実装が変更された | `attest` |
| Change Packet収録後にファイルが変更・削除された | `verify-attestation` |

## 前提

- 対象プロジェクトがGitで管理されている
- 対象プロジェクトにcc-sddが導入されている
- cc-sddで単一Specの`requirements.md`、`design.md`、`tasks.md`が生成済みである
- Python 3.12でCLIを実行できる
- 承認者と仕様ソースをProject Profileへ設定できる

非Git環境は評価・テスト目的に限り`--allow-unversioned`で利用できますが、通常運用ではGit revisionを固定してください。

## 導入

最初にcc-sddを対象プロジェクトへ導入し、通常のcc-sddフローで単一Specを作成します。AIDev SDDはcc-sdd本体を同梱しません。

次に、このリポジトリのcheckoutまたはrelease archiveからInstallerを実行します。

```bash
./scripts/install /path/to/target-project
./scripts/check-installation /path/to/target-project
```

Installerは以下を行います。

- 固定版を対象プロジェクトの`.aidev/framework/`へコピーする
- Project Profileがない場合だけ初期ファイルを作る
- 既存の`AGENTS.md`と`CLAUDE.md`を上書きせず、AIDev管理ブロックだけを追加・更新する
- 管理ブロックのSHA-256と配布ファイル一覧を`.aidev/framework.lock`へ記録する
- Change Control、Verification、Closure、Change Packet用ディレクトリを作る

壊れた管理マーカー、管理ブロックの複数配置、導入後の手動変更を検出すると、対象へ書き込む前に停止します。

## Project Profile

`.aidev/project/profile.yml`を対象プロジェクトに合わせます。

```yaml
schema_version: 1
project_id: example-project

specification_sources:
  - README.md
  - docs/
  - tests/

decision_makers:
  - project-owner

paths:
  cc_sdd_specs: .kiro/specs
  change_controls: .aidev/change-control
  change_packets: .aidev/changes
  closures: .aidev/closures
  verification: .aidev/verification

cc_sdd:
  default_specification_basis: hybrid
```

`specification_sources`には、cc-sdd Specを作る際に根拠として参照した、実在するファイルまたはディレクトリを指定します。`decision_makers`には、SpecとClaim Provenanceを承認できる人間の識別子を指定します。

既存ProfileはInstallerで上書きされません。旧版から更新する場合は、必要なキーを[最新テンプレート](templates/project-profile.yml)から手動で取り込んでください。

## Quickstart

以下ではcc-sdd Spec名を`account-lock`、承認者を`project-owner`とします。

### 1. cc-sdd成果物を用意する

AIDev SDDは、次の3成果物を正本として読み取ります。`spec.json`がある場合は生成状態も検査します。

```text
.kiro/specs/account-lock/
├── requirements.md
├── design.md
├── tasks.md
└── spec.json
```

### 2. Validateする

```bash
./.aidev/framework/scripts/aidev --project . validate account-lock
```

成功すると次が作られ、Change Controlは`ready_for_approval`になります。

```text
.aidev/change-control/account-lock/
├── approval.json
└── provenance.json
```

`provenance.json`には、Acceptance Criterionごとのclaimと根拠が生成されます。

```json
{
  "id": "1.1",
  "statement": "When five failures occur, the system shall lock the account",
  "origin": {
    "type": "hybrid",
    "sources": [
      "README.md",
      "tests/account_lock_test.py"
    ]
  },
  "decision": {
    "status": "pending",
    "by": null,
    "at": null
  }
}
```

Project Profileから継承した`origin.type`と`sources`がclaimごとに正しいか、人間が確認してください。修正した場合は、変更後のhashを承認候補へ反映するため、もう一度`validate`します。

正式仕様がなく、コードやテストから仕様を再構成した場合はBasisを指定できます。

```bash
./.aidev/framework/scripts/aidev --project . \
  validate account-lock --basis reconstructed
```

### 3. 人間承認を記録する

人間がcc-sddの3成果物とClaim Provenanceを確認した後に実行します。

```bash
./.aidev/framework/scripts/aidev --project . \
  approve account-lock --by project-owner
```

承認者はProject Profileの`decision_makers`に含まれている必要があります。成功すると次が固定されます。

- SpecのSHA-256 revision
- Claim ProvenanceのSHA-256 revision
- 承認者
- 承認日時
- claimごとの`ratified`判断

`requirements.md`や`design.md`の変更、`tasks.md`の説明・境界・依存関係の変更はrevision不一致になります。実装進捗として行う`tasks.md`の`[ ]`から`[x]`への更新だけは、意味変更として扱いません。

### 4. cc-sddで実装する

通常のcc-sddフローで実装・レビュー・テストを行います。要求、設計、タスク本文を変更する必要が出た場合は、実装を続けず、変更内容を確認して`validate`と`approve`をやり直します。

現在の状態は次で確認できます。

```bash
./.aidev/framework/scripts/aidev --project . status account-lock
```

承認後にSpecまたはClaim Provenanceが変わると、`revision_mismatch`または`provenance_mismatch`が表示されます。

### 5. Verification Recordを作る

テンプレートをSpecごとのディレクトリへコピーします。

```bash
mkdir -p .aidev/verification/account-lock
cp .aidev/framework/templates/cc-sdd-verification-record.md \
  .aidev/verification/account-lock/VERIFY-001.md
```

最低限、次を具体値へ変更します。

```yaml
feature_spec: account-lock
acceptance_criteria:
  - 1.1
  - 1.2
status: completed
result: passed
executed_by: verifier@example.com
executed_at: 2026-07-21T12:00:00+09:00
source_revision: git:0123456789abcdef0123456789abcdef01234567
evidence:
  - tests/account_lock_test.py
```

`source_revision`には、実際に検証した実装のGit commitを指定します。複数RecordでACを分担できますが、Change Packetを作る場合は、すべて同じ検証対象commitを参照する必要があります。

ローカル証拠には、プロジェクト内に存在する相対ファイルパスを指定します。外部証拠は`https://`、`run:`、`ci:`、`git:`で始まる参照を使用できます。

### 6. Closureする

```bash
./.aidev/framework/scripts/aidev --project . close account-lock
```

次をすべて満たした場合だけ`.aidev/closures/account-lock.md`が作成され、状態が`closed`になります。

- 現在のSpecが承認revisionと一致する
- 現在のClaim Provenanceが承認revisionと一致する
- `tasks.md`の必須タスクがすべて完了している
- 全ACが`completed`かつ`passed`のVerification Recordで覆われている
- Recordに実行者、タイムゾーン付き日時、対象revision、解決可能な証拠がある

### 7. Change Packetを生成する

```bash
./.aidev/framework/scripts/aidev --project . attest account-lock
```

成功すると`.aidev/changes/account-lock/manifest.json`が作成されます。Manifestには次が収録されます。

- cc-sddの仕様・設計・タスクと任意の`spec.json`
- `approval.json`と`provenance.json`
- Closure Note
- Verification Record
- ローカル証拠ファイル
- 各ファイルの相対パス、役割、byte数、SHA-256
- claimとVerification Record・evidenceの対応
- 検証対象commitとPacket生成時点のGit revision
- Manifest自身の`attestation_digest`

Git環境では、検証対象commitが現在のrevisionの祖先であることと、それ以降にガバナンス成果物以外の実装変更がないことを検査します。未commitの実装変更がある場合も拒否します。

非Gitの一時環境だけは、次の例外を使用できます。

```bash
./.aidev/framework/scripts/aidev --project . \
  attest account-lock --allow-unversioned
```

### 8. Change Packetを再検証する

```bash
./.aidev/framework/scripts/aidev --project . \
  verify-attestation account-lock
```

Manifest自身と収録ファイルのSHA-256・byte数を再計算します。PacketをGitへcommitした後も、追加変更が収録済み成果物だけであれば検証できます。Packet生成後に収録外の実装が変わった場合は拒否します。

## コマンド一覧

| コマンド | 用途 | 主な出力 |
|---|---|---|
| `aidev validate <spec>` | cc-sdd成果物とclaim根拠を検査する | `approval.json`、`provenance.json` |
| `aidev approve <spec> --by <human>` | Specと根拠のrevisionを人間承認する | 承認済み`approval.json`、`provenance.json` |
| `aidev status <spec>` | Change Control状態とrevision不一致を表示する | 標準出力 |
| `aidev close <spec>` | タスク完了と全ACの証拠を照合する | Closure Note |
| `aidev attest <spec>` | Closure済み変更をhash付きで固定する | Change Packet Manifest |
| `aidev verify-attestation <spec>` | Manifestと収録ファイルを再検証する | 検証結果 |

CLIの共通形は次のとおりです。

```bash
./.aidev/framework/scripts/aidev --project <project-root> <command>
```

## Specification BasisとClaim Provenance

Specification Basisは、仕様がどこから来たかを次の3種類で表します。

| Basis | 意味 |
|---|---|
| `existing` | 信頼できる現行仕様を基準にした |
| `hybrid` | 現行仕様をコード・テスト・運用証拠で補った |
| `reconstructed` | 正式仕様がなく、観測結果と人間判断から再構成した |

Project Profileの`default_specification_basis`は初期値です。最終的な根拠は`provenance.json`の各claimに保存されます。同じSpec内でも、claimごとに異なるBasisとsourceを設定できます。

この分離により、「文書に書いてあった事実」と「コードから推定した挙動」と「今回人間が決定した内容」を、すべて同じ確度の仕様として扱うことを避けます。

## Approval revision

Spec revisionは、次の3ファイル名と内容からSHA-256を計算します。

```text
requirements.md
design.md
tasks.md
```

改行はLFへ正規化し、`tasks.md`のチェックボックス状態だけを未完了へ正規化します。

| 変更 | Spec revision |
|---|---|
| タスクを`[ ]`から`[x]`へ変更 | 維持 |
| タスク本文・Requirement参照・境界・依存関係を変更 | 不一致 |
| `requirements.md`または`design.md`を変更 | 不一致 |
| `spec.json`のphaseなどを変更 | 対象外 |

Claim Provenanceは別のSHA-256 revisionとして固定します。そのため、Spec本文を変えずに根拠や人間判断だけを書き換えても検出できます。

## Change Packetの状態

| status | 意味 |
|---|---|
| `complete` | Git revisionとローカル証拠を固定した |
| `complete_with_external_references` | Git revisionは固定したが、内容を固定できない外部参照がある |
| `unversioned` | Git revisionを固定していない評価用Packet |
| `unversioned_with_external_references` | Git revisionを固定せず、外部参照もある |

ローカル証拠は内容のSHA-256を保存します。外部URL、CI Run、Git参照は参照文字列だけを固定し、参照先の内容は取得・保存しません。外部参照を含むPacketは、検証時にも警告します。

## 保証すること・保証しないこと

AIDev SDDが検査するのは、記録間の整合性と通常の変更検知です。

保証すること：

- 承認対象のSpecとClaim Provenanceが現在の内容と一致する
- 全ACに成功済みVerification Recordがある
- ローカル証拠とChange Packet収録時の内容が一致する
- 検証対象Git commit以降に、収録外の実装変更がない
- Manifestと収録ファイルの欠落・通常の変更を再検出できる

保証しないこと：

- `approved_by`に記録された人物の本人性
- AIが作成した仕様やテスト自体の正しさ
- 外部URLやCI Runの参照先内容が将来も同じであること
- 秘密鍵を持つ電子署名と同等の改ざん耐性
- highリスク変更に必要な組織固有の法務・セキュリティ統制

`attestation_digest`は電子署名ではありません。承認者の本人性や否認防止が必要な場合は、署名付きGit commit、保護ブランチ、認証済みPRレビューなどを信頼の起点として併用してください。

## 既存フローとの互換性

従来の`FEATURE-*` Feature Change Spec、Work Item、Planner / Implementer / Verifier Skillは移行のため残しています。

- `.kiro/specs/<name>/`が存在する引数はcc-sdd連携へルーティングされる
- 存在しない`FEATURE-*`は従来フローへルーティングされる
- v0.2で承認済みの記録は、そのままClosureする互換性を維持する
- v0.2記録からChange Packetを作る場合は、`validate`と`approve`をやり直してClaim Provenanceを固定する

新しいプロジェクトでは独自Feature Change Specを別途作らず、cc-sdd成果物を正本にしてください。

## トラブルシューティング

### `validate後にClaim Provenanceが変更されています`

`provenance.json`を編集した後に、その内容を承認候補へ反映していません。内容を確認し、もう一度`validate`してから`approve`してください。

### `承認後にcc-sdd Specの意味内容が変更されています`

承認後に要求・設計・タスク本文が変わっています。差分を人間が確認し、意図した変更なら再度`validate`と`approve`を行います。

### `検証証拠が不十分です`

Verification Recordの次を確認してください。

- `feature_spec`が対象Spec名と一致している
- 全AC IDが正しい
- `status: completed`かつ`result: passed`である
- `executed_by`、タイムゾーン付き`executed_at`、`source_revision`が具体値である
- `evidence`のローカルファイルが存在する、または外部参照形式が正しい

### `検証対象revision以降に実装が変更されています`

Verification Recordが参照するcommitより後に実装ファイルが変わっています。現在の実装を再テストし、Recordの`source_revision`と証拠を更新してください。

### `Change Packetの検証に失敗しました`

Manifest、承認記録、仕様、Verification Record、証拠ファイルのいずれかが収録後に変わっています。表示されたパスの差分を確認し、既存Packetを上書きして正当化せず、必要なら再検証・再Closureしてください。

## リポジトリ構成

```text
scripts/aidev                 CLI
scripts/aidev_cc_sdd.py       cc-sdd AdapterとChange Control Gate
scripts/aidev_attestation.py  Change Packet生成・再検証
scripts/aidev_spec.py         v0.1 Feature Change互換Gate
templates/                    Profile、Verification Record、互換テンプレート
core/workflows/               Change Controlワークフロー
distribution/                 安全な固定スナップショット配布
tests/                        CLI、Gate、Installerの回帰テスト
docs/                         Quickstart、Architecture、設計判断
```

詳しい資料：

- [Quickstart](docs/quickstart.md)
- [Architecture](docs/architecture.md)
- [Installation](docs/installation.md)
- [Update Guide](docs/update.md)
- [Design Log](docs/DESIGN_LOG.md)

## 開発とテスト

Python 3.12で実行します。

```bash
python3 -m py_compile \
  scripts/aidev \
  scripts/aidev_cc_sdd.py \
  scripts/aidev_attestation.py \
  scripts/aidev_spec.py \
  scripts/install \
  scripts/doctor

python3 -m unittest discover -s tests -v
```

テストでは、既存フローの互換性に加えて次を確認します。

- Claim Provenanceの生成・承認・変更検知
- Spec revisionとタスク進捗の分離
- Verification RecordのACカバレッジ
- ローカル証拠とManifestの改変検知
- Git検証revision以降の実装変更拒否
- 外部参照・非Git環境の明示
- Installerによる既存`AGENTS.md` / `CLAUDE.md`保護

## 現在の非目標

- cc-sddのフォークまたは再配布
- 独自の要求・設計・タスク生成
- 独自の自律実装エンジン
- AIによる人間承認の代替
- GitHubアカウントによる承認者本人性の自動検証
- 複数Spec・複数リポジトリのChange Packet
- 自動マージ、デプロイ、highリスク変更の自動承認
