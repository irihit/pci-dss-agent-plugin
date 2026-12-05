# PCI-DSS v4.0.1 Artifact & Report Templates

All generated artifacts MUST follow the deterministic schemas below. Write narrative prose in the user's active conversation language (defaulting to English), while keeping **Severity** (`Blocker`, `Major`, `Nit`), **Overall Verdict** (`Pass`, `Conditional Pass`, `Fail`, `Incomplete`), **PCI-DSS Requirement IDs**, and **`Fingerprint`** identifiers in exact English format.

---

## 1. `pci_scope_map.md` (Output of `/pci-scope`)

```markdown
# PCI-DSS v4.0.1 Scope Map

- **Generated:** YYYY-MM-DD
- **EntityRole:** Merchant | Service Provider
- **ComplianceProfile:** SAQ A | SAQ A-EP | SAQ D | ROC
- **Assessed Inputs:** <paths to EGM design docs, code dirs, IaC dirs>

## 1. Account Data & SAD Inventory
| Data Element | Present? | Entry Point | Processing / Transit | Storage? | Classification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| PAN | Yes/No | `<path/component>` | `<TLS/token flow>` | None / Tokenized / Encrypted | CHD |
| Cardholder Name / Expiry / Service Code | Yes/No | ... | ... | ... | CHD |
| CVV / CVC / Track / PIN | Yes/No | ... | Pre-auth only? | MUST be None post-auth | SAD |

## 2. System Boundary & Data-Flow Diagram (C4 Model)
```mermaid
flowchart LR
    Customer["Cardholder Browser"]
    subgraph CDE["CDE (In-Scope)"]
        ...
    end
    subgraph Connected["Connected-to / Security-Impacting (In-Scope)"]
        ...
    end
    subgraph OutOfScope["Out-of-Scope (Segmented)"]
        ...
    end
    PSP["External PSP / Token Vault"]
    %% Every arrow MUST label purpose and protocol/format (e.g., HTTPS/TLS 1.3 JSON)
```

## 3. Component Classification
| Component / Path | Zone (`CDE` / `Connected-to` / `Out-of-Scope`) | Rationale | Segmentation Control |
| :--- | :--- | :--- | :--- |

## 4. TPSP / PSP Responsibility Matrix (Req 12.8)
| PCI-DSS Area | Managed by PSP/TPSP | Managed by Engineering Team | Evidence / Assumption |
| :--- | :--- | :--- | :--- |

## 5. CDE Scope-Minimization Recommendations
1. **Recommendation**: <e.g., Replace server-side PAN proxy with PSP Hosted Fields / Redirect to qualify for SAQ A>
   - **Current Scope Impact**: ...
   - **Target Scope Impact**: ...
   - **Engineering Trade-Offs**: ...
```

---

## 2. `pci_review_report.md` (Output of `/pci-review` and `/pci-review-loop`)

### Verdict Calculation Rules
- **`Incomplete`**: Any dispatched auditor failed to start, timed out, or could not read required target files or `resources/pci_dss_v4_0_1_controls.md`.
- **`Fail`**: Not `Incomplete` AND active `Blocker >= 1`.
- **`Conditional Pass`**: Not `Incomplete` AND active `Blocker == 0` AND active `Major >= 1`.
- **`Pass`**: Not `Incomplete` AND active `Blocker == 0` AND active `Major == 0`.

```markdown
# PCI-DSS v4.0.1 Compliance Review Report

- **Generated:** YYYY-MM-DD
- **Overall Verdict:** `Pass` | `Conditional Pass` | `Fail` | `Incomplete`
- **EntityRole:** Merchant | Service Provider
- **ComplianceProfile:** SAQ A | SAQ A-EP | SAQ D | ROC
- **EvaluationMode:** Holistic | Scoped
- **Targets Audited:** `<file/dir paths or git diff ref>`
- **Context Attached:** `<pci_scope_map.md, sanitized scanner report, etc.>`
- **Active Findings Summary:** `Blocker: N` | `Major: N` | `Nit: N`
- **Deferred (Valid):** `N` | **Unverified / Outside Artifact Scope:** `N`

> **Advisory Notice:** This shift-left engineering review does not constitute a formal QSA assessment, ROC/SAQ attestation, ASV scan, or penetration test.

## Incomplete Checks (If Any)
<!-- Present whenever Overall Verdict == Incomplete; list failed/timed-out auditors and exact unreadable paths -->
- None.

## Active Findings

### Finding Table
| ID | Severity | PCI-DSS v4.0.1 Req | Affected Scope | Fingerprint | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- |

### Finding Details

#### [PCI-001] <Short Title>
- **Severity:** `Blocker` | `Major` | `Nit`
- **PCI-DSS v4.0.1 Requirement(s):** `Req X.Y.Z`
- **Fingerprint:** `<req-id>::<normalized-path-or-section>::<short-slug>`
- **Source Auditor(s):** `<auditor-name>`
- **Affected Scope:** `<exact file:line or document section heading>`
- **Evidence:** <factual observation, strictly PAN-redacted e.g. `400000******0002`>
- **Compliance Impact:** <why this violates PCI-DSS v4.0.1 or expands CDE scope>
- **Concrete Remediation:** <specific design/code/IaC change>
- **Verification Method:** <deterministic automated test, IaC policy check, or manual acceptance check>

## Deferred (Compensating Control / TRA Logged)
<!-- Reconciled exclusively by pci-synthesizer from pci_resolution_log.md. Expired deferrals MUST be promoted to Active Major above. -->
| Original Fingerprint | PCI-DSS Req | Affected Scope | Disposition | Owner | Expires (`YYYY-MM-DD`) | Rationale Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |

## Unverified / Outside Artifact Scope
<!-- Non-blocking items in Scoped reviews belonging to layers not supplied in Targets Audited -->
| PCI-DSS Req | Layer Required | Reason Outside Scope | Recommended Next Check |
| :--- | :--- | :--- | :--- |

## Skipped Auditors
| Auditor | Rationale |
| :--- | :--- |
```

---

## 3. `pci_resolution_log.md` (Output of `/pci-resolve`)

```markdown
# PCI-DSS v4.0.1 Resolution & Deferral Log

- **Last Updated:** YYYY-MM-DD
- **Source Report:** `pci_review_report.md`

| Finding ID | Fingerprint | PCI-DSS Req | Affected Scope | Disposition (`Remediated` / `Compensating Control` / `Customized Approach` / `TRA Deferred`) | Owner | Expires (`YYYY-MM-DD`) | Summary / Compensating Control & TRA Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
```

---

## 4. `pci_drift_report.md` (Output of `/pci-drift-report`)

```markdown
# PCI-DSS v4.0.1 Compliance Drift Report

- **Generated:** YYYY-MM-DD
- **Overall Verdict:** `Pass` | `Conditional Pass` | `Fail` | `Incomplete`
- **EntityRole:** Merchant | Service Provider
- **ComplianceProfile:** SAQ A | SAQ A-EP | SAQ D | ROC
- **Baseline Documents:** `<EGM design doc(s) / pci_scope_map.md>`
- **Live Implementation Targets:** `<code / IaC paths>`
- **Drift Summary:** `Blocker: N` | `Major: N` | `Nit: N`

## Incomplete Checks (If Any)
- None.

## Scope-Expansion & Regression Alerts
| ID | Severity | Drift Type (`Scope Expansion` / `Control Regression` / `Undocumented Change`) | PCI-DSS Req | Baseline Expectation | Live Implementation Evidence | Fingerprint | Remediation / Doc Sync Action | Verification Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |

## Deferred (Compensating Control / TRA Logged)
| Original Fingerprint | PCI-DSS Req | Affected Scope | Disposition | Owner | Expires (`YYYY-MM-DD`) | Rationale Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |

## Unverified / Outside Artifact Scope
| PCI-DSS Req | Layer Required | Reason Outside Scope | Recommended Next Check |
| :--- | :--- | :--- | :--- |

## Skipped Auditors
| Auditor | Rationale |
| :--- | :--- |
```
