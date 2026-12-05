# Design Specification: `pci-dss-agent-plugins`

**Date:** 2026-12-05
**Status:** Ready for User Approval (Builder Check Complete)
**Plugin Name:** `pci-dss-agent-plugins`
**Display Name:** PCI-DSS v4.0.1 Engineering Guard
**Command Prefix:** `/pci-*`
**Author / Owner:** `irihit`
**Repository:** `https://github.com/irihit/pci-dss-agent-plugin`
**Target Harnesses:** Antigravity, Claude Code, Codex, Cursor
**License:** Apache-2.0

---

## 1. Intent & Why

Software and infrastructure engineers frequently introduce PCI-DSS v4.0.1 compliance violations during system design, application coding, and Infrastructure-as-Code (IaC) authoring—such as unnecessary Cardholder Data Environment (CDE) scope expansion, Primary Account Number (PAN) or Sensitive Authentication Data (SAD) leakage into logs or databases, weak cryptography/TLS configurations, missing MFA on CDE access paths, unmanaged payment-page JavaScript (Req 6.4.3), or missing tamper-detection headers (Req 11.6.1).

Reviewing these artifacts inside the same AI session that authored the design or code suffers from confirmation bias and tacit context blindness. Inspired by the **Elephant-Goldfish Model** dual-memory architecture, `pci-dss-agent-plugins` separates a **stateful orchestrator** (which scopes CDE boundaries, runs reviews, and drives interactive remediation) from **stateless, read-only, fresh-eyes specialist auditors** (which receive zero prior conversation history and inspect design docs, source code, IaC, and PR diffs strictly against PCI-DSS v4.0.1 controls).

Because engineering teams already author design documents, RFCs, ADRs, and PRDs using their own workflows and templates, this plugin intentionally focuses on **scoping, auditing, resolving, and drift detection** rather than imposing a separate design-drafting workflow.

---

## 2. Goals, Non-Goals, and Anti-Goals

### Goals
1. **Shift-Left PCI-DSS v4.0.1 Review**: Detect PCI-DSS v4.0.1 violations (including all future-dated requirements that became mandatory on March 31, 2025) across:
   - Existing Markdown design documents (architecture specs, RFCs, ADRs, PRDs) without requiring template rewrites.
   - Application source code (backend APIs, payment handlers, frontend checkout pages, logging/error paths).
   - Infrastructure-as-Code (Terraform, Kubernetes manifests, CloudFormation, Dockerfiles).
   - Git PR diffs (`base...head`) and mixed multi-artifact targets (e.g., design doc + code + IaC together).
2. **True Stateless Fresh-Eyes Isolation**: Every domain auditor executes in a fresh subagent context with zero parent conversation history and read-only tool permissions—for both `/pci-review` (`/pci-review-loop`) and `/pci-drift-report`.
3. **Template-Agnostic Design Doc Interoperability**: Seamlessly review existing Markdown design documents regardless of authoring tool or template, apply fixes back to them via `/pci-resolve`, and detect compliance drift between approved design docs and live code/IaC via `/pci-drift-report`.
4. **Role & SAQ Profile Awareness**: Support `Merchant` vs. `Service Provider` entity roles and `SAQ A` / `SAQ A-EP` / `SAQ D` / `ROC` profiles (defaulting conservatively to `Merchant / SAQ D` when unspecified, while recommending SAQ A scope minimization whenever Hosted Fields / Redirect patterns are detected).
5. **4-Harness Portability**: Ship from a single canonical source of skills, agents, and PCI-DSS references that works natively across **Antigravity**, **Claude Code**, **Codex**, and **Cursor**.
6. **Actionable, Verifiable Findings**: Every finding maps to specific PCI-DSS v4.0.1 requirement IDs, exact file/line or section evidence, deterministic severity (`Blocker` / `Major` / `Nit`), concrete remediation, and a deterministic verification method.

### Non-Goals
1. **General Design / PRD Authoring**: No `/pci-draft` skill; general design authoring remains in the team's preferred workflow.
2. **Formal QSA / ROC / SAQ Attestation**: Does not generate legal attestation packages, replace a Qualified Security Assessor (QSA), or perform external ASV network scans / penetration tests.
3. **Autonomous Production Changes**: Never applies cloud changes, pushes git branches, opens PRs, or installs third-party CLI tools automatically.
4. **Additional Harnesses in v0.1.0**: Windsurf, GitHub Copilot, and OpenCode adapters are out of scope for the initial release.

### Anti-Goals (Failure Conditions Even If Code Runs)
1. **Silent In-Thread Fallback**: Simulating "stateless auditors" inside the parent thread when subagent spawning is unavailable. If fresh-context subagents cannot be launched, the review or drift check MUST stop and report `Incomplete`.
2. **False-Pass Optimism**: Returning a `Pass` verdict when an auditor failed to launch, timed out, or could not read the target file or bundled PCI-DSS control reference. Any missing read MUST yield `Incomplete`.
3. **Live PAN/SAD Echoing**: Copying raw 13–19 digit PAN sequences or CVV values verbatim into generated Markdown reports, scanner outputs, or chat responses. All suspected PANs MUST be masked (e.g., `411111******1111`) and referenced strictly by `file:line`.
4. **Template Lock-In**: Rejecting an existing design document or arbitrary repo layout because it lacks custom PCI headings.
5. **Cross-Layer PR Noise**: Flagging infrastructure-only controls (e.g., NTP Req 10.6) as blocking `Major` failures during a focused application-code PR review instead of classifying them as `Unverified / Outside Artifact Scope`.

---

## 3. Constraints

1. **Language Split (User Decision)**:
   - All plugin code, manifests, skills (`SKILL.md`), agent personas (`agents/*.md`), rules (`rules/AGENTS.md`), PCI-DSS references (`resources/*.md`), harness docs (`docs/*.md`), scripts (`scripts/*.py`), and primary `README.md` MUST be authored in **English**.
   - Provide a Japanese README at `README.ja.md` mirroring `README.md`.
   - Skills instruct agents to write user-facing chat responses and generated compliance reports in the user's active conversation language (defaulting to English).
2. **Naming, Identity & Ownership (User Decision)**:
   - Plugin `name`: `pci-dss-agent-plugins`
   - Skill/command prefix: `/pci-*` (`pci-scope`, `pci-review`, `pci-review-loop`, `pci-resolve`, `pci-drift-report`)
   - Agent names: `pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`, `pci-synthesizer`
   - Author / Marketplace Owner: `irihit`
   - Repository / Homepage: `https://github.com/irihit/pci-dss-agent-plugin`
3. **Antigravity Manifest Rules**:
   - Root `plugin.json` MUST contain only supported Antigravity top-level fields (`name`, `displayName`, `version`, `description`, `logo`, `suggestedPrompts` with exactly 3 prompts). Harness-specific metadata (`author`, `homepage`, `repository`, `agents`, `interface`, etc.) belongs in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `.cursor-plugin/plugin.json`.
   - `rules/AGENTS.md` MUST be plain Markdown with no YAML frontmatter.
4. **Canonical Persona Purity**:
   - Files in `agents/*.md` MUST NOT declare harness-specific `tools` or `permissionMode` fields in frontmatter. Tool restrictions belong exclusively in `.claude-plugin/agents/*.md` and `.cursor-plugin/agents/*.md`.
5. **Artifact-First Delivery**:
   - Full scope maps, audit reports, resolution logs, and drift reports MUST be written to files in the user's working directory (or an explicit `PCI artifact directory: <path>` override), never dumped in full into chat.

---

## 4. Approaches Considered

| Approach | Summary | Trade-Offs | Decision |
| :--- | :--- | :--- | :--- |
| **Approach A' (Selected): Review-Focused + 6 PCI-DSS Domain Specialists** | 5 review-centric skills (`/pci-scope`, `/pci-review`, `/pci-review-loop`, `/pci-resolve`, `/pci-drift-report`) backed by 6 domain-specialist read-only auditors (`scope-boundary`, `data-crypto`, `auth-access`, `appsec-client`, `logging-audit`, `scope-challenger`) + post-hoc `pci-synthesizer`. | **Pros:** Highest detection accuracy on nuanced PCI-DSS v4.0.1 requirements (Req 6.4.3, 11.6.1, 3.5.1.1, 8.4.2, 10.2, 12.3.3); unified cross-layer checks across design + code + IaC; integrates with any design-authoring workflow; `/pci-review-loop` provides fast targeted runs. **Cons:** Full `/pci-review` launches up to 6 auditors + synthesizer (moderate-to-high token cost). | **Selected** |
| **Approach B: Review-Focused + 3 Artifact-Axis Auditors** | Split auditors by artifact type (`pci-design-auditor`, `pci-code-auditor`, `pci-iac-auditor`) + synthesizer; each auditor checks all 12 requirements. | **Pros:** Fewer subagents, lower token cost and faster runtime. **Cons:** Dilutes auditor attention across all 12 requirements, increasing false negatives on specific v4.0.1 rules and cross-layer code+IaC inconsistencies. | Rejected |
| **Approach C: Strict 5-Stage Sequential Gated Review** | Run 5 sequential stages with mandatory human approval gates between every stage. | **Pros:** Rigorous for greenfield payment-platform architecture sign-offs. **Cons:** Too heavy for routine code, PR diff, and IaC reviews during daily engineering workflows. | Rejected |

**Why Approach A' Wins**: Because design authoring remains in each team's own workflow, this plugin's sole value is **catching real PCI-DSS v4.0.1 defects across design docs, code, and IaC with high precision**. Specializing stateless auditors by PCI-DSS control domain directly maximizes review depth while keeping `/pci-review-loop` and applicability filtering available for lightweight PR checks.

---

## 5. System Architecture (C4 Model on Mermaid)

### Level 1 & Level 2: Flat Parent-Dispatch + Post-Hoc Synthesizer Architecture

```mermaid
flowchart TB
    Engineer["Engineer (User)<br/>Authors Design Docs, Code & IaC"]

    subgraph Harness["Host Coding Agent Harness (Antigravity / Claude Code / Codex / Cursor)"]
        subgraph Parent["Stateful Parent Agent (Orchestrator)"]
            Skills["Canonical Skills (/pci-*)<br/>scope | review | review-loop | resolve | drift-report"]
            Rules["Always-On Rule<br/>rules/AGENTS.md & .cursor-plugin/rules/*.mdc"]
            Scanner["Optional CLI Wrapper (scripts/run_scanners.py)<br/>gitleaks / semgrep / checkov / trivy + Luhn PAN Redactor"]
        end

        subgraph IsolatedSwarm["Stateless Fresh-Eyes Subagent Layer (Zero Parent History, Read-Only)"]
            A1["pci-scope-boundary<br/>Req 1, 2, 5(IaC), 6.3.3/6.4.1-2(IaC), 11.1-11.5, 11.6.1(Infra)"]
            A2["pci-data-crypto<br/>Req 3, 4, 12.3.3"]
            A3["pci-auth-access<br/>Req 7, 8, 9(Eng Interfaces)"]
            A4["pci-appsec-client<br/>Req 5(App), 6, 11.6.1(Client)"]
            A5["pci-logging-audit<br/>Req 10, 12.10"]
            A6["pci-scope-challenger<br/>Scoping, Req 12.3.1-2, 12.5.2, 12.8"]
        end

        Syn["Post-Hoc pci-synthesizer<br/>(Subagent on AGY/Claude/Codex; Parent Rules on Cursor)<br/>Deduplicates, reconciles pci_resolution_log.md, writes report"]
    end

    subgraph Bundle["Plugin Bundle (pci-dss-agent-plugins)"]
        Knowledge["PCI-DSS v4.0.1 Reference<br/>resources/pci_dss_v4_0_1_controls.md<br/>resources/pci_report_templates.md"]
        Adapters["Harness Manifests & Adapters<br/>plugin.json | .claude-plugin/ | .codex-plugin/ | .cursor-plugin/"]
    end

    subgraph Workspace["Target Engineering Workspace"]
        Targets["Review Targets<br/>Design Docs | Source Code | IaC | Git Diff"]
        ResLog["Optional Deferral Ledger<br/>pci_resolution_log.md (Synthesizer-only)"]
        Artifacts["Generated Markdown Artifacts<br/>pci_scope_map.md | pci_review_report.md<br/>pci_resolution_log.md | pci_drift_report.md"]
    end

    Engineer -- "Slash command & approval decisions (Interactive Chat)" --> Skills
    Rules -- "Always-on constraints (System Prompt Injection)" --> Skills
    Skills -- "Optional user-approved scan (Local Python Subprocess)" --> Scanner
    Scanner -- "PAN-redacted scan summary path (File Path)" --> Skills
    Skills -- "Parallel flat dispatch: Mode + Role/SAQ + target + context (Subagent Tool API)" --> A1 & A2 & A3 & A4 & A5 & A6
    A1 & A2 & A3 & A4 & A5 & A6 -- "Read-only inspection (File Read / Grep / Glob)" --> Targets
    A1 & A2 & A3 & A4 & A5 & A6 -- "Read-only control lookup (File Read)" --> Knowledge
    A1 & A2 & A3 & A4 & A5 & A6 -- "Raw findings & read verification (Subagent Return Payload)" --> Skills
    Skills -- "Collected auditor reports + resolution log path (Subagent API / Local Execution)" --> Syn
    Syn -- "Reads active deferrals only during synthesis (File Read)" --> ResLog
    Syn -- "Consolidated report write (File Write)" --> Artifacts
    Skills -- "Remediation edits after user approval (File Edit)" --> Targets
    Skills -- "Compact summary + clickable links (Chat Response)" --> Engineer
```

**Topology Decision (Designer Call)**: The stateful parent ALWAYS dispatches applicable auditors directly in parallel, verifies every auditor started, read its required files, and returned cleanly, and THEN hands the collected outputs to `pci-synthesizer` as a **post-hoc aggregator** (invoked as a subagent with read+write tools on Antigravity/Claude Code/Codex, or executed directly by the parent following `agents/synthesizer.md` on Cursor and any harness restricting subagent writes). This eliminates nested-subagent incompatibilities across Cursor and Claude Cowork while giving the parent deterministic detection of `Incomplete` runs.

---

## 6. Repository Layout

```text
pci-dss-agent-plugin/
├── plugin.json                              # Antigravity root manifest (strict Antigravity fields)
├── LICENSE                                  # Apache-2.0 (Copyright irihit)
├── README.md                                # English documentation & quickstart
├── README.ja.md                             # Japanese documentation & quickstart
├── .gitignore
├── assets/
│   ├── logo.svg                             # Square >=128px high-contrast SVG logo (~10% margin)
│   └── icon.svg                             # Icon asset for harness listings
├── rules/
│   └── AGENTS.md                            # Antigravity always-on rule (plain Markdown, no frontmatter)
├── resources/
│   ├── pci_dss_v4_0_1_controls.md           # Authoritative PCI-DSS v4.0.1 engineering checklist (Req 1-12 + Appendix A1)
│   └── pci_report_templates.md              # Deterministic schemas for all 4 generated artifacts
├── scripts/
│   └── run_scanners.py                      # Zero-dependency Python CLI scanner wrapper with deterministic Luhn PAN & secret redactor
├── agents/                                  # Canonical harness-agnostic persona prompts (NO tool/permission fields)
│   ├── scope_boundary.md                    # name: pci-scope-boundary
│   ├── data_crypto.md                       # name: pci-data-crypto
│   ├── auth_access.md                       # name: pci-auth-access
│   ├── appsec_client.md                     # name: pci-appsec-client
│   ├── logging_audit.md                     # name: pci-logging-audit
│   ├── scope_challenger.md                  # name: pci-scope-challenger
│   └── synthesizer.md                       # name: pci-synthesizer
├── skills/                                  # Canonical skills shared by all 4 harnesses
│   ├── pci-scope/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   └── assets/icon.svg
│   ├── pci-review/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   └── assets/icon.svg
│   ├── pci-review-loop/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   └── assets/icon.svg
│   ├── pci-resolve/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   └── assets/icon.svg
│   └── pci-drift-report/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       └── assets/icon.svg
├── .claude-plugin/
│   ├── plugin.json                          # Claude Code manifest with explicit agents list
│   ├── marketplace.json
│   ├── icon.png                             # 256x256 PNG derived from assets/logo.svg
│   └── agents/                              # Thin adapters: omitClaudeMd: true, tools: [Read, Grep, Glob]
│       ├── scope_boundary.md
│       ├── data_crypto.md
│       ├── auth_access.md
│       ├── appsec_client.md
│       ├── logging_audit.md
│       ├── scope_challenger.md
│       └── synthesizer.md                   # Post-hoc aggregator: tools: [Read, Grep, Glob, Write] (no Agent/Bash)
├── .codex-plugin/
│   └── plugin.json                          # Codex manifest pointing to ./skills/
├── .agents/
│   └── plugins/
│       └── marketplace.json                 # Codex enterprise/CLI marketplace catalog
├── .cursor-plugin/
│   ├── plugin.json                          # Cursor manifest pointing to ./skills/, ./.cursor-plugin/agents/, ./.cursor-plugin/rules/
│   ├── marketplace.json
│   ├── assets/icon.svg
│   ├── rules/
│   │   └── pci-dss-agent-plugins.mdc        # Cursor runtime routing rule (alwaysApply: true)
│   └── agents/                              # Thin adapters: readonly: true, permissionMode: readonly, is_background: false (6 auditors only; parent synthesizes)
│       ├── scope_boundary.md
│       ├── data_crypto.md
│       ├── auth_access.md
│       ├── appsec_client.md
│       ├── logging_audit.md
│       └── scope_challenger.md
├── docs/
│   ├── harnesses.md                         # Support matrix, isolation mechanics, and verification limits
│   ├── claude.md                            # Claude Code & Cowork integration guide
│   ├── codex.md                             # Codex CLI & Desktop integration guide
│   └── cursor.md                            # Cursor local Agent integration guide
└── tests/
    ├── test_plugin_integrity.py             # Offline structural, manifest, adapter, redactor, and link validation suite
    └── fixtures/                            # Synthetic design doc, code, and IaC fixtures (zero Luhn-valid PANs)
        ├── sample_checkout_design.md
        ├── sample_payment_handler.py
        └── sample_cde_network.tf
```

---

## 7. Detailed Component Design

### 7.1 Entity Role & SAQ Profile Scoping (User Decision)

Every review and scope workflow supports two explicit metadata parameters (read automatically from `pci_scope_map.md` if present, or passed via prompt/intake):
- **`EntityRole`**: `Merchant` (default) | `Service Provider`
  - When `Service Provider` is set, auditors activate additional Service-Provider-only PCI-DSS v4.0.1 requirements: Req 3.6.1.1 SP key separation, Req 10.7.1 SP critical security control failure detection, Req 11.4.6 semi-annual segmentation penetration testing, Req 11.5.1.1 covert malware detection, Req 12.4.1/12.4.2 executive & quarterly compliance reviews, Req 12.5.2.1, Req 12.9 TPSP customer acknowledgments, and **Appendix A1** (multi-tenant service provider logical/access isolation).
- **`ComplianceProfile`**: `SAQ D` (default, conservative fallback) | `SAQ A` | `SAQ A-EP` | `ROC`
  - `SAQ A` (fully outsourced card processing via PSP Redirect / iFrame / Hosted Fields): focuses strongly on **Req 6.4.3** (payment-page script authorization/integrity), **Req 11.6.1** (tamper detection), **Req 2 / 8** (merchant admin access), and **Req 12.8** (TPSP responsibility matrix); verifies that NO PAN/SAD actually touches merchant servers (any server-side PAN handling immediately triggers a `Blocker` for SAQ A disqualification!).
  - `SAQ A-EP`: applies full web-tier, e-commerce server, TLS, logging, and client-side controls even when card data posts to a PSP.
  - `SAQ D` / `ROC`: full 12-requirement engineering scope.
  - Whenever `ComplianceProfile` is unspecified, `/pci-review` defaults to `Merchant / SAQ D` and instructs `pci-scope-challenger` to flag opportunities to narrow the architecture to `SAQ A`.

### 7.2 Skills (`/pci-*`)

All skills share these **Common Runtime Conventions**:
- **Harness Preamble**: Each `SKILL.md` directs Claude Code to `docs/claude.md`, Codex to `docs/codex.md`, and Cursor to `docs/cursor.md`, mapping subagent calls to `invoke_subagent` (Antigravity), `Agent` (Claude Code), `spawn_agent` with `fork_context: false` / `fork_turns: "none"` (Codex), or native read-only `Task` (Cursor).
- **Artifact Directory Resolution**: Writes artifacts to the working directory by default, or to `<path>` when `PCI artifact directory: <path>` is specified in the user prompt or instructions file (confirming with the user if a path resolves outside the working directory).
- **Zero In-Thread Simulation**: If isolated subagents cannot be spawned, `/pci-review`, `/pci-review-loop`, and `/pci-drift-report` MUST stop and report `Incomplete`.
- **Interaction Discipline**: Structured questions ask strictly one decision at a time and never modify workspace files without explicit user approval.

| Skill | Execution Model | Purpose | Primary Inputs | Output Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **`/pci-scope`** | Stateful Parent | Interactively extract Account Data (PAN/CHD) & SAD flows from existing design docs, code, or IaC; set `EntityRole` & `ComplianceProfile`; classify components into **CDE**, **Connected-to / Security-Impacting**, and **Out-of-Scope**; propose concrete scope-minimization refactors (PSP Hosted Fields, Redirect, Tokenization, P2PE, Segmentation). | Design doc(s), repo paths, or IaC dirs | `pci_scope_map.md` (with Mermaid C4 / data-flow diagram) |
| **`/pci-review`** | Flat Parallel Stateless Swarm (`Mode: REVIEW`) + Post-Hoc Synthesizer | Full PCI-DSS v4.0.1 audit of design docs, source code, IaC, git diffs, or mixed targets. Determines `EvaluationMode` (`Holistic` vs. `Scoped/Partial`), loads `pci_scope_map.md` if present, optionally runs `scripts/run_scanners.py` (with explicit user opt-in), dispatches applicable read-only auditors in parallel, and reconciles findings (including `pci_resolution_log.md` in synthesizer only). | `TargetPaths` and/or `--diff <ref>`, optional `ContextFiles`, optional `EntityRole` / `ComplianceProfile`, optional `--with-scanners` / `--all` | `pci_review_report.md` |
| **`/pci-review-loop`** | Flat Parallel Stateless Swarm (`Mode: REVIEW`) + Post-Hoc Synthesizer | Fast targeted or iterative audit. Accepts explicit auditor subset, presets (`quick-pr`, `design-only`, `iac-only`, `client-payment-page`), or PCI-DSS requirement filters (e.g., `Req 3, 10`). Supports iterative re-runs after fixes until active `Blocker` count = 0. | Target(s) + auditor list / preset / requirement filter | `pci_review_report.md` (or custom output path) |
| **`/pci-resolve`** | Stateful Parent | Interactive remediation of `pci_review_report.md` ordered `Blocker` → `Major` → `Nit`. For each finding, agrees with the user to either: (a) patch the design doc / code / IaC directly, or (b) record a formal deferral with Compensating Control / Customized Approach / TRA rationale, owner, and review expiration date (`YYYY-MM-DD`) in `pci_resolution_log.md`. Never silently drops a `Blocker`. | `ReportFile` (default: `pci_review_report.md`) | Updated target files + `pci_resolution_log.md` |
| **`/pci-drift-report`** | Flat Parallel Stateless Swarm (`Mode: DRIFT`) + Post-Hoc Synthesizer | Fresh-eyes compliance drift detection comparing an approved baseline (design doc and/or `pci_scope_map.md`) against current source code, IaC, and dependencies. Surfaces unreviewed PAN entry points, widened SG/FW rules, new payment-page scripts (Req 6.4.3), TLS downgrades, logging regressions, or IAM privilege creep. | `BaselineDocs` + `CodePaths` / `IaCPaths` | `pci_drift_report.md` |

#### Holistic vs. Scoped / Partial Artifact Semantics (Designer Call)
- **`EvaluationMode: Holistic`** (default when a system design doc—such as an architecture spec, RFC, ADR, or PRD—or a combined design+code+IaC bundle is provided): Missing required controls or undocumented boundaries within the declared `ComplianceProfile` are flagged as `Major` (or `Blocker` if directly violating a mandatory rule).
- **`EvaluationMode: Scoped`** (default when reviewing a single code file, backend/frontend directory, Terraform module, or `--diff <ref>` without a holistic design doc):
  - Defects directly observable *within* the supplied artifact's layer are rated `Blocker` / `Major` / `Nit` normally.
  - Mandatory controls belonging to a *different* layer not provided in the review (e.g., NTP Req 10.6 or S3 12-month log retention when reviewing a Python checkout handler, or IAM RBAC when reviewing a checkout `.tsx` component) are emitted under **`Unverified / Outside Artifact Scope`** — strictly non-blocking so routine PR reviews remain high-signal.

#### Smart Applicability Filter in `/pci-review`
- **Design docs / Mixed targets / `--all`**: Dispatch **all 6 auditors**.
- **Pure IaC targets** (`.tf`, K8s YAML, CloudFormation, `Dockerfile`, with no app source or HTML/JS): Dispatch `pci-scope-boundary` (which owns IaC-level WAF Req 6.4.1/6.4.2, container/host malware Req 5, OS patching Req 6.3.3, FIM/IDS Req 11.5, and CDN/Ingress security headers Req 11.6.1), `pci-data-crypto`, `pci-auth-access`, `pci-logging-audit`, and `pci-scope-challenger`. Skip `pci-appsec-client` and list it under `Skipped Auditors (with Rationale)` (noting client-side Req 6.4.3 script inventory as `Unverified / Outside Artifact Scope`).
- **Pure Frontend / Checkout UI targets** (HTML/TSX/JS/CSS only, no IaC): Dispatch `pci-appsec-client`, `pci-data-crypto`, `pci-logging-audit`, `pci-auth-access`, and `pci-scope-challenger`. Skip `pci-scope-boundary` only when zero network/CDN/CSP infra config files are present, and record the rationale.

#### Deterministic Local CLI Scanner Wrapper (`scripts/run_scanners.py`) (Designer Call)
- Stateless auditors NEVER invoke shell tools.
- When the user explicitly opts in (`--with-scanners` or interactive confirmation during `/pci-review` intake), the stateful parent invokes `python3 <PLUGIN_ROOT>/scripts/run_scanners.py --target <paths> --out <sanitized_report.md>`.
- `scripts/run_scanners.py` uses Python 3 standard library only (`subprocess`, `shutil`, `re`, `json`, `pathlib`), detects whichever of `gitleaks`, `semgrep`, `checkov`, and `trivy` are installed on `$PATH`, runs them in read-only mode, and **deterministically redacts** every 13–19 digit Luhn-valid PAN candidate (to `BIN(6)******LAST(4)`) and matched secret value *before* writing `<sanitized_report.md>`.
- The parent passes `<sanitized_report.md>` as explicit read-only context to the auditors so they map scanner hits to PCI-DSS v4.0.1 requirements without ever exposing raw PANs to the LLM context.

---

### 7.3 Stateless Auditors (Full 12-Requirement Partition + Post-Hoc Synthesizer)

Every canonical auditor in `agents/*.md` supports two explicit modes passed by the parent:
- **`Mode: REVIEW`**: Audit `TargetPaths` (under `EvaluationMode`, `EntityRole`, `ComplianceProfile`) against `resources/pci_dss_v4_0_1_controls.md`.
- **`Mode: DRIFT`**: Compare `BaselineDocs` against current `CodePaths`/`IaCPaths` and report compliance regressions, newly introduced violations, or unapproved scope expansion.

Every canonical auditor enforces the **Universal PCI Auditor Mandates**:
1. Strict read-only: never edit files, run shell commands, call MCP tools, or fetch URLs.
2. Stateless isolation: zero parent conversation history; never read `pci_resolution_log.md`.
3. Mandatory read verification: read target files and `resources/pci_dss_v4_0_1_controls.md` before issuing any finding; if any required file is unreadable, return `Status: Incomplete` with the exact unreadable path.
4. PAN/SAD redaction: never output raw card numbers, track data, or CVVs; redact to `BIN(6)******LAST(4)` and cite `file:line`.
5. No sycophancy or vague qualifiers: output strictly structured findings matching the canonical schema.

| Agent Name | File | PCI-DSS v4.0.1 Requirement Ownership (Complete 1–12 + A1) | Key Engineering Inspection Vectors |
| :--- | :--- | :--- | :--- |
| **`pci-scope-boundary`** | `agents/scope_boundary.md` | **Req 1, 2, 5 (IaC/Host/Container), 6.3.3 (OS/Base Image Patching), 6.4.1–6.4.2 (WAF Infra), 11.1–11.5 (Scans, Segmentation, IDS/IPS, FIM, Covert Malware), 11.6.1 (CDN/Ingress Headers), App A1 (SP Multi-Tenant Isolation)** | CDE segmentation, VPC/SG/NACL/K8s NetworkPolicy, `0.0.0.0/0` ingress/egress, default configs/ports, IaC WAF & CDN/Ingress security header enforcement, base-image/OS patching, FIM/IDS/IPS/anti-malware agents (Req 11.5.1.1, 11.5.2), authenticated internal scan readiness (Req 11.3.1.2), semi-annual SP segmentation testing (Req 11.4.6). |
| **`pci-data-crypto`** | `agents/data_crypto.md` | **Req 3, 4, 12.3.3 (Cryptographic Cipher & Protocol Inventory)** | Zero post-auth SAD storage (CVV/CVC, track, PIN), PAN storage minimization & automated purge, display masking (max first 6 / last 4), keyed-hash PAN rules (Req 3.5.1.1), disk-level encryption limits (Req 3.5.1.2), KMS/rotation/split-knowledge, TLS 1.2+/1.3 strong ciphers, no PAN in URLs/cookies/queues/email, documented cipher/protocol inventory (Req 12.3.3). |
| **`pci-auth-access`** | `agents/auth_access.md` | **Req 7, 8, 9 (Engineering-Relevant Physical/POI/Media Interfaces)** | Least-privilege RBAC/IAM, deny-by-default, MFA for all CDE & non-console admin access (Req 8.4.2), password >=12 chars (Req 8.3.6), idle session timeout <=15 min (Req 8.2.8), lockout rules, zero shared/generic/hardcoded credentials, scoped service accounts, and physical/POI device/media tamper & key-injection controls when POI/hardware endpoints appear in design docs (N/A for pure cloud software). |
| **`pci-appsec-client`** | `agents/appsec_client.md` | **Req 5 (App/Upload Malware), 6 (SDLC, Secure Coding, SCA/SBOM, Req 6.4.3 Payment-Page Script Integrity), 11.6.1 (Client-Side Payment-Page Tamper Detection)** | OWASP Top 10 injection/XSS/SSRF/CSRF/deserialization, input validation, file-upload malware scanning, dependency/SBOM hygiene, **Req 6.4.3** payment-page script authorization, integrity (SRI/CSP), & inventory, **Req 11.6.1** HTTP header & payment-page script/content tamper-detection alerting. |
| **`pci-logging-audit`** | `agents/logging_audit.md` | **Req 10 (incl. 10.4.1.1 Automated Log Review, 10.6 Time Sync, 10.7.1–10.7.2 Control Failure Detection), 12.10 (Incident Response Hooks)** | 7 mandatory log elements (Req 10.2.2) & events (Req 10.2.1.1–10.2.1.7), **strict prohibition on logging PAN/SAD in app logs, HTTP dumps, error traces, APM/Sentry, and analytics**, tamper-evident append-only storage, 12-month retention (3 months immediate), automated log review alerting (Req 10.4.1.1), critical security control failure alerts (Req 10.7.2 for SP / 10.7.1), NTP sync (Req 10.6), IR telemetry hooks (Req 12.10). |
| **`pci-scope-challenger`** | `agents/scope_challenger.md` | **Scoping, Req 12.3.1–12.3.2 (TRAs & Customized Approach), Req 12.5.2 (Scope Documentation), Req 12.8 / 12.9 (TPSP/PSP Responsibility Matrix), Cross-Cutting Clarity** | Challenges unnecessary CDE scope ("move PAN off backend to PSP Hosted Fields / Redirect / Tokenization for SAQ A"), checks TPSP/PSP responsibility boundaries (Req 12.8), exposes unstated trust assumptions, missing C4/data-flow diagrams, untestable security controls, missing TRA requirements (Req 12.3.1), and PR changes silently pulling Out-of-Scope services into CDE/Connected-to scope. |
| **`pci-synthesizer`** | `agents/synthesizer.md` | **Post-Hoc Aggregation, Deferral Reconciliation & Report Generation** | Deduplicates findings across auditors, preserves all mapped PCI-DSS v4.0.1 Req IDs, reads `pci_resolution_log.md` (if present) to reconcile active non-expired deferrals (matching `Req ID + Affected Scope + Finding Fingerprint`), flags expired deferrals as active `Major`, enforces deterministic Severity & Overall Verdict rules, separates `Unverified / Outside Artifact Scope`, and writes `pci_review_report.md` or `pci_drift_report.md`. |

#### Deterministic Severity, Deferral & Verdict Rubric
- **`Blocker`**: Direct violation of a mandatory in-scope PCI-DSS v4.0.1 control (e.g., post-auth SAD storage, unencrypted PAN at rest/in transit, PAN/CVV logged in plaintext, missing MFA for CDE access, unsegmented public-to-CDE DB access, SAQ-A server handling raw PAN, unmanaged third-party JS on a payment page violating Req 6.4.3).
- **`Major`**: Significant compliance gap within the evaluated layer, missing required control specification in a Holistic design doc, undocumented CDE boundary, expired deferral in `pci_resolution_log.md`, or missing automated log review / tamper-detection design (Req 10.4.1.1 / 11.6.1).
- **`Nit`**: Defense-in-depth hardening, documentation clarity, or minor alignment improvement where the baseline PCI-DSS requirement is met.
- **`Unverified / Outside Artifact Scope`** (non-blocking): Mandatory controls belonging to layers not present in a `Scoped` review.
- **`Deferred (Compensating Control / TRA Logged)`** (non-blocking when non-expired): Findings matched by `pci-synthesizer` against a valid, non-expired entry in `pci_resolution_log.md` (auditors remain blind to deferrals so fresh-eyes independence is preserved).
- **Overall Verdict** (computed strictly over **Active** findings):
  - `Incomplete`: Any dispatched auditor failed to launch, timed out, or could not read required target/standard files.
  - `Fail`: Not `Incomplete` AND active `Blocker >= 1`.
  - `Conditional Pass`: Not `Incomplete` AND active `Blocker == 0` AND active `Major >= 1`.
  - `Pass`: Not `Incomplete` AND active `Blocker == 0` AND active `Major == 0`.

#### Deterministic Finding Schema
Every active finding MUST contain:
1. `Finding ID` (e.g., `PCI-001`) and stable `Fingerprint` (`<req-id>::<normalized-path-or-section>::<short-slug>`) for deferral matching
2. `Severity` (`Blocker` | `Major` | `Nit`)
3. `PCI-DSS v4.0.1 Requirement(s)` (e.g., `Req 3.3.1, Req 10.2.2`)
4. `Source Auditor(s)`
5. `Affected Scope` (exact `path:line` or document section heading)
6. `Evidence` (factual quote/observation, PAN-redacted)
7. `Compliance Impact` (why this fails PCI-DSS v4.0.1 or expands CDE scope)
8. `Concrete Remediation` (actionable design/code/IaC change)
9. `Verification Method` (automated test, IaC policy check, manual acceptance check, or runtime probe)

---

### 7.4 Multi-Harness Adapters & Runtime Details

| Harness | Manifest(s) | Agent Registration & Isolation | Synthesis Strategy |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `plugin.json` | Canonical `agents/*.md` via `invoke_subagent` (flat parallel dispatch from parent) | Post-hoc `pci-synthesizer` via `invoke_subagent` |
| **Claude Code** | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | `.claude-plugin/agents/*.md`: 6 auditors declare `omitClaudeMd: true`, `tools: [Read, Grep, Glob]`, `model: inherit`; `synthesizer.md` declares `tools: [Read, Grep, Glob, Write]`, `model: inherit` (no `Agent`/`Bash`) | Post-hoc `pci-dss-agent-plugins:pci-synthesizer` (flat parent dispatch works identically in Claude Code and Claude Cowork) |
| **Codex** | `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `skills/*/agents/openai.yaml` | General-purpose subagents via `spawn_agent` with explicit `fork_context: false` / `fork_turns: "none"`, reading canonical `agents/*.md` from resolved plugin root | Post-hoc `pci-synthesizer` subagent or parent synthesis |
| **Cursor** | `.cursor-plugin/plugin.json`, `.cursor-plugin/marketplace.json`, `.cursor-plugin/rules/pci-dss-agent-plugins.mdc` | `.cursor-plugin/agents/*.md` for the 6 auditors (`readonly: true`, `permissionMode: readonly`, `model: inherit`, `is_background: false`) | Parent executes `agents/synthesizer.md` synthesis rules directly (no unrestricted synthesizer child) |

---

## 8. Verification Plan

1. **Automated Offline Integrity & Redaction Suite (`tests/test_plugin_integrity.py`)**:
   - Runnable via `python3 -m unittest discover -s tests` (and `pytest` if installed) with zero third-party dependencies.
   - Asserts:
     - All 7 JSON manifests/catalogs parse cleanly and share `name: "pci-dss-agent-plugins"`, `version: "0.1.0"`, and owner `irihit`.
     - Root `plugin.json` contains **only** Antigravity-supported top-level keys (`name`, `displayName`, `version`, `description`, `logo`, `suggestedPrompts`) and exactly 3 non-empty `suggestedPrompts`.
     - `rules/AGENTS.md` exists and has NO YAML frontmatter (`---` at line 1).
     - All 5 skills have valid `SKILL.md` frontmatter (`name` starts with `pci-`, non-empty `description`), matching `agents/openai.yaml`, and valid `assets/icon.svg`.
     - All 7 canonical agents exist in `agents/*.md` with valid frontmatter and NO harness-specific `tools`/`permissionMode` keys; all 6 auditors support both `Mode: REVIEW` and `Mode: DRIFT`.
     - All 6 Claude auditor adapters declare `omitClaudeMd: true` and `tools: [Read, Grep, Glob]`; Claude synthesizer declares `tools: [Read, Grep, Glob, Write]` (no `Agent`, no `Bash`).
     - All 6 Cursor auditor adapters declare `readonly: true`, `permissionMode: readonly`, `is_background: false`; no Cursor synthesizer adapter exists.
     - `scripts/run_scanners.py` deterministically redacts synthetic Luhn-valid 16-digit PANs (with spaces/dashes/contiguous digits) and secret patterns while leaving non-PAN identifiers intact.
     - All relative links in `README.md`, `README.ja.md`, and `docs/*.md` resolve to existing files.
     - Synthetic fixtures in `tests/fixtures/` contain zero real or Luhn-valid live card numbers.
2. **Manual / Live Smoke Verification (Post-Build)**:
   - Optional local Antigravity symlink (`~/.gemini/config/plugins/pci-dss-agent-plugins`) and inventory check.
   - Dry-run `/pci-review` against `tests/fixtures/` to confirm end-to-end multi-auditor isolation and report synthesis.

---

## 9. Decision Ownership

### Decided by User
- Target audience & purpose: software/infrastructure engineers shifting PCI-DSS v4.0.1 compliance left across design docs, code, and IaC.
- Review-focused 5-skill lifecycle independent of any specific design-authoring tool (no competing `/pci-draft`).
- Architecture: Approach A' (6 PCI-DSS v4.0.1 domain-specialist stateless auditors + synthesizer).
- Entity Role (`Merchant` / `Service Provider`) & SAQ Profile (`SAQ A` / `SAQ A-EP` / `SAQ D` / `ROC`) scoping, defaulting conservatively to `Merchant / SAQ D` with SAQ-A scope-minimization recommendations.
- Target harnesses: Antigravity, Claude Code, Codex, Cursor.
- Plugin name: `pci-dss-agent-plugins`; command prefix: `/pci-*`; owner/repo: `irihit` / `https://github.com/irihit/pci-dss-agent-plugin`.
- Language: English for all plugin code, skills, agents, resources, docs, scripts, and `README.md`; Japanese translation in `README.ja.md`.

### Designer Calls (Reviewable by User)
1. **Complete 12-Requirement Partition**: Assigned Req 9 (engineering/POI interfaces) to `pci-auth-access`, Req 11.1–11.5 & IaC-level Req 5/6.3.3/6.4.1–6.4.2/11.6.1(infra) to `pci-scope-boundary`, Req 12.3.3 to `pci-data-crypto`, and Req 12.3.1–12.3.2/12.5.2/12.8–12.9 to `pci-scope-challenger`, ensuring zero dropped controls even on pure-IaC runs.
2. **Flat Parent-Dispatch + Post-Hoc Synthesizer**: Parent dispatches all applicable auditors directly in parallel and invokes `pci-synthesizer` afterward (or runs synthesis in parent on Cursor), eliminating nested-subagent incompatibilities across harnesses.
3. **Holistic vs. Scoped Evaluation Semantics**: Partial code/IaC/PR reviews place out-of-layer controls into a non-blocking `Unverified / Outside Artifact Scope` section instead of inflating `Major` false positives.
4. **Synthesizer-Only Deferral Reconciliation**: Auditors remain blind to `pci_resolution_log.md`; `pci-synthesizer` reconciles non-expired deferrals into a separate non-blocking section (flagging expired deferrals as active `Major`).
5. **Fresh-Eyes Isolation for `/pci-drift-report`**: `/pci-drift-report` dispatches the stateless auditors in `Mode: DRIFT`, while `/pci-scope` remains interactive in the stateful parent.
6. **Bundled Zero-Dependency Scanner Redactor (`scripts/run_scanners.py`)**: Mechanically redacts Luhn-valid PANs and secrets before scanner output ever enters LLM context or temp files.
7. **Strict `Incomplete` Verdict & Artifact Override**: Unreadable targets/standards always yield `Incomplete` (never false `Pass`); supports `PCI artifact directory: <path>` override.

### Left to the Builder
- Visual artwork details of `assets/logo.svg`, `assets/icon.svg`, `.claude-plugin/icon.png`, and per-skill `assets/icon.svg` (subject to square >=128px, high-contrast, ~10% margin constraints).
- Exact prose wording inside `resources/pci_dss_v4_0_1_controls.md` and `resources/pci_report_templates.md`, provided all 12 requirements (plus Appendix A1 and March 31, 2025 mandatory v4.0.1 controls) and Section 7 schemas are covered completely.
- Git repository initialization (`git init`) and commit granularity during implementation.
