---
name: pci-scope
license: Apache-2.0
description: Stateful CDE scope mapper and minimizer for PCI-DSS v4.0.1. Extracts Account Data (PAN/CHD) and SAD flows from existing EGM design docs, code, or IaC, sets EntityRole and ComplianceProfile, and generates pci_scope_map.md with scope-reduction recommendations.
---

# /pci-scope: CDE Scope Mapping & Minimization

When running in Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.
When running in Codex, read `docs/codex.md` (resolved 3 directories above this `SKILL.md`).
When running in Cursor, read `docs/cursor.md` via `PCI_PLUGIN_ROOT`.

Interactively maps PCI-DSS v4.0.1 scope from existing EGM design docs, source code, or IaC and proposes concrete architectural reductions (PSP Hosted Fields, Redirect/iFrame, P2PE, Tokenization, Segmentation).

---

## Execution Rules

1. **Stateful Parent Execution**: Runs directly in the parent context to hold interactive design context with the engineer.
2. **Artifact-First Delivery**: Write the complete scope map to `pci_scope_map.md` in the working directory, or in `<path>` when `PCI artifact directory: <path>` is set in the user prompt or instructions file. Never dump the full scope map into chat.
3. **PAN Redaction**: Never echo raw 13–19 digit PANs or CVVs; redact to `BIN(6)******LAST(4)` and cite `file:line`.
4. **One Question at a Time**: When clarifying `EntityRole` or `ComplianceProfile`, ask one focused question per turn.
5. **Language**: Respond and write narrative sections in the user's active conversation language (defaulting to English), keeping PCI-DSS Requirement IDs and zone tags verbatim in English.

---

## Inputs

- **`TargetPaths`** (Required): Existing EGM design doc(s), source directories, and/or IaC paths to inspect.
- **`EntityRole`** (Optional): `Merchant` (default) | `Service Provider`.
- **`ComplianceProfile`** (Optional): `SAQ D` (default) | `SAQ A` | `SAQ A-EP` | `ROC`.

---

## Workflow

### Step 1: Intake & Profile Confirmation
1. If `TargetPaths` is omitted, prompt the user in plain chat text for the design doc, code, or IaC paths to analyze.
2. Inspect the supplied targets and read `resources/pci_dss_v4_0_1_controls.md` and `resources/pci_report_templates.md`.
3. Confirm or infer `EntityRole` (`Merchant` vs `Service Provider`) and `ComplianceProfile` (`SAQ A`, `SAQ A-EP`, `SAQ D`, `ROC`). If unspecified and not obvious from the artifacts, default conservatively to `Merchant` / `SAQ D` and state the assumption clearly.

### Step 2: Account Data & SAD Flow Extraction
Trace every entry point, transit channel, transformation, cache, queue, log sink, and storage target touching:
- **CHD**: PAN, Cardholder Name, Expiration Date, Service Code.
- **SAD**: CVV/CVC/CID, full magnetic-stripe/chip track data, PIN/PIN blocks (flag any post-auth storage immediately).

### Step 3: Zone Classification & TPSP Boundary
Classify every component/module into:
- **`CDE`**: Stores, processes, or transmits CHD/SAD, or resides in the same unsegmented network segment.
- **`Connected-to / Security-Impacting`**: Connects to CDE or provides security services (IAM, KMS, SIEM, CI/CD, WAF, DNS, NTP, bastions, checkout host page).
- **`Out-of-Scope`**: Proven isolated from CDE via explicit network/logical segmentation.

Document the TPSP/PSP responsibility split (`Req 12.8`) wherever Stripe, Adyen, Braintree, PayPal, or another PSP is used.

### Step 4: Scope-Minimization Recommendations
Identify concrete opportunities to shrink CDE scope—for example:
- Replacing server-side PAN intake with **PSP Hosted Fields / Redirect / iFrame** to qualify for `SAQ A`.
- Moving tokenization upstream to the browser/edge so backend services store only PSP tokens.
- Adding explicit VPC/K8s `NetworkPolicy` segmentation to isolate analytics, notifications, and admin workloads out of CDE.

### Step 5: Write `pci_scope_map.md` & Hand Off
1. Write `pci_scope_map.md` following Section 1 of `resources/pci_report_templates.md` (including a valid Mermaid C4/data-flow diagram with protocol/format labels on every arrow).
2. In chat, output ONLY:
   - `EntityRole` & `ComplianceProfile` recorded.
   - Count of CDE vs Connected-to vs Out-of-Scope components.
   - Top 1–3 scope-minimization opportunities.
   - Clickable link to `pci_scope_map.md`.
   - Next step prompt: *"Run `/pci-review <targets>` to execute a fresh-eyes PCI-DSS v4.0.1 audit using this scope map."*
