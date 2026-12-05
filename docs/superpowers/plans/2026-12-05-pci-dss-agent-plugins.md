# `pci-dss-agent-plugins` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `pci-dss-agent-plugins`, a multi-harness (Antigravity, Claude Code, Codex, Cursor), review-focused PCI-DSS v4.0.1 engineering compliance plugin modeled on the Elephant-Goldfish Model dual-memory architecture.

**Architecture:** A single canonical plugin bundle (`skills/`, `agents/`, `resources/`, `rules/AGENTS.md`, `scripts/run_scanners.py`) paired with thin harness manifests and read-only subagent adapters (`.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`, `.cursor-plugin/`). Stateful skills orchestrate flat parallel dispatch of 6 domain-specialist read-only auditors (`Mode: REVIEW` and `Mode: DRIFT`) and reconcile findings post-hoc via `pci-synthesizer` (or parent synthesis on Cursor).

**Tech Stack:** Markdown (skills, agents, rules, PCI-DSS v4.0.1 references, docs), JSON/YAML (4-harness manifests), SVG/PNG (icons), Python 3 stdlib only (`scripts/run_scanners.py` and `unittest`-based `tests/`).

**Spec:** `docs/superpowers/specs/2026-12-05-pci-dss-agent-plugins-design.md`

## Global Constraints

- Plugin `name`: `pci-dss-agent-plugins`; `displayName`: `PCI-DSS v4.0.1 Engineering Guard`; `version`: `0.1.0`; `license`: `Apache-2.0`.
- Author / Marketplace owner: `irihit`; Repository / Homepage: `https://github.com/irihit/pci-dss-agent-plugin`.
- Command/skill prefix: `/pci-*` (`pci-scope`, `pci-review`, `pci-review-loop`, `pci-resolve`, `pci-drift-report`).
- Agent names: `pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`, `pci-synthesizer`.
- Language: All plugin files, manifests, skills, agents, rules, resources, scripts, docs, tests, and `README.md` in **English**; Japanese documentation in `README.ja.md`.
- Root `plugin.json` MUST contain ONLY Antigravity-supported top-level keys (`name`, `displayName`, `version`, `description`, `logo`, `suggestedPrompts`) with exactly 3 non-empty `suggestedPrompts`.
- `rules/AGENTS.md` MUST be plain Markdown with NO YAML frontmatter (`---` at line 1).
- Canonical `agents/*.md` MUST NOT contain harness-specific `tools` or `permissionMode` keys in frontmatter.
- Zero third-party Python dependencies: `scripts/run_scanners.py` and `tests/*.py` MUST run on Python 3 stdlib (`python3 -m unittest discover -s tests -v`).
- Strict PAN/SAD redaction and zero in-thread auditor simulation: unreadable targets/standards or missing subagent isolation MUST yield `Incomplete` (never false `Pass`).

## Review Focus

1. **Spaced/dashed Luhn PANs vs. non-PAN 16-digit IDs in scanner output**: `scripts/run_scanners.py` MUST redact contiguous, space-separated, and hyphen-separated 13–19 digit Luhn-valid numbers to `BIN(6)******LAST(4)` while leaving non-Luhn IDs, timestamps, and UUIDs uncorrupted — pinned in Task 3 (`tests/test_scanner_redaction.py`).
2. **Antigravity manifest & rule loader traps**: Root `plugin.json` must reject unsupported keys (`author`, `homepage`, etc.) and enforce exactly 3 `suggestedPrompts`; `rules/AGENTS.md` must have no frontmatter — pinned in Task 1 (`tests/test_plugin_integrity.py::TestManifestsAndRule`).
3. **Claude/Cursor adapter isolation drift**: Canonical `agents/*.md` must remain free of `tools`/`permissionMode`; all 6 Claude auditor adapters must declare `omitClaudeMd: true` and `tools: [Read, Grep, Glob]`; Claude synthesizer must declare `tools: [Read, Grep, Glob, Write]` (no `Agent`/`Bash`); all 6 Cursor adapters must declare `readonly: true`, `permissionMode: readonly`, `is_background: false`; no `.cursor-plugin/agents/synthesizer.md` may exist — pinned in Task 4 (`tests/test_plugin_integrity.py::TestAgentsAndAdapters`).
4. **Live/Luhn-valid card numbers accidentally committed in fixtures or docs**: All fixtures, docs, and resources must contain zero Luhn-valid 13–19 digit PAN sequences — pinned in Task 7 (`tests/test_plugin_integrity.py::TestFixtures`).
5. **Broken cross-harness manifest paths or README/doc links**: Every path referenced in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `README.md`, `README.ja.md`, and `docs/*.md` must resolve to an existing file — pinned in Tasks 1, 4, and 6.

---

### Task 1: Repository Init, Assets, 4-Harness Manifests & Always-On Rule

**Files:**
- Create: `.gitignore`
- Create: `LICENSE`
- Create: `assets/logo.svg`, `assets/icon.svg`, `.cursor-plugin/assets/icon.svg`, `.claude-plugin/icon.png`
- Create: `plugin.json`
- Create: `rules/AGENTS.md`
- Create: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Create: `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`
- Create: `.cursor-plugin/plugin.json`, `.cursor-plugin/marketplace.json`
- Test: `tests/test_plugin_integrity.py` (`TestManifestsAndRule`)

**Interfaces:**
- Consumes: none (foundation task)
- Produces:
  - Root `plugin.json` (`name: "pci-dss-agent-plugins"`, `version: "0.1.0"`, `logo: "assets/logo.svg"`, 3 `suggestedPrompts`)
  - Harness manifests at `.claude-plugin/{plugin,marketplace}.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `.cursor-plugin/{plugin,marketplace}.json`
  - Always-on Antigravity rule at `rules/AGENTS.md`
  - Shared test helper module `tests/test_plugin_integrity.py` (`REPO_ROOT`, `parse_frontmatter(path: Path) -> tuple[dict, str]`)

- [ ] **Step 1: Initialize git repo and commit the approved spec & plan**

Run:
```bash
git init
git add docs/superpowers/specs/2026-12-05-pci-dss-agent-plugins-design.md docs/superpowers/plans/2026-12-05-pci-dss-agent-plugins.md
git commit -m "docs: add pci-dss-agent-plugins design spec and implementation plan"
```
Expected: Clean initial commit on default branch.

- [ ] **Step 2: Write failing `TestManifestsAndRule` tests in `tests/test_plugin_integrity.py`**

Create `tests/test_plugin_integrity.py` with `REPO_ROOT = Path(__file__).resolve().parents[1]`, a minimal stdlib YAML-subset `parse_frontmatter(path: Path) -> tuple[dict, str]`, and `TestManifestsAndRule` asserting:
- `test_antigravity_root_manifest`: `plugin.json` parses as JSON; keys are strictly a subset of `{"name", "displayName", "version", "description", "logo", "suggestedPrompts"}`; `name == "pci-dss-agent-plugins"`; `version == "0.1.0"`; `len(suggestedPrompts) == 3` with all non-empty strings; `(REPO_ROOT / data["logo"]).is_file()`.
- `test_harness_manifests_consistency`: `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json` all parse as JSON, declare `name == "pci-dss-agent-plugins"`, `version == "0.1.0"`, `author["name"] == "irihit"`, and `repository == "https://github.com/irihit/pci-dss-agent-plugin"`.
- `test_marketplace_catalogs`: `.claude-plugin/marketplace.json`, `.cursor-plugin/marketplace.json`, and `.agents/plugins/marketplace.json` parse cleanly and register plugin `"pci-dss-agent-plugins"` with `"source": "./"`.
- `test_rules_agents_md_has_no_frontmatter`: `rules/AGENTS.md` exists, is non-empty, does NOT start with `---`, and mentions PAN redaction, stateless isolation, `Incomplete`, and `PCI artifact directory:`.
- `test_icons_and_logo_exist`: `assets/logo.svg`, `assets/icon.svg`, `.cursor-plugin/assets/icon.svg` exist and contain `<svg` with square `viewBox`; `.claude-plugin/icon.png` exists and starts with PNG signature `b"\x89PNG\r\n\x1a\n"` with IHDR width == height >= 128.

- [ ] **Step 3: Run tests to verify failure**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL (missing manifests, icons, and `rules/AGENTS.md`).

- [ ] **Step 4: Create `.gitignore`, `LICENSE`, icons/logo, all 7 JSON manifests/catalogs, and `rules/AGENTS.md`**

- `.gitignore`: ignore `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.DS_Store`, `pci_scanner_output*.md`.
- `LICENSE`: standard Apache License 2.0 text with `Copyright 2026 irihit`.
- `assets/logo.svg`, `assets/icon.svg`, `.cursor-plugin/assets/icon.svg`: clean high-contrast square (`viewBox="0 0 256 256"`, ~10% margin) shield+card/eye SVG emblem readable on light & dark backgrounds; generate `.claude-plugin/icon.png` (256×256 RGBA PNG matching the brand palette using Python stdlib `zlib`+`struct`).
- `plugin.json`: strictly `name`, `displayName`, `version`, `description`, `logo: "assets/logo.svg"`, and 3 concise `suggestedPrompts` covering design doc review, code/IaC audit, and CDE scope mapping.
- `.claude-plugin/plugin.json`: includes `agents` list referencing `./.claude-plugin/agents/{scope_boundary,data_crypto,auth_access,appsec_client,logging_audit,scope_challenger,synthesizer}.md`, `icon: "./.claude-plugin/icon.png"`, `documentationUrl`, `supportUrl`, `license`, `repository`, `author`.
- `.claude-plugin/marketplace.json`, `.cursor-plugin/marketplace.json`, `.agents/plugins/marketplace.json`: owner/interface `irihit` / `PCI-DSS v4.0.1 Engineering Guard`, plugin `"pci-dss-agent-plugins"`, `"source": "./"`.
- `.codex-plugin/plugin.json`: `"skills": "./skills/"`, `"requires_local_executor": true`, `interface` block with `displayName`, `shortDescription`, `longDescription`, `developerName: "irihit"`, `defaultPrompt` (3 items), `logo: "./assets/icon.svg"`, `composerIcon: "./assets/icon.svg"`.
- `.cursor-plugin/plugin.json`: `"skills": "./skills/"`, `"agents": "./.cursor-plugin/agents/"`, `"rules": "./.cursor-plugin/rules/"`, `"logo": ".cursor-plugin/assets/icon.svg"`.
- `rules/AGENTS.md`: plain Markdown (no YAML frontmatter) encoding the plugin's always-on rules: artifact-first delivery (`PCI artifact directory: <path>` override), stateless isolation mandate (zero in-thread simulation, `Incomplete` over false `Pass`), PAN/SAD redaction rule (`BIN(6)******LAST(4)`), EntityRole/ComplianceProfile defaults (`Merchant / SAQ D`), and response language matching the user's active conversation language.

- [ ] **Step 5: Run tests to verify pass**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: PASS (5 tests OK).

- [ ] **Step 6: Commit**

```bash
git add .gitignore LICENSE assets/ plugin.json rules/AGENTS.md .claude-plugin/ .codex-plugin/ .agents/ .cursor-plugin/ tests/test_plugin_integrity.py
git commit -m "feat: add core assets, 4-harness manifests, and always-on rule"
```

---

### Task 2: PCI-DSS v4.0.1 Control Reference & Report Templates

**Files:**
- Create: `resources/pci_dss_v4_0_1_controls.md`
- Create: `resources/pci_report_templates.md`
- Test: `tests/test_plugin_integrity.py` (append `TestResources`)

**Interfaces:**
- Consumes: `REPO_ROOT` from `tests/test_plugin_integrity.py`
- Produces:
  - `resources/pci_dss_v4_0_1_controls.md` — authoritative control matrix referenced by all 6 auditors and `/pci-scope`
  - `resources/pci_report_templates.md` — deterministic schemas for `pci_scope_map.md`, `pci_review_report.md`, `pci_resolution_log.md`, and `pci_drift_report.md`

- [ ] **Step 1: Add failing `TestResources` to `tests/test_plugin_integrity.py`**

Add `TestResources` asserting:
- `test_controls_reference_complete`: `resources/pci_dss_v4_0_1_controls.md` exists and contains headings/references for `Requirement 1` through `Requirement 12`, `Appendix A1`, every March 31, 2025 mandatory v4.0.1 control (`3.5.1.1`, `3.5.1.2`, `6.4.3`, `8.4.2`, `10.4.1.1`, `10.7.2`, `11.3.1.2`, `11.4.6`, `11.5.1.1`, `11.6.1`, `12.3.1`, `12.3.3`), all 6 auditor names (`pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`), and profile tags (`Merchant`, `Service Provider`, `SAQ A`, `SAQ A-EP`, `SAQ D`).
- `test_report_templates_complete`: `resources/pci_report_templates.md` exists and defines templates for `pci_scope_map.md`, `pci_review_report.md`, `pci_resolution_log.md`, and `pci_drift_report.md`, including required sections/fields: `Overall Verdict`, `Incomplete`, `Fingerprint`, `Verification Method`, `Unverified / Outside Artifact Scope`, `Deferred (Compensating Control / TRA Logged)`, `Skipped Auditors`, and `Expires` (expiration date `YYYY-MM-DD`).

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL (`resources/pci_dss_v4_0_1_controls.md` and `resources/pci_report_templates.md` not found).

- [ ] **Step 3: Author `resources/pci_dss_v4_0_1_controls.md` and `resources/pci_report_templates.md`**

- `resources/pci_dss_v4_0_1_controls.md`:
  - Concise, high-signal engineering reference covering Requirements 1–12 and Appendix A1.
  - Explicitly tags each control with: **Owner Auditor**, **Profile Applicability** (`SAQ A` / `SAQ A-EP` / `SAQ D` / `Service Provider Only`), **March 31, 2025 Mandatory Flag**, and concrete **Design / Code / IaC Inspection Checks**.
  - Matches the exact 6-auditor ownership partition in Spec Section 7.3 (including IaC WAF Req 6.4.1–6.4.2, container/host malware Req 5, OS patching Req 6.3.3, FIM/IDS Req 11.1–11.5, and CDN/Ingress headers Req 11.6.1 under `pci-scope-boundary`; Req 12.3.3 under `pci-data-crypto`; Req 9 engineering/POI interfaces under `pci-auth-access`; Req 12.3.1–12.3.2, 12.5.2, 12.8–12.9 under `pci-scope-challenger`).
- `resources/pci_report_templates.md`:
  - Exact deterministic Markdown schemas for all 4 artifacts (`pci_scope_map.md` with C4 Mermaid diagram & EntityRole/ComplianceProfile metadata; `pci_review_report.md` with Verdict rubric, Active Findings table/blocks with `Fingerprint`, `Deferred` table, `Unverified / Outside Artifact Scope`, and `Skipped Auditors`; `pci_resolution_log.md` with `Fingerprint`, `Disposition`, `Compensating Control / TRA Rationale`, `Owner`, `Expires (YYYY-MM-DD)`; `pci_drift_report.md` with baseline-vs-live drift table and scope-expansion alerts).

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add resources/ tests/test_plugin_integrity.py
git commit -m "feat: add PCI-DSS v4.0.1 engineering control reference and report templates"
```

---

### Task 3: Deterministic Local CLI Scanner Wrapper with Luhn PAN Redaction (`scripts/run_scanners.py`)

**Files:**
- Create: `scripts/run_scanners.py`
- Test: `tests/test_scanner_redaction.py`

**Interfaces:**
- Consumes: Python 3 stdlib only (`argparse`, `json`, `pathlib`, `re`, `shutil`, `subprocess`, `sys`)
- Produces:
  - `luhn_is_valid(digits: str) -> bool`
  - `redact_pans(text: str) -> str`
  - `redact_secrets(text: str) -> str`
  - `sanitize_output(text: str) -> str`
  - `detect_scanners(requested: list[str] | None = None) -> list[str]`
  - `run_scanners(targets: list[Path], out_path: Path, scanners: list[str] | None = None, timeout_sec: int = 120) -> int`
  - CLI entrypoint: `python3 scripts/run_scanners.py --target <path> [<path>...] --out <file> [--scanners gitleaks,semgrep,checkov,trivy]`

- [ ] **Step 1: Write failing unit tests in `tests/test_scanner_redaction.py`**

Include tests covering Review Focus #1 and CLI resilience:
- `test_luhn_is_valid`: dynamically construct synthetic Luhn-valid 16-digit and 15-digit numbers in code (so no raw static PAN literals appear in test source!) using a helper `make_luhn(prefix: str) -> str`; assert valid passes and perturbed last digit fails.
- `test_redact_pans_formats`: verify contiguous (`16` digits), hyphen-separated (`4-4-4-4`), and space-separated (`4 4 4 4`) Luhn-valid numbers all redact to `BIN(6)******LAST(4)` (preserving zero middle digits).
- `test_redact_pans_preserves_non_pan_identifiers`: verify non-Luhn 16-digit order IDs, ISO-8601 timestamps (`2026-12-05T15:30:00Z`), UUIDs, and short numeric codes (<13 digits) remain untouched.
- `test_redact_secrets`: verify `Bearer <token>`, `api_key="..."`, `sk_live_...`, and `AKIA...` patterns are masked to `[REDACTED_SECRET]`.
- `test_run_scanners_no_installed_scanners`: monkeypatch `shutil.which` to return `None`, call `run_scanners([tmp_dir], out_file)`, assert exit code `0` and output Markdown cleanly reports zero scanners installed without crashing.
- `test_run_scanners_redacts_subprocess_output`: monkeypatch `shutil.which` for `gitleaks` and `subprocess.run` to emit stdout containing a dynamically generated Luhn-valid PAN + fake secret; assert `out_file` contains the masked `BIN(6)******LAST(4)` and `[REDACTED_SECRET]` and does NOT contain the unmasked PAN or raw secret.

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m unittest tests/test_scanner_redaction.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'run_scanners'`).

- [ ] **Step 3: Implement `scripts/run_scanners.py`**

Implement stdlib-only scanner wrapper with:
- Exact public signatures listed in Interfaces.
- `luhn_is_valid`: standard Luhn mod-10 check requiring `13 <= len(digits) <= 19` and all ASCII digits.
- `redact_pans`: regex matching candidate digit sequences with optional spaces or hyphens (bounded so they do not slice inside longer digit strings), normalizing to digits, checking `luhn_is_valid`, and replacing matches with `f"{d[:6]}{'*' * (len(d) - 10)}{d[-4:]}"`.
- `redact_secrets`: deterministic regex substitution for common secret prefixes (`sk_live_`, `sk_test_`, `rk_live_`, `AKIA`, `ghp_`, `Bearer `, `api_key`/`secret`/`password`/`token` key-value assignments).
- Read-only CLI invocations for `gitleaks detect --no-git --source <target> --redact`, `semgrep scan --config auto --quiet <target>`, `checkov -d <target> --compact --quiet`, `trivy config <target> --quiet` (capturing stdout/stderr, truncating overly verbose output safely, running `sanitize_output` before writing Markdown summary to `out_path`, and handling timeouts/non-zero exit codes cleanly).

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m unittest tests/test_scanner_redaction.py -v`
Expected: PASS (all redaction & runner tests OK).

- [ ] **Step 5: Commit**

```bash
git add scripts/run_scanners.py tests/test_scanner_redaction.py
git commit -m "feat: add stdlib CLI scanner wrapper with deterministic Luhn PAN redaction"
```

---

### Task 4: Canonical Stateless Auditors & Harness Adapters (Antigravity / Claude Code / Cursor)

**Files:**
- Create: `agents/scope_boundary.md`, `agents/data_crypto.md`, `agents/auth_access.md`, `agents/appsec_client.md`, `agents/logging_audit.md`, `agents/scope_challenger.md`, `agents/synthesizer.md`
- Create: `.claude-plugin/agents/scope_boundary.md`, `.claude-plugin/agents/data_crypto.md`, `.claude-plugin/agents/auth_access.md`, `.claude-plugin/agents/appsec_client.md`, `.claude-plugin/agents/logging_audit.md`, `.claude-plugin/agents/scope_challenger.md`, `.claude-plugin/agents/synthesizer.md`
- Create: `.cursor-plugin/agents/scope_boundary.md`, `.cursor-plugin/agents/data_crypto.md`, `.cursor-plugin/agents/auth_access.md`, `.cursor-plugin/agents/appsec_client.md`, `.cursor-plugin/agents/logging_audit.md`, `.cursor-plugin/agents/scope_challenger.md`
- Create: `.cursor-plugin/rules/pci-dss-agent-plugins.mdc`
- Test: `tests/test_plugin_integrity.py` (append `TestAgentsAndAdapters`)

**Interfaces:**
- Consumes: `resources/pci_dss_v4_0_1_controls.md`, `resources/pci_report_templates.md`, manifest agent lists from Task 1
- Produces:
  - 7 canonical agent prompts (`agents/*.md`) registered as `pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`, `pci-synthesizer`
  - 7 Claude Code adapters (`.claude-plugin/agents/*.md`)
  - 6 Cursor read-only adapters (`.cursor-plugin/agents/*.md`) + Cursor routing rule (`.cursor-plugin/rules/pci-dss-agent-plugins.mdc`)

- [ ] **Step 1: Add failing `TestAgentsAndAdapters` to `tests/test_plugin_integrity.py`**

Add `TestAgentsAndAdapters` covering Review Focus #3 & #5:
- `test_canonical_agents_purity_and_modes`: all 7 files exist in `agents/`; frontmatter has `name`, `description`, `license: Apache-2.0` and MUST NOT contain `tools`, `permissionMode`, `readonly`, or `omitClaudeMd`; the 6 auditors explicitly document `Mode: REVIEW`, `Mode: DRIFT`, `Incomplete`, `Unverified / Outside Artifact Scope`, PAN redaction, and reading `resources/pci_dss_v4_0_1_controls.md`; `agents/synthesizer.md` documents deduplication, `pci_resolution_log.md` deferral reconciliation, expired deferral escalation to `Major`, and `Incomplete`/`Fail`/`Conditional Pass`/`Pass` verdict calculation.
- `test_claude_adapters_isolation`: every path listed in `.claude-plugin/plugin.json["agents"]` exists; all 6 auditor adapters declare `omitClaudeMd: true`, `model: inherit`, and `tools: [Read, Grep, Glob]` and reference `${CLAUDE_PLUGIN_ROOT}/agents/<file>.md`; `.claude-plugin/agents/synthesizer.md` declares `tools: [Read, Grep, Glob, Write]` (explicitly NO `Agent` and NO `Bash`) and references `${CLAUDE_PLUGIN_ROOT}/agents/synthesizer.md`.
- `test_cursor_adapters_isolation_and_rule`: all 6 auditor adapters exist in `.cursor-plugin/agents/` with `readonly: true`, `permissionMode: readonly`, `model: inherit`, `is_background: false`, and reference `PCI_PLUGIN_ROOT/agents/<file>.md`; `.cursor-plugin/agents/synthesizer.md` MUST NOT exist; `.cursor-plugin/rules/pci-dss-agent-plugins.mdc` exists with `alwaysApply: true` and routes synthesis to the parent.

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL (missing agent and adapter files).

- [ ] **Step 3: Author canonical `agents/*.md`, `.claude-plugin/agents/*.md`, `.cursor-plugin/agents/*.md`, and `.cursor-plugin/rules/pci-dss-agent-plugins.mdc`**

- Each of the 6 canonical auditors follows Spec Section 7.3 verbatim: Universal PCI Auditor Mandates (read-only, zero history, blind to `pci_resolution_log.md`, `Incomplete` on unreadable file, PAN redaction), exact requirement ownership table, `EntityRole` (`Merchant`/`Service Provider`) & `ComplianceProfile` (`SAQ A`/`SAQ A-EP`/`SAQ D`/`ROC`) filtering, `EvaluationMode` (`Holistic` vs `Scoped` with `Unverified / Outside Artifact Scope`), `Mode: REVIEW` and `Mode: DRIFT` instructions, and the deterministic 9-field Finding Schema (including `Fingerprint`).
- `agents/synthesizer.md`: post-hoc aggregator that deduplicates findings across auditors, preserves all Requirement IDs, reconciles non-expired deferrals from `pci_resolution_log.md` (escalating expired deferrals to active `Major`), separates `Unverified / Outside Artifact Scope` and `Skipped Auditors`, computes deterministic Overall Verdict, and writes `pci_review_report.md` or `pci_drift_report.md` matching `resources/pci_report_templates.md`.
- `.claude-plugin/agents/*.md`: thin Claude adapters with `omitClaudeMd: true` and read-only tools for the 6 auditors, and post-hoc `synthesizer.md` restricted to `tools: [Read, Grep, Glob, Write]`.
- `.cursor-plugin/agents/*.md` + `.cursor-plugin/rules/pci-dss-agent-plugins.mdc`: thin Cursor read-only adapters requiring absolute `PCI_PLUGIN_ROOT` task value and parent-owned synthesis.

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add agents/ .claude-plugin/agents/ .cursor-plugin/agents/ .cursor-plugin/rules/ tests/test_plugin_integrity.py
git commit -m "feat: add 6 domain-specialist auditors, post-hoc synthesizer, and harness adapters"
```

---

### Task 5: Canonical Skills (`/pci-scope`, `/pci-review`, `/pci-review-loop`, `/pci-resolve`, `/pci-drift-report`)

**Files:**
- Create: `skills/pci-scope/{SKILL.md,agents/openai.yaml,assets/icon.svg}`
- Create: `skills/pci-review/{SKILL.md,agents/openai.yaml,assets/icon.svg}`
- Create: `skills/pci-review-loop/{SKILL.md,agents/openai.yaml,assets/icon.svg}`
- Create: `skills/pci-resolve/{SKILL.md,agents/openai.yaml,assets/icon.svg}`
- Create: `skills/pci-drift-report/{SKILL.md,agents/openai.yaml,assets/icon.svg}`
- Test: `tests/test_plugin_integrity.py` (append `TestSkills`)

**Interfaces:**
- Consumes: canonical `agents/*.md`, `resources/*.md`, `scripts/run_scanners.py`, harness guides `docs/{claude,codex,cursor}.md`
- Produces: 5 slash-invocable skills (`/pci-scope`, `/pci-review`, `/pci-review-loop`, `/pci-resolve`, `/pci-drift-report`) with Codex `openai.yaml` metadata and per-skill SVG icons

- [ ] **Step 1: Add failing `TestSkills` to `tests/test_plugin_integrity.py`**

Add `TestSkills` asserting:
- `test_all_five_skills_structure`: each directory in `["pci-scope", "pci-review", "pci-review-loop", "pci-resolve", "pci-drift-report"]` contains `SKILL.md`, `agents/openai.yaml`, and `assets/icon.svg` (valid `<svg`); `SKILL.md` frontmatter declares `name` matching directory name, `license: Apache-2.0`, and non-empty `description`; `agents/openai.yaml` declares `display_name`, `short_description`, `icon_small: "./assets/icon.svg"`, `icon_large: "./assets/icon.svg"`.
- `test_stateless_skills_enforce_isolation_and_harnesses`: `pci-review`, `pci-review-loop`, and `pci-drift-report` each reference `docs/claude.md`, `docs/codex.md`, `docs/cursor.md`, explicitly forbid in-thread simulation (stop with `Incomplete`), specify `PCI artifact directory:`, and pass `EntityRole` / `ComplianceProfile` + `EvaluationMode`.
- `test_review_and_resolve_contracts`: `pci-review` documents `--diff`, `--with-scanners` (`scripts/run_scanners.py`), `--all`, applicability filtering, flat parallel dispatch, and post-hoc synthesis; `pci-review-loop` documents all 4 presets (`quick-pr`, `design-only`, `iac-only`, `client-payment-page`); `pci-resolve` documents `Blocker` → `Major` → `Nit` order, `pci_resolution_log.md`, `Fingerprint`, and `YYYY-MM-DD` expiration dates; `pci-drift-report` dispatches auditors in `Mode: DRIFT`.

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL (missing `skills/`).

- [ ] **Step 3: Author all 5 skills (`SKILL.md`, `agents/openai.yaml`, `assets/icon.svg`)**

- `skills/pci-scope/SKILL.md`: Stateful interactive workflow extracting PAN/CHD/SAD flows from design docs, code, or IaC; establishes `EntityRole` & `ComplianceProfile`; classifies CDE / Connected-to / Out-of-Scope; recommends concrete scope-reduction architectures (PSP Hosted Fields, Redirect, Tokenization, P2PE, Segmentation); writes `pci_scope_map.md` with C4/data-flow Mermaid diagram.
- `skills/pci-review/SKILL.md`: Full flat-parallel stateless audit supporting design docs, code, IaC, git diffs (`--diff`), and mixed targets; auto-detects `EvaluationMode` (`Holistic` vs `Scoped`), reads `pci_scope_map.md` if present, offers opt-in `scripts/run_scanners.py` pre-pass, applies smart applicability filter (overridable with `--all`), dispatches applicable auditors in parallel with zero parent history, verifies every auditor completed & read required files, runs post-hoc `pci-synthesizer` (passing `pci_resolution_log.md` if present, or executing `agents/synthesizer.md` in parent on Cursor), writes `pci_review_report.md`, and outputs compact chat handoff.
- `skills/pci-review-loop/SKILL.md`: Targeted/iterative lightweight review supporting custom auditor subsets, presets (`quick-pr`, `design-only`, `iac-only`, `client-payment-page`), requirement filters, and iterative re-audit until active `Blocker == 0`.
- `skills/pci-resolve/SKILL.md`: Interactive finding resolution walking `Blocker` → `Major` → `Nit` one decision at a time; patches design docs, code, or IaC after approval OR logs formal Compensating Control / Customized Approach / TRA deferrals (with `Fingerprint`, owner, rationale, and `YYYY-MM-DD` expiration) in `pci_resolution_log.md`. Never silently drops a `Blocker`.
- `skills/pci-drift-report/SKILL.md`: Stateless `Mode: DRIFT` comparison of approved design docs and/or `pci_scope_map.md` against current source code, IaC, and dependencies; synthesizes `pci_drift_report.md`.
- Create crisp per-skill `assets/icon.svg` and `agents/openai.yaml` for all 5 skills.

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/ tests/test_plugin_integrity.py
git commit -m "feat: add 5 review-focused /pci-* skills with Codex metadata and icons"
```

---

### Task 6: Cross-Harness Guides & Bilingual READMEs (`docs/*.md`, `README.md`, `README.ja.md`)

**Files:**
- Create: `docs/harnesses.md`, `docs/claude.md`, `docs/codex.md`, `docs/cursor.md`
- Create: `README.md`, `README.ja.md`
- Test: `tests/test_plugin_integrity.py` (append `TestDocumentationAndLinks`)

**Interfaces:**
- Consumes: all plugin manifests, skills, agents, resources, and scripts from Tasks 1–5
- Produces: user-facing documentation in English (`README.md`, `docs/*.md`) and Japanese (`README.ja.md`)

- [ ] **Step 1: Add failing `TestDocumentationAndLinks` to `tests/test_plugin_integrity.py`**

Add `TestDocumentationAndLinks` covering Review Focus #5:
- `test_docs_and_readmes_exist`: `docs/harnesses.md`, `docs/claude.md`, `docs/codex.md`, `docs/cursor.md`, `README.md`, and `README.ja.md` exist and are non-empty.
- `test_all_relative_markdown_links_resolve`: extract all Markdown links `[text](target)` (excluding `http://`, `https://`, `mailto:`, `#anchor`, and `customization://`) in `README.md`, `README.ja.md`, and `docs/*.md`, strip `#fragment`, and assert every resolved path exists on disk.
- `test_readme_and_ja_parity`: both `README.md` and `README.ja.md` mention all 5 skills (`/pci-scope`, `/pci-review`, `/pci-review-loop`, `/pci-resolve`, `/pci-drift-report`), all 4 harnesses (`Antigravity`, `Claude Code`, `Codex`, `Cursor`), `irihit/pci-dss-agent-plugin`, cross-link to each other (`README.ja.md` <-> `README.md`), and `README.ja.md` contains Japanese text.

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL (missing `docs/*.md`, `README.md`, `README.ja.md`).

- [ ] **Step 3: Author `docs/harnesses.md`, `docs/claude.md`, `docs/codex.md`, `docs/cursor.md`, `README.md`, and `README.ja.md`**

- `docs/harnesses.md`: 4-harness support matrix (Antigravity, Claude Code / Cowork, Codex CLI / Desktop, Cursor), flat-dispatch + post-hoc synthesis mechanics, isolation guarantees, known host limits (e.g., Codex `AGENTS.md` injection caveat, Cursor parent synthesis, Claude read permission rules).
- `docs/claude.md`: Claude Code install (`claude plugin marketplace add irihit/pci-dss-agent-plugin`, `claude plugin install pci-dss-agent-plugins@pci-dss-agent-plugins`), `${CLAUDE_PLUGIN_ROOT}` resolution, read-only permissions, `omitClaudeMd: true`, post-hoc synthesizer rules, Cowork compatibility.
- `docs/codex.md`: Codex CLI install, 3-parent root resolution, explicit `fork_context: false` / `fork_turns: "none"` isolation, `PCI artifact directory:` override.
- `docs/cursor.md`: Cursor local plugin install (`~/.cursor/plugins/local/pci-dss-agent-plugins`), `PCI_PLUGIN_ROOT` routing, read-only `Task` dispatch, parent synthesis.
- `README.md` (English) & `README.ja.md` (Japanese mirror): Logo header, tagline, language switcher (`English | 日本語`), review workflow diagram (Mermaid), quickstart for reviewing a design doc + code + IaC, 4-harness install commands, 5-skill table, 6+1 auditor table, Role/SAQ profile summary, optional CLI scanner usage, non-QSA disclaimer, Apache-2.0 license.

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add docs/ README.md README.ja.md tests/test_plugin_integrity.py
git commit -m "docs: add 4-harness integration guides and bilingual READMEs"
```

---

### Task 7: Synthetic Verification Fixtures & End-to-End Integrity Verification

**Files:**
- Create: `tests/fixtures/sample_checkout_design.md`
- Create: `tests/fixtures/sample_payment_handler.py`
- Create: `tests/fixtures/sample_cde_network.tf`
- Test: `tests/test_plugin_integrity.py` (append `TestFixtures`)

**Interfaces:**
- Consumes: `luhn_is_valid` from `scripts/run_scanners.py`
- Produces: synthetic multi-artifact verification fixtures containing intentional PCI-DSS v4.0.1 violations and zero Luhn-valid live PANs

- [ ] **Step 1: Add failing `TestFixtures` to `tests/test_plugin_integrity.py`**

Add `TestFixtures` covering Review Focus #4:
- `test_fixtures_exist`: `tests/fixtures/sample_checkout_design.md`, `tests/fixtures/sample_payment_handler.py`, and `tests/fixtures/sample_cde_network.tf` exist and are non-empty.
- `test_zero_luhn_valid_pans_in_repo_content`: scan every `.md`, `.py`, `.tf`, `.json`, `.yaml`, `.mdc` file across `tests/fixtures/`, `docs/`, `resources/`, `agents/`, `skills/`, `rules/`, `README.md`, and `README.ja.md` for contiguous/spaced/dashed 13–19 digit sequences and assert ZERO pass `luhn_is_valid` (preventing accidental live PAN commits).

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL (`tests/fixtures/` files do not exist yet).

- [ ] **Step 3: Author synthetic verification fixtures**

Create realistic, compact fixtures with clearly synthetic non-Luhn placeholder values (e.g., `"0000-0000-0000-0001"` — verify Luhn fails!):
- `tests/fixtures/sample_checkout_design.md`: Synthetic checkout design doc with intentional PCI-DSS v4.0.1 gaps (server proxies raw PAN instead of PSP Hosted Fields, missing Req 6.4.3 script inventory and Req 11.6.1 tamper detection, missing CDE segmentation diagram, missing MFA for admin access).
- `tests/fixtures/sample_payment_handler.py`: Python checkout handler with intentional violations (logging raw request body containing card fields, storing `cvv` in DB, weak MD5/AES-ECB usage, missing session timeout).
- `tests/fixtures/sample_cde_network.tf`: Terraform HCL with intentional violations (`0.0.0.0/0` ingress to payment DB port 5432, unencrypted RDS storage, TLS 1.0 policy on ALB, 7-day CloudWatch log retention instead of 12 months).

- [ ] **Step 4: Run full offline verification suite**

Run: `python3 -m unittest discover -s tests -v`
Expected: ALL tests in `tests/test_plugin_integrity.py` and `tests/test_scanner_redaction.py` PASS with 0 failures and 0 errors.

- [ ] **Step 5: Commit**

```bash
git add tests/fixtures/ tests/test_plugin_integrity.py
git commit -m "test: add synthetic PCI-DSS v4.0.1 fixtures and repo-wide Luhn PAN guard"
```
