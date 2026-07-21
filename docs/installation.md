# AIDev SDD 0.3の導入

## ゴール

フレームワークのGit履歴を対象プロジェクトへ混ぜず、既存のプロジェクト指示を置き換えずに、固定版を追跡可能な形で導入します。

## 導入コマンド

このリポジトリのcheckoutまたはrelease archiveから実行します。

```bash
./scripts/install /path/to/target-project
./scripts/check-installation /path/to/target-project
```

Installerは次を行います。

1. `core/`、`templates/`、`adapters/`、`skills/`、`scripts/`、`eval/`、`docs/`、`distribution/`、`VERSION`を`.aidev/framework/`へコピーする。
2. Project Profileがない場合だけ`.aidev/project/profile.yml`を作る。既存Profileは上書きしない。
3. Canonical Skillを`.agents/skills/`と`.claude/skills/`へコピーする。
4. 既存`AGENTS.md`と`CLAUDE.md`の管理ブロック外を保ち、管理ブロックだけを追加または更新する。
5. 管理ブロックのSHA-256と、導入したフレームワーク・Skillファイルの一覧を`.aidev/framework.lock`へ記録する。
6. 前回のlockで管理され、新しい固定版から削除されたファイルだけを取り除く。プロジェクトが独自に追加したSkillは削除しない。
7. Change Control、Change Packet、互換Spec、Work Item、Closure、Verification Record、Learning Candidate用ディレクトリを用意する。

同じ固定版で再実行しても、管理ファイルとlockの内容は変わりません。

## Project Profile

導入後に`.aidev/project/profile.yml`の`specification_sources`へ、cc-sdd Spec作成時に根拠として調査するパスを指定します。`decision_makers`にはSpecを承認できる人間の識別子を指定します。`aidev approve --by`はこの一覧にない値を拒否します。`paths.cc_sdd_specs`は通常`.kiro/specs`のまま使用します。

## 安全停止

Installerは対象へ書き込む前に`AGENTS.md`と`CLAUDE.md`を検査し、次の場合は停止します。

- startまたはendだけの壊れたマーカーがある。
- マーカー構文が壊れている。
- 管理ブロックが複数ある。
- startとendの順序が逆になっている。
- lockに記録したハッシュと現在の管理ブロックが一致しない。
- lockに検証可能なハッシュがなく、既存管理ブロックが配布内容とも一致しない。

管理ブロックへ手動変更が必要な場合は、自動導入を続けず、変更の所属先を判断してください。プロジェクト固有の指示はマーカー外へ置きます。

Git checkoutから導入した場合、checkoutのルートが実際のGitルートと一致するときだけcommit SHAをlockへ記録します。別リポジトリ内に展開したrelease archiveから導入した場合は、外側のリポジトリのSHAを誤記録せず、`release-archive`と記録します。

## 導入後の形

```text
target-project/
├── .aidev/
│   ├── framework/
│   ├── project/profile.yml
│   ├── framework.lock
│   ├── change-control/
│   ├── changes/
│   ├── specs/
│   ├── work-items/
│   ├── closures/
│   └── verification/
├── .agents/skills/
├── .claude/skills/
├── AGENTS.md
└── CLAUDE.md
```

`check-installation`は版、lock、管理ブロック、管理ファイル一覧、Skill配置を検査します。固定スナップショット内の不足ファイルと管理外ファイルも失敗として扱います。cc-sdd SpecやClosureは要求しないため、導入直後に使用できます。Project Profileを合わせた後、Change Controlは`scripts/aidev validate/approve/close/attest/verify-attestation`で操作します。
