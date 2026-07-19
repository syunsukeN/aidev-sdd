# RC3の導入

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
5. 管理ブロックのSHA-256を`.aidev/framework.lock`へ記録する。
6. Spec、Work Item、Closure、Verification Record、Learning Candidate用ディレクトリを用意する。

同じ固定版で再実行しても、管理ファイルとlockの内容は変わりません。

## 安全停止

Installerは対象へ書き込む前に`AGENTS.md`と`CLAUDE.md`を検査し、次の場合は停止します。

- startまたはendだけの壊れたマーカーがある。
- マーカー構文が壊れている。
- 管理ブロックが複数ある。
- startとendの順序が逆になっている。
- lockに記録したハッシュと現在の管理ブロックが一致しない。
- lockに検証可能なハッシュがなく、既存管理ブロックが配布内容とも一致しない。

管理ブロックへ手動変更が必要な場合は、自動導入を続けず、変更の所属先を判断してください。プロジェクト固有の指示はマーカー外へ置きます。

## 導入後の形

```text
target-project/
├── .aidev/
│   ├── framework/
│   ├── project/profile.yml
│   ├── framework.lock
│   ├── specs/
│   ├── work-items/
│   ├── closures/
│   └── verification/
├── .agents/skills/
├── .claude/skills/
├── AGENTS.md
└── CLAUDE.md
```

`check-installation`は版、lock、管理ブロック、Skill配置だけを検査します。Feature Spec、Work Item、テスト、Closureは要求しないため、導入直後に使用できます。完了済みFeature Changeの参照関係は`doctor`で検査します。
