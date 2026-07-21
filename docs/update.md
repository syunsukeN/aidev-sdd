# AIDev SDD 0.2の更新

## ゴール

プロジェクト所有の指示を上書きせず、ローカル変更を隠さずに、対象プロジェクトを新しい固定版へ更新します。

## 手順

1. 対象プロジェクトの作業ツリーを確認し、専用ブランチを作る。
2. 現在の`.aidev/framework.lock`と導入済みスナップショットを記録する。
3. 更新先releaseの`./scripts/install /path/to/target-project`を実行する。
4. `./scripts/check-installation /path/to/target-project`を実行する。
5. フレームワーク、Skill、管理ブロック、lockの差分をレビューする。
6. 小さな評価ケースを1件実行してから通常利用する。

Installerは既存Project Profileと管理ブロック外の文章を保ちます。壊れたマーカー、複数ブロック、管理ブロックの手動変更を検出した場合は自動更新しません。前回のlockで管理されたファイルが新版から削除された場合は、そのファイルをフレームワークスナップショットとSkillコピーから削除します。lockにないプロジェクト独自Skillは残します。エラーを解消するときも、プロジェクト所有の文章を管理ブロック内へ移動しないでください。

導入済み`.aidev/framework/`やSkillコピーにローカル変更がある場合は、更新前にフレームワーク共通変更かプロジェクト固有変更かを判断します。Installerはその判断を自動化しません。

v0.1から更新しても既存`.aidev/project/profile.yml`は上書きされません。v0.2のcc-sdd連携は設定がない場合に`.kiro/specs`、`.aidev/change-control`、`hybrid`を既定値として使います。明示的に管理する場合は、最新の`templates/project-profile.yml`から`paths.cc_sdd_specs`、`paths.change_controls`、`cc_sdd.default_specification_basis`を既存Profileへ追加してください。
