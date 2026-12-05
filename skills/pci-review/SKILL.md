---
name: pci-review
license: Apache-2.0
description: Full stateless multi-domain PCI-DSS v4.0.1 compliance review for EGM design docs, source code, IaC, and git PR diffs. Dispatches up to 6 read-only fresh-eyes specialist auditors in parallel, runs optional PAN-redacted local CLI scanners, and compiles pci_review_report.md via post-hoc pci-synthesizer.
---

# /pci-review: Stateless Multi-Domain PCI-DSS v4.0.1 Audit

When running in Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.
When running in Codex, read `docs/codex.md` (resolved 3 directories above this `SKILL.md`).
When running in Cursor, read `docs/cursor.md` via `PCI_PLUGIN_ROOT`.

Audits any combination of EGM design documents, application source code, Infrastructure-as-Code, and git diffs through isolated, read-only PCI-DSS v4.0.1 specialist auditors.

---

## Critical Isolation & Delivery Mandates

1. **Flat Parallel Stateless Dispatch**: Spawn each applicable auditor in a **fresh subagent context with ZERO parent conversation history** (`invoke_subagent` in Antigravity, `Agent` in Claude Code, `spawn_agent` with `fork_context: false` or `fork_turns: "none"` in Codex, native read-only `Task` in Cursor).
2. **Zero In-Thread Simulation**: If your harness cannot spawn isolated fresh-context subagents, **STOP immediately** and report `Overall Verdict: Incomplete` with the limitation. Never simulate stateless auditors in the parent thread.
3. **Blind Auditors / Synthesizer-Only Deferrals**: NEVER pass `pci_resolution_log.md` to the 6 stateless auditors. Pass `pci_resolution_log.md` ONLY during post-hoc synthesis (`pci-synthesizer` or parent synthesis on Cursor).
4. **Incomplete Over False-Pass**: If any dispatched auditor fails to start, times out, or reports an unreadable target/standard file, the final verdict MUST be `Incomplete`.
5. **Artifact-First Delivery**: Write the report to `pci_review_report.md` in the working directory, or in `<path>` when `PCI artifact directory: <path>` is specified in the user prompt or instructions file. Never dump full reports into chat.
6. **Strict PAN Redaction**: Never echo raw 13–19 digit PANs or CVVs; mask to `BIN(6)******LAST(4)`.

---

## Inputs

- **`TargetPaths`** (Required unless `--diff` provided): One or more file or directory paths (EGM `design_draft.md`, `docs/designs/*.md`, source dirs, Terraform/K8s/CloudFormation/Dockerfiles).
- **`--diff <ref>`** (Optional): Git diff range (e.g., `--diff main...HEAD`). Parent saves the diff to a temporary file inside the artifact/working directory and passes both the diff file and modified source paths to auditors.
- **`ContextFiles`** (Optional): Additional read-only baseline files. Auto-attach `pci_scope_map.md` if present in the working or artifact directory.
- **`EntityRole`** (Optional): `Merchant` | `Service Provider` (read from `pci_scope_map.md` if present; otherwise default to `Merchant`).
- **`ComplianceProfile`** (Optional): `SAQ A` | `SAQ A-EP` | `SAQ D` | `ROC` (read from `pci_scope_map.md` if present; otherwise default to `SAQ D`).
- **`--all`** (Optional): Force dispatch of all 6 auditors regardless of applicability filtering.
- **`--with-scanners`** (Optional): Opt-in to run local read-only CLI scanners via `scripts/run_scanners.py` before dispatching auditors.

---

## Execution Workflow

### Step 1: Intake, Target Classification & Mode Detection
1. If neither `TargetPaths` nor `--diff` is supplied, ask the user in plain chat text for the target paths or git diff range and wait.
2. Verify every target path exists. Resolve `PLUGIN_ROOT` (3 directories above this `SKILL.md`, or `${CLAUDE_PLUGIN_ROOT}` / `PCI_PLUGIN_ROOT`).
3. Determine **`EvaluationMode`**:
   - **`Holistic`**: Target includes a system design document (e.g., EGM `design_draft.md`, ADR, architecture spec) or a full combined design+code+IaC bundle.
   - **`Scoped`**: Target is a partial code file/directory, IaC module, frontend component, or `--diff` PR without a holistic design doc.
4. Load `EntityRole` and `ComplianceProfile` from `pci_scope_map.md` if present; otherwise use caller values or conservative defaults (`Merchant` / `SAQ D`).

### Step 2: Optional Local CLI Scanner Pre-Pass (Parent Only)
- If targets include code or IaC and `--with-scanners` was passed (or if the user confirms a single opt-in question when scanners are relevant):
  - Execute:
    ```bash
    python3 "<PLUGIN_ROOT>/scripts/run_scanners.py" --target <target_paths...> --out "<ARTIFACT_DIR>/pci_scanner_output.md"
    ```
  - Attach `<ARTIFACT_DIR>/pci_scanner_output.md` to `ContextFiles` (never expose raw unsanitized scanner output to the LLM).
- If declined or no local scanners are installed, proceed cleanly with pure LLM read-only inspection.

### Step 3: Smart Applicability Filter
Select auditors from the 6 canonical specialists:
- **Holistic Design Docs / Mixed Targets / `--all`**: Dispatch all 6 (`pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`).
- **Pure IaC Targets** (`.tf`, K8s YAML, CloudFormation, `Dockerfile`, with zero app source or HTML/JS): Dispatch `pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-logging-audit`, `pci-scope-challenger`. Skip `pci-appsec-client` and record the rationale in `Skipped Auditors`.
- **Pure Frontend / Checkout UI Targets** (HTML/TSX/JS/CSS only, zero IaC/network configs): Dispatch `pci-appsec-client`, `pci-data-crypto`, `pci-logging-audit`, `pci-auth-access`, `pci-scope-challenger`. Skip `pci-scope-boundary` and record the rationale in `Skipped Auditors`.

### Step 4: Flat Parallel Dispatch (`Mode: REVIEW`)
Launch every selected auditor **concurrently** in a fresh isolated subagent context. Pass each auditor ONLY:
- `Mode: REVIEW`
- `EntityRole`, `ComplianceProfile`, `EvaluationMode`
- Absolute paths to its canonical persona (`<PLUGIN_ROOT>/agents/<file>.md`) and `<PLUGIN_ROOT>/resources/pci_dss_v4_0_1_controls.md`
- Absolute `TargetPaths` (and diff file if `--diff` used) and explicit `ContextFiles` (`pci_scope_map.md`, `pci_scanner_output.md` if present)
- On Cursor: explicit `PCI_PLUGIN_ROOT: <absolute path>` task value.
- **Do NOT pass** parent conversation history or `pci_resolution_log.md`.

Wait for every dispatched auditor to complete. Record any launch failure, timeout, or `Status: Incomplete`.

### Step 5: Post-Hoc Synthesis & Deferral Reconciliation
1. Check if `<ARTIFACT_DIR>/pci_resolution_log.md` exists.
2. **On Antigravity / Claude Code / Codex**: Invoke **`pci-synthesizer`** (passing collected auditor outputs, `Skipped Auditors`, current date `YYYY-MM-DD`, `<PLUGIN_ROOT>/resources/pci_report_templates.md`, optional `pci_resolution_log.md` path, and output path `<ARTIFACT_DIR>/pci_review_report.md`).
3. **On Cursor (or harnesses disallowing subagent writes)**: Execute the exact synthesis rules in `<PLUGIN_ROOT>/agents/synthesizer.md` in the parent context and write `<ARTIFACT_DIR>/pci_review_report.md`.

### Step 6: Compact Chat Handoff
Output ONLY:
- Targets audited, `EntityRole`, `ComplianceProfile`, `EvaluationMode`, and **`Overall Verdict`**.
- Active counts (`Blocker`, `Major`, `Nit`), valid `Deferred` count, and `Unverified / Outside Artifact Scope` count.
- Top 3 highest-priority risks (with PCI-DSS v4.0.1 Requirement IDs).
- Clickable link to `pci_review_report.md`.
- Next step prompt: *"Run `/pci-resolve` to review findings interactively and apply fixes or log formal Compensating Control / TRA deferrals."*
