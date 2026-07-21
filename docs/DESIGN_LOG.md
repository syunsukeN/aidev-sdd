# AIDev SDD設計ログ

成功したデモを証明と勘違いしないように、決定事項と未検証の前提を分けて記録します。

## 決定事項

- v0.2はcc-sddを仕様作成・設計・タスク分解・実装の実行エンジンとし、AIDev SDDをChange Controlレイヤーへ再定義する。
- cc-sddはフォークせず、`.kiro/specs/<feature>/`を読むAdapterで連携する。
- cc-sddの`requirements.md`、`design.md`、`tasks.md`を正本とし、独自Feature Change Specへ複製しない。
- 承認revisionでは実装進捗のcheckbox状態だけを正規化し、タスク本文、境界、依存関係の変更は検出する。
- cc-sddの`spec.json`は可変の実行メタデータとしてvalidateするが、承認revisionには含めない。
- v0.2 MVPは単一Specの`validate`、`approve`、`close`に限定する。
- Closureには全Acceptance Criteriaを覆う完了・成功済みVerification Recordを必須とする。
- v0.1 Feature Changeフローは移行互換として残し、v0.2の主要経路にはしない。

- RC4は、要件整理からClosureまでのmediumリスク挙動変更を1つ扱う。low/highは説明のみで未検証とする。
- Feature Change Specを変更契約の正本にする。Work Itemに最小計画を持たせ、Closureへ実際の結果を記録する。
- Work Itemは独立検証可能な縦の変更単位とし、担当AC-IDを参照する。AC本文は複製しない。
- Planner、Implementer、Verifierは役割であり、必要Agent数ではない。
- Verifierの`spec_gate`、`acceptance_test`、`change_gate`は新しいセッションで実行する。
- 受入テストを本番実装前に作り、意図した理由で失敗することを確認する。
- Task Closure Noteは必須、Project Learning Candidateは必要な場合だけ作る。
- 固定スナップショットとlockを対象プロジェクトへ導入し、フレームワークとアプリのGit履歴を分ける。
- 既存`AGENTS.md`と`CLAUDE.md`はプロジェクト所有とし、マーカー内だけをフレームワークが管理する。
- Canonical Skillを1つの正本とし、CodexとClaudeの発見場所へコピーする。
- doctorは構造、参照、機械判定できる未確定状態を検査する。プロダクト判断そのものの正しさは判定しない。
- 人間向け文章は日本語を基本にし、機械参照するYAMLキー、ID、パス、Skill名、コマンドは英語で固定する。
- Feature Change Specは`existing`、`hybrid`、`reconstructed`のSpecification Basisを明示する。
- 初回調査結果を提示してから質問し、人間の回答後は影響を判定して必要な場合だけ差分再調査する。
- Observed BehaviorとExpected Behavior、FactsとDecisionsとAssumptionsを分離する。
- 自動化できないACだけ、理由と再現可能な証拠取得手順を`.aidev/verification/`へ記録する。
- RC4 Installerは既存のプロジェクト指示を保ち、管理ブロックのハッシュ不一致や壊れたマーカーでは書き込み前に停止する。
- `check-installation`はFeature成果物とは独立して導入状態を検査する。
- `aidev`はFeature Changeの作成、状態表示、構造検査、人間承認だけを担う薄いCLIとする。
- Feature Changeは`discovery`、`ready_for_approval`、`approved`を持ち、承認対象をSHA-256で固定する。
- Project Profileに仕様ソースと判断者を置き、AI自身の承認を人間承認として扱わない。
- 製品名を`AIDev SDD`へ統一する。
- schema version 2の厳格検査はframework versionではなく各Specの`schema_version`を基準にする。
- `validate`は成功時に`ready_for_approval`へ状態変更する現行の小さいCLI設計を維持し、副作用をhelpとREADMEへ明記する。
- `approved_by`は承認記録であり本人認証ではない。認証済み証拠との連携は将来の拡張とする。

## RC2から引き続き却下した選択肢

- 高機能Installer・自動Updater：RC4では固定コピーと管理ブロック更新に限定した小さなInstallerだけを採用し、依存解決や自動マイグレーションは引き続き扱わない。
- Adapter自動生成：短い入口の重複では費用に見合わない。実際に差分がずれたら再検討する。
- 複数モデルの必須化：モデル数は品質Gateではない。特定レビューで評価結果が出た場合だけ再検討する。
- Multi-Agent Orchestration：順番に進む1機能フローには不要。独立並行作業の効果を測れる場合に再検討する。
- Requirements、Technical Spec、ACの文書分割：最初の小さな検証では同期コストが高すぎる。
- Git submodule、subtree、履歴merge：RC4の固定コピーより更新操作が複雑になる。
- 毎タスクの学び文書必須化：存在しない学びを作る圧力になる。
- 人間向け文章をすべて英語に固定：日本語利用者の確認負担が増え、Human-in-the-loopの品質を下げる。

## 仮定

- mediumリスク機能1件で、主な工程間の問題を見つけられる。
- 同じモデルを使う場合でも、Verifier用の別セッションを作れる。
- InstallerによるSkillフォルダのコピーを受け入れられる。
- テスト内のAC-IDで構造的な追跡ができ、テストの意味は人間とVerifierが確認できる。
- 管理ブロック方式を理解でき、指示矛盾を増やしすぎない。
- 日本語の人間向け説明でも、CodexとClaudeが役割契約を安定して実行できる。

## 未決事項

- Feature SpecとWork Itemテンプレートは通常利用に十分短いか。
- 別セッションの受入テスト作成が負担以上の価値を生むか。
- doctorのどの指摘をerrorとwarningにするか。
- 採用済みFeature Changeを長期的な現行仕様へどう反映するか。
- 設計ログを将来、決定・仮定・検証・変更の別ファイルへ分けるか。
- 共通フレームワークが多言語版を持つか、1つの意味定義から生成するか。

## 検証項目

- サンプルプロジェクトでRC4チェックリストを完了する。
- 人間がAI出力を修正または繰り返した場所を測る。
- 既知の不整合を少なくとも1件入れ、独立Gateが検出することを確認する。
- CodexとClaudeが導入済みSkillとプロジェクト指示を読み込むことを確認する。
- プロジェクト所有文章を変更せず、RC版を更新できることを確認する。
- 日本語化によって理解しやすくなり、Skillの発見・実行が壊れないことを確認する。

## 変更履歴

- `0.3.0-rc.1`：Acceptance Criteria単位のClaim Provenance、証拠ファイルhash、Git revision整合性、Change Packetの`attest`と`verify-attestation`を追加。
- `0.2.0-rc.1`：cc-sdd単一Spec Adapter、revision承認、証拠ベースClosure、QuickstartとArchitectureを追加。

- `0.1.0-rc.1`：実プロジェクト検証用の最初の固定契約。
- `0.1.0-rc.2`：人間向け文章を日本語化し、導入実験で不足した配布対象と既知のdoctor制約を明記。
- `0.1.0-rc.3`：Specification Loop、検証ファースト、安全なInstaller、導入専用チェックを追加。
- RC3 Installerは導入ファイル一覧をlockへ記録し、新版で廃止された管理ファイルだけを削除する。固定スナップショットとプロジェクト独自Skillを区別するためである。
- Verification Recordは参照だけでなく、完了・成功状態と具体的な実行証拠を持つ場合だけDoctorのACカバレッジへ含める。
- `0.1.0-rc.4`：薄いCLI、状態と人間承認、影響ベースのSpecification Loop、RC4 Doctor検査を追加し、名称をAIDev SDDへ統一。
- `0.1.0-rc.4.1`：placeholder、Specification Loop整合性、未解決質問、検証計画、仕様ソースをCLIとDoctorの共有Gateで厳格化。
