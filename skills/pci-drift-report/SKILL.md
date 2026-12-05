---
name: pci-drift-report
license: Apache-2.0
description: Stateless PCI-DSS v4.0.1 compliance drift detector. Dispatches read-only specialist auditors in Mode DRIFT to compare approved EGM design docs and/or pci_scope_map.md against current source code and IaC, producing pci_drift_report.md.
---

# /pci-drift-report: Stateless Compliance Drift Detection

When running in Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.
When running in Codex, read `docs/codex.md` (resolved 3 directories above this `SKILL.md`).
When running in Cursor, read `docs/cursor.md` via `PCI_PLUGIN_ROOT`.

Compares approved design baselines (EGM `design_draft.md`, `docs/designs/*.md`, and/or `pci_scope_map.md`) against live source code and Infrastructure-as-Code using stateless read-only specialist auditors in **`Mode: DRIFT`**.

---

## Critical Isolation & Delivery Mandates

1. **Flat Parallel Stateless Dispatch (`Mode: DRIFT`)**: Spawn every applicable auditor in a fresh subagent context with ZERO parent conversation history (`invoke_subagent` / `Agent` / `spawn_agent` with `fork_context: false` or `fork_turns: "none"` / Cursor read-only `Task`).
2. **Zero In-Thread Simulation**: If fresh-context subagents cannot be launched, **STOP immediately** and report `Overall Verdict: Incomplete`.
3. **Blind Auditors**: Never pass parent history or `pci_resolution_log.md` to auditors; reconcile `pci_resolution_log.md` strictly during post-hoc synthesis.
4. **Incomplete Over False-Pass**: Any failed/timed-out auditor or unreadable baseline/target file MUST produce `Overall Verdict: Incomplete`.
5. **Artifact-First Delivery**: Write output to `pci_drift_report.md` in the working directory or `PCI artifact directory: <path>`.
6. **PAN Redaction**: Mask all suspected PANs to `BIN(6)******LAST(4)`.

---

## Inputs

- **`BaselineDocs`** (Required): Approved EGM design doc(s) and/or `pci_scope_map.md`.
- **`ImplementationPaths`** (Required): Current source code directories, frontend payment pages, and/or IaC paths to compare against the baseline.
- **`EntityRole`** & **`ComplianceProfile`** (Optional; read from `pci_scope_map.md` if present, otherwise default to `Merchant` / `SAQ D`).
- **`EvaluationMode`**: Always `Holistic` when comparing complete baselines against live code + IaC, or `Scoped` when checking only a single subsystem (e.g., Terraform only).

---

## Execution Workflow

### Step 1: Preflight Verification
1. If `BaselineDocs` or `ImplementationPaths` is missing, prompt the user in plain chat text and wait.
2. Verify all baseline and implementation paths exist. Resolve `PLUGIN_ROOT`.
3. Resolve `EntityRole`, `ComplianceProfile`, and `EvaluationMode`.

### Step 2: Applicability Selection & Flat Parallel Dispatch (`Mode: DRIFT`)
Select applicable auditors using the same applicability filter as `/pci-review` (defaulting to all 6 auditors for full code + IaC baselines; recording any skipped auditor with rationale).

Launch each selected auditor **concurrently** in a fresh isolated subagent context, passing ONLY:
- `Mode: DRIFT`
- `EntityRole`, `ComplianceProfile`, `EvaluationMode`
- Absolute paths to its canonical persona (`<PLUGIN_ROOT>/agents/<file>.md`) and `<PLUGIN_ROOT>/resources/pci_dss_v4_0_1_controls.md`
- Absolute `BaselineDocs` paths and `ImplementationPaths`
- On Cursor: explicit `PCI_PLUGIN_ROOT: <absolute path>` task value.

Each auditor checks for:
- **Scope Expansion**: Out-of-Scope services newly touching PAN/CHD, new PSP/third-party integrations, or widened CDE network paths.
- **Control Regressions**: Weakened TLS/ciphers, newly introduced PAN/CVV logging, shortened log retention, disabled WAF/FIM/MFA, or newly added unverified checkout `<script>` tags (`Req 6.4.3`).
- **Undocumented Changes**: Live payment endpoints, data stores, IAM roles, or ingress rules missing from the approved EGM design doc or `pci_scope_map.md`.

### Step 3: Post-Hoc Synthesis & Chat Handoff
1. Run post-hoc **`pci-synthesizer`** (or parent synthesis on Cursor) with `resources/pci_report_templates.md` (Section 4) and optional `pci_resolution_log.md` to write `<ARTIFACT_DIR>/pci_drift_report.md`.
2. In chat, output ONLY:
   - Baseline vs Implementation summary and **`Overall Verdict`**.
   - Drift counts (`Blocker`, `Major`, `Nit`) and top 3 highest-risk drifts.
   - Clickable link to `pci_drift_report.md`.
   - Next step prompt: *"Run `/pci-resolve pci_drift_report.md` to remediate code/IaC regressions or update your baseline design docs."*
