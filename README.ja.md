<p align="center">
  <img src="assets/logo.svg" width="160" height="160" alt="PCI-DSS v4.0.1 Engineering Guard ロゴ">
</p>

<h1 align="center">PCI-DSS v4.0.1 Engineering Guard (<code>pci-dss-agent-plugins</code>)</h1>

<p align="center">
  <strong>コンテキストを持って設計し、先入観ゼロの目で PCI-DSS v4.0.1 を監査する。</strong><br>
  設計書・ソースコード・IaC の段階で PCI-DSS v4.0.1 違反を潰すシフトレフト監査プラグイン
</p>

<p align="center">
  <a href="README.md">English</a> &ensp;·&ensp; <strong>日本語</strong>
</p>

<p align="center">
  <a href="#インストール">インストール</a> &ensp;·&ensp;
  <a href="#クイックスタート">クイックスタート</a> &ensp;·&ensp;
  <a href="#スキル一覧">スキル</a> &ensp;·&ensp;
  <a href="#ステートレス監査役">監査役</a> &ensp;·&ensp;
  <a href="docs/harnesses.md">対応ハーネス</a>
</p>

---

## 概要

`pci-dss-agent-plugins` は、**Elephant-Goldfish Model** の「長期コンテキスト保持役（ステートフル）× ゼロコンテキスト監査役（ステートレス）」アーキテクチャを、開発エンジニア向けの **PCI-DSS v4.0.1（2025年3月31日発効の新規必須要件を含む）** シフトレフト監査に適用した AI エージェントプラグインです。

特定の設計ツールや専用テンプレートを前提とせず、既存の設計書（アーキテクチャ設計書・RFC・ADR・PRD 等）、ソースコード、IaC、Git PR 差分をそのまま監査できるよう、**CDE スコープ整理・多角的監査・対話型是正・コンプライアンスドリフト検知**に特化しています。

```mermaid
flowchart LR
    Inputs["設計書 / RFC / ADR<br/>コード / IaC / Git PR 差分"] --> Scope["/pci-scope<br/>CDE 境界整理＆縮小提案"]
    Inputs --> Review["/pci-review・/pci-review-loop<br/>6 体のステートレス専門監査役"]
    Scope --> Review
    Review --> Resolve["/pci-resolve<br/>修正適用 / 補償コントロール・TRA 記録"]
    Resolve --> Drift["/pci-drift-report<br/>承認済み設計 vs 現行コード/IaC 乖離検知"]
```

### 主な特徴
- **真のステートレス隔離監査**: 6 体のドメイン専門監査役はすべて読み取り専用かつ会話履歴ゼロで並列起動し、過去の先送り理由（`pci_resolution_log.md`）にも影響されません。サブエージェント隔離が利用できない環境や必須ファイルの読込失敗時は、偽の `Pass` を出さず必ず **`Incomplete`** を返します。
- **テンプレート非依存の汎用設計書・コード監査**: 専用テンプレートへの書き換え不要で、任意の Markdown 設計書・RFC・ADR・PRD、バックエンド/フロントエンドコード、Terraform / Kubernetes / CloudFormation / Dockerfile、Git PR 差分（`--diff main...HEAD`）をそのまま監査できます。
- **EntityRole / SAQ プロファイル対応**: `Merchant` / `Service Provider`（Req 3.6.1.1、Req 10.7.1、Req 11.4.6、Req 11.5.1.1、Appendix A1 を有効化）および `SAQ A` / `SAQ A-EP` / `SAQ D` / `ROC` に対応。未指定時は安全側（`Merchant / SAQ D`）で評価しつつ、Hosted Fields / リダイレクト構成による `SAQ A` 縮小案を提案します。
- **PR ノイズを抑える評価モード切替**: 全体設計書は `Holistic` モードで網羅検査し、単体コードや PR 差分（`Scoped` モード）では他レイヤー固有の要件（例: Python コードに対する NTP 設定等）を非ブロッキングの `Unverified / Outside Artifact Scope` へ分離します。
- **機械的 PAN マスキング付き CLI 連携**: 任意でローカルの `gitleaks` / `semgrep` / `checkov` / `trivy` を実行できるゼロ依存ラッパー（`scripts/run_scanners.py`）を同梱。Luhn 判定に一致する 13〜19 桁の PAN 候補を LLM に渡す前に必ず `BIN(6)******LAST(4)` へ自動マスクします。

> **免責事項**: 本プラグインは開発段階のシフトレフト支援ツールであり、QSA（認定セキュリティ審査機関）による正式審査、ROC/SAQ 証明、ASV 外部スキャン、ペネトレーションテストを代替するものではありません。

---

## インストール

### Antigravity

```sh
agy plugin install https://github.com/irihit/pci-dss-agent-plugin
```

Antigravity IDE でローカルプラグインとして読み込む場合はシンボリックリンクを作成して再起動します：

```sh
ln -s /path/to/pci-dss-agent-plugin ~/.gemini/config/plugins/pci-dss-agent-plugins
```

### Claude Code

```sh
claude plugin marketplace add irihit/pci-dss-agent-plugin
claude plugin install pci-dss-agent-plugins@pci-dss-agent-plugins
```

詳細は [Claude Code / Cowork ガイド](docs/claude.md) を参照してください。

### Codex

```sh
codex plugin marketplace add irihit/pci-dss-agent-plugin
codex plugin add pci-dss-agent-plugins@pci-dss-agent-plugins
```

詳細は [Codex ガイド](docs/codex.md) を参照してください。

### Cursor

```sh
target="$HOME/.cursor/plugins/local/pci-dss-agent-plugins"
mkdir -p "$(dirname "$target")"
mkdir "$target" && cp -R .cursor-plugin skills agents resources scripts docs LICENSE "$target/"
```

Cursor を再読み込みしてください。詳細は [Cursor ガイド](docs/cursor.md) および [4 ハーネス対応表](docs/harnesses.md) を参照してください。

---

## クイックスタート

既存の設計書、決済コード、Terraform IaC をまとめて PCI-DSS v4.0.1 監査する：

```text
/pci-review docs/designs/checkout.md src/payments/ infra/terraform/
```

日常の PR 差分を軽量プリセット（PAN/SAD 漏洩・ログ漏洩・CDE 拡大チェック）で高速監査する：

```text
/pci-review-loop --preset quick-pr --diff main...HEAD
```

ローカルの静的解析ツール（`gitleaks` / `semgrep` / `checkov` / `trivy`）を PAN 自動マスク付きで併用する：

```text
/pci-review --with-scanners src/payments/ infra/terraform/
```

指摘事項を重要度順（`Blocker` → `Major` → `Nit`）に対話で是正、または補償コントロール・TRA を記録する：

```text
/pci-resolve
```

承認済み設計書と現行コード・IaC のコンプライアンス乖離を検知する：

```text
/pci-drift-report docs/designs/checkout.md src/payments/ infra/terraform/
```

---

## スキル一覧

| スキル | 実行モデル | 用途 | 出力成果物 |
| :--- | :--- | :--- | :--- |
| [`/pci-scope`](skills/pci-scope/SKILL.md) | ステートフル（親） | 既存設計書・コード・IaC から PAN/SAD 経路を抽出し、CDE / Connected-to / Out-of-Scope 分類と縮小案を整理 | `pci_scope_map.md` |
| [`/pci-review`](skills/pci-review/SKILL.md) | ステートレス並列（`Mode: REVIEW`） | 設計書・コード・IaC・Git 差分に対するフル PCI-DSS v4.0.1 監査（自動フィルタ・任意 CLI スキャナ連携対応） | `pci_review_report.md` |
| [`/pci-review-loop`](skills/pci-review-loop/SKILL.md) | ステートレス並列（`Mode: REVIEW`） | プリセット（`quick-pr`, `design-only`, `iac-only`, `client-payment-page`）や監査役・要件番号指定による軽量反復レビュー | `pci_review_report.md` |
| [`/pci-resolve`](skills/pci-resolve/SKILL.md) | ステートフル（親） | `Blocker` → `Major` → `Nit` 順に対話で修正パッチ適用、または期限付き補償コントロール / TRA を記録 | 修正対象ファイル + `pci_resolution_log.md` |
| [`/pci-drift-report`](skills/pci-drift-report/SKILL.md) | ステートレス並列（`Mode: DRIFT`） | 承認済み設計書・`pci_scope_map.md` と現行コード・IaC のコンプライアンス乖離・スコープ拡大を検知 | `pci_drift_report.md` |

---

## ステートレス監査役

6 体の監査役はすべて厳格な読み取り専用・会話履歴ゼロで動作し、`Mode: REVIEW` と `Mode: DRIFT` の両方に対応します。

| エージェント | 担当 PCI-DSS v4.0.1 要件 | 主な監査観点 |
| :--- | :--- | :--- |
| [`pci-scope-boundary`](agents/scope_boundary.md) | Req 1, 2, 5 (IaC), 6.3.3, 6.4.1–6.4.2 (IaC), 11.1–11.5, 11.6.1 (Infra), Appendix A1 | CDE ネットワーク分離、SG/VPC/NetworkPolicy、デフォルト設定排除、WAF/FIM/IDS、CDN ヘッダ、マルチテナント分離 |
| [`pci-data-crypto`](agents/data_crypto.md) | Req 3, 4, 12.3.3 | 認可後 SAD 保存禁止、PAN マスキング・鍵付きハッシュ（`3.5.1.1`）、ディスク暗号制限（`3.5.1.2`）、KMS、TLS 1.2+/1.3、暗号スイート棚卸 |
| [`pci-auth-access`](agents/auth_access.md) | Req 7, 8, 9 (POI/物理IF) | 最小権限 RBAC/IAM、全 CDE アクセスの MFA（`8.4.2`）、パスワード12文字以上（`8.3.6`）、15分タイムアウト（`8.2.8`）、POI 改ざん検知 |
| [`pci-appsec-client`](agents/appsec_client.md) | Req 5 (App), 6, 11.6.1 (Client) | セキュアコーディング、SBOM/SCA、**Req 6.4.3 決済ページスクリプト認可・SRI/CSP**、**Req 11.6.1 改ざん検知** |
| [`pci-logging-audit`](agents/logging_audit.md) | Req 10, 12.10 | 監査ログ必須 6 項目・7 イベント、**ログ/APM/例外への PAN・SAD 誤出力防止**、改ざん防止・12ヶ月保持、自動レビュー（`10.4.1.1`）、NTP、制御障害検知（`10.7.2`） |
| [`pci-scope-challenger`](agents/scope_challenger.md) | スコープ整理, Req 12.3.1–12.3.2, 12.5.2, 12.8–12.9 | 不要な CDE 肥大化へのツッコミ（Hosted Fields / トークン化提案）、PSP 責任分界点、TRA 漏れ、設計曖昧性の検出 |
| [`pci-synthesizer`](agents/synthesizer.md) | 後段集約・判定 | 重複統合、`pci_resolution_log.md` の有効先送り照合・期限切れ昇格、決定的 Verdict 判定、レポート出力 |

---

## オフライン検証テスト

ゼロ依存の整合性・アダプタ隔離・リンク切れ・Luhn PAN マスキング検証テストを実行できます：

```sh
python3 -m unittest discover -s tests -v
```

---

## ライセンス

[Apache License 2.0](LICENSE) — Copyright 2026 irihit.
