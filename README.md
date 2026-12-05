<p align="center">
  <img src="assets/logo.svg" width="160" height="160" alt="PCI-DSS v4.0.1 Engineering Guard Logo">
</p>

<h1 align="center">PCI-DSS v4.0.1 Engineering Guard (<code>pci-dss-agent-plugins</code>)</h1>

<p align="center">
  <strong>Design with context. Audit PCI-DSS v4.0.1 with fresh eyes.</strong><br>
  Shift-left PCI-DSS v4.0.1 compliance review plugin for design docs, source code, and IaC.
</p>

<p align="center">
  <strong>English</strong> &ensp;·&ensp; <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="#install">Install</a> &ensp;·&ensp;
  <a href="#quickstart">Quickstart</a> &ensp;·&ensp;
  <a href="#skills">Skills</a> &ensp;·&ensp;
  <a href="#stateless-auditors">Auditors</a> &ensp;·&ensp;
  <a href="docs/harnesses.md">Harnesses</a>
</p>

---

## Overview

`pci-dss-agent-plugins` adapts the **Elephant-Goldfish Model** dual-memory architecture (stateful orchestrator + stateless fresh-eyes reviewers) to shift-left **PCI-DSS v4.0.1** engineering reviews (including all future-dated requirements that became mandatory on **March 31, 2025**).

It is intentionally **review-focused**—auditing any Markdown design document (architecture specs, RFCs, ADRs, PRDs), application source code, IaC, or git PR diff without imposing a custom authoring workflow or template:

```mermaid
flowchart LR
    Inputs["Design Docs / RFCs / ADRs<br/>Code / IaC / Git PR Diff"] --> Scope["/pci-scope<br/>Map & Minimize CDE"]
    Inputs --> Review["/pci-review or /pci-review-loop<br/>6 Stateless Read-Only Auditors"]
    Scope --> Review
    Review --> Resolve["/pci-resolve<br/>Patch or Log Compensating Control / TRA"]
    Resolve --> Drift["/pci-drift-report<br/>Baseline vs Live Code & IaC"]
```

### Core Guarantees
- **Fresh-Eyes Isolation**: All 6 PCI-DSS domain auditors run in isolated read-only subagent contexts with zero parent conversation history and zero visibility into prior deferrals (`pci_resolution_log.md`). If subagent isolation is unavailable or any required file is unreadable, the verdict is **`Incomplete`** (never a false `Pass`).
- **Template-Agnostic Design & Code Review**: Audit any Markdown design document, RFC, ADR, PRD, source code, Terraform/Kubernetes/CloudFormation/Dockerfiles, or git diffs (`--diff main...HEAD`) with zero template lock-in.
- **Role & SAQ Profile Aware**: Supports `Merchant` vs. `Service Provider` (activating Req 3.6.1.1, Req 10.7.1, Req 11.4.6, Req 11.5.1.1, and Appendix A1) and `SAQ A` / `SAQ A-EP` / `SAQ D` / `ROC`, defaulting conservatively to `Merchant / SAQ D` while actively recommending `SAQ A` scope reductions (Hosted Fields / Redirect / Tokenization).
- **Holistic vs. Scoped Reviews**: Full design docs get holistic coverage; partial code/IaC/PR reviews move out-of-layer controls to non-blocking `Unverified / Outside Artifact Scope` so daily PRs stay high-signal.
- **Mechanical PAN Redaction**: Optional local CLI scanner wrapper (`scripts/run_scanners.py` for `gitleaks`, `semgrep`, `checkov`, `trivy`) deterministically masks Luhn-valid 13–19 digit PANs to `BIN(6)******LAST(4)` before output enters LLM context.

> **Disclaimer**: This plugin provides shift-left engineering guidance and does **not** replace a Qualified Security Assessor (QSA), formal ROC/SAQ attestation, ASV scanning, or penetration testing.

---

## Install

### Antigravity

```sh
agy plugin install https://github.com/irihit/pci-dss-agent-plugin
```

Or link locally for Antigravity IDE and restart:

```sh
ln -s /path/to/pci-dss-agent-plugin ~/.gemini/config/plugins/pci-dss-agent-plugins
```

### Claude Code

```sh
claude plugin marketplace add irihit/pci-dss-agent-plugin
claude plugin install pci-dss-agent-plugins@pci-dss-agent-plugins
```

See [Claude Code & Cowork guide](docs/claude.md).

### Codex

```sh
codex plugin marketplace add irihit/pci-dss-agent-plugin
codex plugin add pci-dss-agent-plugins@pci-dss-agent-plugins
```

See [Codex guide](docs/codex.md).

### Cursor

```sh
target="$HOME/.cursor/plugins/local/pci-dss-agent-plugins"
mkdir -p "$(dirname "$target")"
mkdir "$target" && cp -R .cursor-plugin skills agents resources scripts docs LICENSE "$target/"
```

Reload Cursor and see [Cursor guide](docs/cursor.md) and the full [Harnesses matrix](docs/harnesses.md).

---

## Quickstart

Review an existing design doc, backend payment handler, and Terraform IaC together:

```text
/pci-review docs/designs/checkout.md src/payments/ infra/terraform/
```

Run a fast PR diff audit for PAN/SAD leaks, log leaks, and unintended CDE scope expansion:

```text
/pci-review-loop --preset quick-pr --diff main...HEAD
```

Opt in to pre-scanning with locally installed `gitleaks` / `semgrep` / `checkov` / `trivy` (PAN-redacted automatically):

```text
/pci-review --with-scanners src/payments/ infra/terraform/
```

Walk through findings interactively and apply patches or log formal Compensating Control / TRA deferrals:

```text
/pci-resolve
```

Detect compliance drift between approved design docs and live code/IaC:

```text
/pci-drift-report docs/designs/checkout.md src/payments/ infra/terraform/
```

---

## Skills

| Skill | Mode | Purpose | Output Artifact |
| :--- | :--- | :--- | :--- |
| [`/pci-scope`](skills/pci-scope/SKILL.md) | Stateful Parent | Map Account Data/SAD flows, classify CDE / Connected-to / Out-of-Scope, set `EntityRole` & `ComplianceProfile`, and recommend scope reductions. | `pci_scope_map.md` |
| [`/pci-review`](skills/pci-review/SKILL.md) | Stateless Parallel Swarm (`Mode: REVIEW`) | Full PCI-DSS v4.0.1 audit of design docs, code, IaC, and git diffs with smart applicability filtering and optional redacted CLI pre-scan. | `pci_review_report.md` |
| [`/pci-review-loop`](skills/pci-review-loop/SKILL.md) | Stateless Parallel Swarm (`Mode: REVIEW`) | Fast targeted/iterative audit via presets (`quick-pr`, `design-only`, `iac-only`, `client-payment-page`), custom auditors, or requirement filters. | `pci_review_report.md` |
| [`/pci-resolve`](skills/pci-resolve/SKILL.md) | Stateful Parent | Severity-ordered (`Blocker` → `Major` → `Nit`) interactive remediation or formal deferral logging with `Fingerprint` and `YYYY-MM-DD` expiration. | Updated targets + `pci_resolution_log.md` |
| [`/pci-drift-report`](skills/pci-drift-report/SKILL.md) | Stateless Parallel Swarm (`Mode: DRIFT`) | Fresh-eyes comparison of approved design docs / `pci_scope_map.md` against current source code and IaC. | `pci_drift_report.md` |

---

## Stateless Auditors

All 6 auditors are strictly read-only, receive zero parent conversation history, and support both `Mode: REVIEW` and `Mode: DRIFT`.

| Agent | PCI-DSS v4.0.1 Ownership | Primary Focus |
| :--- | :--- | :--- |
| [`pci-scope-boundary`](agents/scope_boundary.md) | Req 1, 2, 5 (IaC), 6.3.3, 6.4.1–6.4.2 (IaC), 11.1–11.5, 11.6.1 (Infra), Appendix A1 | CDE segmentation, SG/VPC/NetworkPolicy, default hardening, WAF/FIM/IDS, CDN headers, multi-tenant isolation |
| [`pci-data-crypto`](agents/data_crypto.md) | Req 3, 4, 12.3.3 | Zero post-auth SAD storage, PAN masking/keyed-hash (`3.5.1.1`), disk encryption limits (`3.5.1.2`), KMS, TLS 1.2+/1.3, cipher inventory |
| [`pci-auth-access`](agents/auth_access.md) | Req 7, 8, 9 (Eng/POI) | Least-privilege RBAC/IAM, MFA for all CDE access (`8.4.2`), password >=12 (`8.3.6`), 15m idle timeout (`8.2.8`), POI tamper interfaces |
| [`pci-appsec-client`](agents/appsec_client.md) | Req 5 (App), 6, 11.6.1 (Client) | Secure coding, SBOM/SCA, **Req 6.4.3 payment-page script authorization/SRI/CSP**, **Req 11.6.1 client tamper detection** |
| [`pci-logging-audit`](agents/logging_audit.md) | Req 10, 12.10 | Mandatory 6 log fields & 7 event types, **PAN/SAD log-leak prevention**, immutable 12-month retention, automated review (`10.4.1.1`), NTP, control failure alerts (`10.7.2`) |
| [`pci-scope-challenger`](agents/scope_challenger.md) | Scoping, Req 12.3.1–12.3.2, 12.5.2, 12.8–12.9 | Challenging unnecessary CDE expansion (Hosted Fields/Tokenization), TPSP responsibility matrix, TRA requirements, design clarity |
| [`pci-synthesizer`](agents/synthesizer.md) | Post-Hoc Aggregation | Deduplicates findings, reconciles valid deferrals in `pci_resolution_log.md`, escalates expired deferrals, computes deterministic Verdict |

---

## Verification Tests

Run the zero-dependency offline integrity, adapter isolation, link, Luhn redaction, and fixture safety suite:

```sh
python3 -m unittest discover -s tests -v
```

---

## License

[Apache License 2.0](LICENSE) — Copyright 2026 irihit.
