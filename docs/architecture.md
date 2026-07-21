# cc-sdd Change Control Architecture

## 目的

AIDev SDD v0.2はcc-sddの実行能力を置き換えません。cc-sdd成果物を入力にする薄いAdapterと、実装前後のGateだけを所有します。

```text
cc-sdd                                      AIDev SDD

requirements.md ─┐
design.md ────────┼─> validate ─> approval.json ─> approve
tasks.md ─────────┘                                  │
                                                    │ approved revision
cc-sdd implementation <─────────────────────────────┘
        │
        ├─ tasks.md progress
        └─ test / CI / manual evidence
                    │
Verification Record ──> close ──> Closure Note
```

## 正本と派生成果物

| 成果物 | 所有者 | 役割 |
|---|---|---|
| `.kiro/specs/<spec>/requirements.md` | cc-sdd | 要求とAcceptance Criteriaの正本 |
| `.kiro/specs/<spec>/design.md` | cc-sdd | 設計・境界・依存関係の正本 |
| `.kiro/specs/<spec>/tasks.md` | cc-sdd | 実装計画と進捗の正本 |
| `.aidev/change-control/<spec>/approval.json` | AIDev SDD | 仕様根拠、承認者、承認revision、状態 |
| `.aidev/verification/**/*.md` | プロジェクト | ACに対応する実行証拠 |
| `.aidev/closures/<spec>.md` | AIDev SDD | 承認・実装・検証を照合した完了記録 |

AIDev SDDはcc-sdd成果物を独自Specへコピーしません。内容のコピーは同期ずれを作るためです。

## Adapter境界

`scripts/aidev_cc_sdd.py`が次を担当します。

- 安全な単一Spec名の解決
- 3成果物と任意の`spec.json`の構造検査
- RequirementとAcceptance Criteriaの抽出
- Approval revisionの正規化と計算
- Change Control JSONの読み書き
- 必須タスク完了判定
- Verification Recordの状態・カバレッジ・証拠参照検査
- Closure Note生成

cc-sddのプロンプト、Skill、テンプレート、Agent制御は読み替えたり改変したりしません。

## Approval revision

SHA-256入力は、ファイル名と内容長で区切った次の3成果物です。

```text
requirements.md
design.md
tasks.md
```

改行はLFへ正規化します。`tasks.md`のチェックボックス状態だけは`[ ]`へ正規化します。これにより次を区別します。

| 変更 | revision |
|---|---|
| タスク`[ ]`を`[x]`へ更新 | 維持 |
| タスク本文、Requirement参照、Boundary、Dependsを変更 | 不一致 |
| requirementsまたはdesignを変更 | 不一致 |
| `spec.json`のphaseやupdated_atを更新 | 対象外 |

`spec.json`はcc-sddが実行中に更新する運用メタデータなので、validate時には検査しますが承認revisionには含めません。

## 状態遷移

```text
unvalidated
  └─ validate success ─> ready_for_approval
                           └─ approve by decision maker ─> approved
                                                               └─ close gates pass ─> closed
```

`ready_for_approval`でSpecが変わると`approve`は失敗し、再validateが必要です。`approved`後に意味内容が変わるとvalidate、status、closeでrevision mismatchを検出します。

## Acceptance Criteriaと証拠

cc-sddのRequirement Nにある番号付きAcceptance Criteria Mを`N.M`として扱います。Verification RecordはこのIDをfrontmatterの`acceptance_criteria`で参照します。

Closureの証拠として有効なのは次を満たす記録だけです。

- 対象`feature_spec`が一致する
- `status: completed`かつ`result: passed`
- 実行者、タイムゾーン付き日時、対象revisionが具体的である
- ローカルの実在パス、または`https:`、`run:`、`ci:`、`git:`参照を持つ
- 不明なAcceptance Criteriaを参照しない

## 互換境界

v0.1のFeature Change Specは移行期間のため残しています。CLIは`.kiro/specs/<argument>/`が存在するときだけcc-sdd Adapterを選び、それ以外の`FEATURE-*`は既存処理へ渡します。

Installerは既存`AGENTS.md`と`CLAUDE.md`のAIDev管理ブロックだけを更新します。プロジェクト所有の指示とProfileは上書きしません。
