---
name: pci-review-loop
license: Apache-2.0
description: Targeted and iterative stateless PCI-DSS v4.0.1 review loop supporting presets (quick-pr, design-only, iac-only, client-payment-page), custom auditor subsets, requirement filters, and re-audit iterations until active Blockers reach zero.
---

# /pci-review-loop: Targeted & Iterative PCI-DSS Audit Loop

When running in Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.
When running in Codex, read `docs/codex.md` (resolved 3 directories above this `SKILL.md`).
When running in Cursor, read `docs/cursor.md` via `PCI_PLUGIN_ROOT`.

Runs a lightweight, configurable subset of the stateless PCI-DSS v4.0.1 auditors for rapid PR checks, domain-focused deep dives, or iterative fix-and-verify loops.

---

## Critical Isolation & Delivery Mandates

1. **Zero In-Thread Simulation**: Every auditor MUST run in a fresh isolated subagent context (`invoke_subagent` / `Agent` / `spawn_agent` with `fork_context: false` or `fork_turns: "none"` / Cursor read-only `Task`). If subagent isolation is unavailable, stop and report `Overall Verdict: Incomplete`.
2. **Incomplete Over False-Pass**: Any failed/timed-out auditor or unreadable file yields `Incomplete`.
3. **Blind Auditors**: Never pass parent history or `pci_resolution_log.md` to auditors; reconcile `pci_resolution_log.md` only during post-hoc synthesis.
4. **Artifact-First Delivery**: Write output to `pci_review_report.md` (or a custom filename requested by the user) inside the working directory or `PCI artifact directory: <path>`.
5. **PAN Redaction**: Mask all suspected PANs to `BIN(6)******LAST(4)`.

---

## Built-In Presets

| Preset | Dispatched Auditors | Default `EvaluationMode` | Best For |
| :--- | :--- | :--- | :--- |
| **`quick-pr`** | `pci-data-crypto`, `pci-logging-audit`, `pci-scope-challenger` | `Scoped` | Fast daily PR diff checks for PAN/SAD leaks, log leaks, and unintended CDE expansion |
| **`design-only`** | All 6 auditors | `Holistic` | Auditing EGM `design_draft.md`, OHM PRDs, or ADRs before coding |
| **`iac-only`** | `pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-logging-audit`, `pci-scope-challenger` | `Scoped` | Auditing Terraform, Kubernetes, CloudFormation, and Dockerfiles |
| **`client-payment-page`** | `pci-appsec-client`, `pci-data-crypto`, `pci-logging-audit` | `Scoped` | Focused Req 6.4.3 script integrity, Req 11.6.1 tamper detection, and checkout PAN handling |

---

## Inputs

- **`TargetPaths`** and/or **`--diff <ref>`** (Required).
- **`Preset`** (Optional): `quick-pr` | `design-only` | `iac-only` | `client-payment-page`.
- **`Auditors`** (Optional): Explicit comma-separated auditor names (overrides preset).
- **`Requirements`** (Optional): Specific PCI-DSS v4.0.1 requirement filter (e.g., `Req 3, 6.4.3, 10`) mapped to owning auditors via `resources/pci_dss_v4_0_1_controls.md`.
- **`EntityRole`** & **`ComplianceProfile`** (Optional; read from `pci_scope_map.md` or default to `Merchant` / `SAQ D`).
- **`MaxIterations`** (Optional, default `1`; set e.g. `3` for iterative fix-verify loop until active `Blocker == 0`).

---

## Execution Workflow

1. **Resolve Scope & Selection**:
   - Confirm `TargetPaths`/`--diff`, `EntityRole`, `ComplianceProfile`, `EvaluationMode`, and the selected auditor list. Record every non-selected auditor under `Skipped Auditors` with rationale `Excluded by /pci-review-loop selection`.
2. **Flat Parallel Dispatch (`Mode: REVIEW`)**:
   - Dispatch only the selected auditors in fresh isolated read-only subagent contexts with absolute paths to their canonical persona, `resources/pci_dss_v4_0_1_controls.md`, target files, and explicit context (`pci_scope_map.md` if present).
3. **Post-Hoc Synthesis**:
   - Aggregate via `pci-synthesizer` (or parent synthesis on Cursor), reconciling `pci_resolution_log.md` if present, and write `pci_review_report.md`.
4. **Loop Control**:
   - Summarize verdict, counts, top 3 risks, and clickable report link in chat.
   - If active `Blocker > 0` and `iteration < MaxIterations`, ask the user whether to run `/pci-resolve` now and re-verify in a fresh auditor round (never auto-editing code without user approval).
   - Stop cleanly once active `Blocker == 0` or the user ends the loop.
