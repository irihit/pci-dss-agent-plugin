---
name: pci-resolve
license: Apache-2.0
description: Interactive PCI-DSS v4.0.1 remediation workflow. Walks through pci_review_report.md findings ordered Blocker -> Major -> Nit, applies approved patches to EGM design docs, code, or IaC, and logs formal Compensating Control / Customized Approach / TRA deferrals with expiration dates in pci_resolution_log.md.
---

# /pci-resolve: Interactive Finding Resolution & Deferral Logging

When running in Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.
When running in Codex, read `docs/codex.md` (resolved 3 directories above this `SKILL.md`).
When running in Cursor, read `docs/cursor.md` via `PCI_PLUGIN_ROOT`.

Guides the engineer through active findings from `pci_review_report.md` (or `pci_drift_report.md`), applies approved remediations directly to design docs, source code, or IaC, and records formal deferrals in `pci_resolution_log.md`.

---

## Execution Rules

1. **Stateful Parent Execution**: Runs in the parent context so edits and rationale remain coherent across files.
2. **Never Silently Drop a `Blocker`**: Every `Blocker` MUST end in either (a) a concrete remediation edit to the target artifact, or (b) an explicitly approved formal deferral entry in `pci_resolution_log.md` containing a Compensating Control / Customized Approach / Targeted Risk Analysis (TRA) rationale, owner, and expiration date (`YYYY-MM-DD`).
3. **Explicit User Approval Before Edits**: Never modify target design docs, code, or IaC without user confirmation.
4. **One Decision at a Time**: Walk through findings in strict severity order: **`Blocker` → `Major` → `Nit`** (unless the user explicitly asks to batch similar `Nit` items).
5. **Artifact Directory**: Read and update `pci_resolution_log.md` in the working directory or `PCI artifact directory: <path>`.
6. **PAN Redaction**: Never write raw PANs or CVVs into logs, patches, or chat responses.

---

## Inputs

- **`ReportFile`** (Optional): Path to the audit or drift report (defaults to `pci_review_report.md` in the resolved artifact directory).

---

## Workflow

### Step 1: Load Report & Existing Resolution Log
1. Verify `ReportFile` exists; if missing, prompt the user in plain text for the path.
2. Read `ReportFile`, `resources/pci_report_templates.md`, and any existing `pci_resolution_log.md`.
3. If `Overall Verdict == Incomplete`, warn the user first that missing auditor checks should be re-run before treating resolution as complete.

### Step 2: Severity-Ordered Interactive Triage (`Blocker` → `Major` → `Nit`)
For each active finding (preserving its `Finding ID`, `PCI-DSS v4.0.1 Req`, `Affected Scope`, and `Fingerprint`):
1. Present concisely: the defect, PCI-DSS requirement, affected `file:line` or EGM section, and proposed concrete remediation.
2. Offer clear choices:
   - **Remediate now**: Apply the concrete patch to the EGM design doc, source code, or IaC, run the finding's `Verification Method` when feasible, and record `Disposition: Remediated` in `pci_resolution_log.md`.
   - **Log formal deferral**: Record `Compensating Control`, `Customized Approach`, or `TRA Deferred` in `pci_resolution_log.md` with **required fields**:
     - Exact `Fingerprint` copied verbatim from `ReportFile`
     - `PCI-DSS Req` and `Affected Scope`
     - `Owner` (person or team)
     - `Expires` date in strict **`YYYY-MM-DD`** format (required; expired entries automatically escalate back to active `Major` on future `/pci-review` runs)
     - Concrete Compensating Control / Customized Approach / TRA rationale
   - **Skip for now**: Leave active and unresolved (warn explicitly if skipping a `Blocker`).

### Step 3: Update `pci_resolution_log.md` & Hand Off
1. Write/update `pci_resolution_log.md` matching Section 3 of `resources/pci_report_templates.md`.
2. In chat, summarize ONLY:
   - Counts of findings `Remediated`, `Deferred` (with earliest `Expires` date), and still `Open`.
   - List of modified files and clickable link to `pci_resolution_log.md`.
   - Next step prompt: *"Run `/pci-review` or `/pci-review-loop` to verify active Blockers are now 0 with fresh eyes."*
