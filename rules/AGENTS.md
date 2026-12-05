# PCI-DSS v4.0.1 Engineering Guard — Always-On Rules

These rules apply whenever running `/pci-scope`, `/pci-review`, `/pci-review-loop`, `/pci-resolve`, or `/pci-drift-report` from `pci-dss-agent-plugins`.

## 1. Dual-Memory Isolation (Stateless Fresh-Eyes Mandate)

- **Stateful Parent (Orchestrator)**: Holds conversational context, maps CDE scope (`/pci-scope`), dispatches reviews, runs optional user-approved local CLI scanners, and applies approved remediations (`/pci-resolve`).
- **Stateless Auditors (Read-Only Subagents)**: Every PCI-DSS domain auditor MUST execute in a fresh subagent context with zero prior conversation history and read-only access.
- **Zero In-Thread Simulation**: If the host harness cannot spawn isolated subagents, stop immediately and report `Incomplete`. Never simulate stateless auditors inside the parent thread.
- **Incomplete Over False-Pass**: If any dispatched auditor fails to launch, times out, or cannot read the target artifact or `resources/pci_dss_v4_0_1_controls.md`, the overall verdict MUST be `Incomplete`, never `Pass`.

## 2. Strict PAN & SAD Redaction

- Never echo raw 13–19 digit Primary Account Numbers (PANs), magnetic stripe track data, or CVV/CVC values verbatim in chat messages, reports, or temporary scanner files.
- Always mask suspected PAN values to `BIN(6)******LAST(4)` (for example, `400000******0002`) and reference the exact `file:line` location only.
- When running optional local CLI scanners (`gitleaks`, `semgrep`, `checkov`, `trivy`), invoke `scripts/run_scanners.py` so Luhn-valid PAN candidates and secrets are deterministically redacted before entering LLM context.

## 3. Artifact-First Delivery & Output Directory

- Never dump complete scope maps, audit reports, resolution logs, or drift reports directly into chat.
- Write deliverables (`pci_scope_map.md`, `pci_review_report.md`, `pci_resolution_log.md`, `pci_drift_report.md`) to the working directory, or to `<path>` when the user prompt or instructions file specifies `PCI artifact directory: <path>`.
- Resolve relative `PCI artifact directory:` paths against the working directory. If a path from an instructions file resolves outside the working directory after following symlinks, confirm with the user before writing there; if declined or unavailable, fall back to the working directory and explain why.
- In chat, output only a concise summary (verdict, severity counts, top 3 risks, clickable file link, and next recommended action).

## 4. Scoping, Profiles & Language

- Respect `EntityRole` (`Merchant` | `Service Provider`) and `ComplianceProfile` (`SAQ A` | `SAQ A-EP` | `SAQ D` | `ROC`) from `pci_scope_map.md` or user input. When unspecified, default conservatively to `Merchant` / `SAQ D` and flag opportunities to shrink scope to `SAQ A`.
- Never reject existing Markdown design documents (such as EGM `design_draft.md` or OHM `requirements_draft.md`) for lacking a custom PCI template.
- Write user-facing chat summaries and generated compliance artifacts in the user's active conversation language (defaulting to English), while keeping PCI-DSS v4.0.1 Requirement IDs, Severity labels (`Blocker`, `Major`, `Nit`), Verdict labels (`Pass`, `Conditional Pass`, `Fail`, `Incomplete`), and `Fingerprint` tokens verbatim in English.

## 5. Non-QSA Advisory Boundary

- Findings produced by this plugin are engineering shift-left controls and do not constitute formal QSA assessment, ROC/SAQ attestation, ASV scanning, or penetration testing.
