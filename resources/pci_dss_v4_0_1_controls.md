# PCI-DSS v4.0.1 Engineering Control Reference

This reference maps **PCI-DSS v4.0.1** (including all future-dated requirements that became mandatory on **March 31, 2025**) to engineering inspection vectors across **Design Documents**, **Source Code**, and **Infrastructure-as-Code (IaC)**.

> **Advisory Boundary**: This guide supports shift-left engineering reviews and does not replace the official PCI Security Standards Council specification or a Qualified Security Assessor (QSA).

---

## Profile & Entity Role Matrix

| Parameter | Values | Impact on Control Evaluation |
| :--- | :--- | :--- |
| **`EntityRole`** | `Merchant` (default) \| `Service Provider` | `Service Provider` activates SP-only controls: Req 3.6.1.1 SP key separation, Req 10.7.1 SP critical control-failure detection, Req 11.4.6 semi-annual segmentation testing, Req 11.5.1.1 covert malware detection, Req 12.4.1–12.4.2, Req 12.5.2.1, Req 12.9, and **Appendix A1** (multi-tenant isolation). |
| **`ComplianceProfile`** | `SAQ D` (default) \| `SAQ A` \| `SAQ A-EP` \| `ROC` | `SAQ A` (fully outsourced PSP Redirect / iFrame / Hosted Fields) focuses on Req 6.4.3, Req 11.6.1, Req 2/8 merchant admin access, and Req 12.8; **any server-side PAN/SAD handling under `SAQ A` is an immediate `Blocker`**. `SAQ A-EP` applies full web/e-commerce tier controls. `SAQ D` / `ROC` applies the full 12-requirement engineering baseline. |

---

## Auditor Ownership Map (Complete Requirements 1–12 + Appendix A1)

| Auditor | Owned Requirements & Scope |
| :--- | :--- |
| **`pci-scope-boundary`** | Req 1, Req 2, Req 5 (IaC/Host/Container), Req 6.3.3 (OS/Base Image Patching), Req 6.4.1–6.4.2 (WAF Infra), Req 11.1–11.5 (Scans, Segmentation, IDS/IPS, FIM, Covert Malware), Req 11.6.1 (CDN/Ingress Security Headers), Appendix A1 (SP Multi-Tenant Isolation) |
| **`pci-data-crypto`** | Req 3, Req 4, Req 12.3.3 (Cryptographic Cipher & Protocol Inventory) |
| **`pci-auth-access`** | Req 7, Req 8, Req 9 (Engineering-Relevant Physical/POI/Media Interfaces) |
| **`pci-appsec-client`** | Req 5 (App/Upload Malware), Req 6 (SDLC, Secure Coding, SCA/SBOM, Req 6.4.3 Payment-Page Script Integrity), Req 11.6.1 (Client-Side Payment-Page Tamper Detection) |
| **`pci-logging-audit`** | Req 10 (incl. 10.4.1.1, 10.6, 10.7.1–10.7.2), Req 12.10 (Incident Response Hooks) |
| **`pci-scope-challenger`** | Scoping & CDE Minimization, Req 12.3.1–12.3.2 (TRAs & Customized Approach), Req 12.5.2 (Scope Documentation), Req 12.8–12.9 (TPSP/PSP Responsibility Matrix) |

---

## Requirement 1: Install and Maintain Network Security Controls (NSCs)
**Owner:** `pci-scope-boundary` | **Profiles:** `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **1.2.1 / 1.2.5** | No | Network/C4 diagrams show all CDE boundaries, ingress/egress ports, protocols, and business justification; IaC security groups/NACLs/K8s NetworkPolicies allow only explicitly required ports/CIDRs. |
| **1.3.1 / 1.3.2** | No | Inbound and outbound CDE traffic restricted to strictly necessary destinations; flag `0.0.0.0/0` or `::/0` ingress to CDE tiers or unrestricted egress from CDE compute/DB subnets. |
| **1.4.1 / 1.4.2 / 1.4.4** | No | No direct public/untrusted internet routing to CDE databases or system components storing Account Data; DMZ/reverse-proxy isolation enforced; no public IPs on CDE data stores. |

## Requirement 2: Apply Secure Configurations to All System Components
**Owner:** `pci-scope-boundary` | **Profiles:** `SAQ A` (merchant admin/web host), `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **2.2.2** | No | Vendor default accounts, passwords, SNMP strings, and sample apps removed/disabled in IaC, Dockerfiles, Helm charts, and bootstrap scripts. |
| **2.2.4 / 2.2.5** | No | Unnecessary services, debug endpoints, admin ports (SSH/RDP/DB exposed broadly), and insecure protocols (Telnet, FTP, HTTP) disabled; containers run non-root with minimal base images. |
| **2.2.7** | No | All non-console administrative access encrypted with strong cryptography (SSHv2/TLS 1.2+); no plaintext admin APIs or unencrypted bastion hops. |

## Requirement 3: Protect Stored Account Data
**Owner:** `pci-data-crypto` | **Profiles:** `SAQ D`, `ROC` (and zero-storage verification for `SAQ A` / `SAQ A-EP`)

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **3.2.1** | No | Account Data storage minimized; explicit retention period and automated quarterly purge/deletion mechanism defined in design/code/DB lifecycle policies. |
| **3.3.1 / 3.3.2** | No | **Zero post-authorization storage of Sensitive Authentication Data (SAD)** — CVV/CVC/CID, full magnetic-stripe/chip track data, PIN/PIN blocks — even if encrypted (`Blocker`). Pre-auth SAD must be encrypted using strong crypto (3.3.2). |
| **3.4.1** | No | PAN masked when displayed (UI, receipts, API responses, support tools) to at most first 6 and last 4 digits (e.g., `400000******0002`), unless explicit documented business need exists. |
| **3.5.1 / 3.5.1.1** | **Yes (3.5.1.1)** | Stored PAN rendered unreadable everywhere (DB, caches, queues, backups, local files, S3) via strong cryptography, truncation, tokenization, or **keyed cryptographic hash (HMAC/CMAC with strong key management — unsalted/unkeyed SHA-256 or MD5 is a `Blocker`)**. |
| **3.5.1.2 / 3.5.1.3** | **Yes (3.5.1.2)** | Disk-level or partition-level encryption alone is NOT acceptable for non-removable electronic media storing PAN (only permitted on removable media or when combined with independent PAN-level encryption/access controls). |
| **3.6.1 / 3.7.x** | No (SP 3.6.1.1) | Cryptographic keys stored in KMS/HSM separated from data, rotated at cryptoperiod end or suspected compromise, never hardcoded in source/IaC/env templates; Service Providers enforce strict key separation per customer. |

## Requirement 4: Protect Cardholder Data with Strong Cryptography During Transmission
**Owner:** `pci-data-crypto` | **Profiles:** `SAQ A-EP`, `SAQ D`, `ROC` (`SAQ A` redirect/iFrame TLS verification)

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **4.2.1 / 4.2.1.1** | **Yes (4.2.1.1)** | Strong cryptography (`TLS 1.2+` or `TLS 1.3` with strong AEAD cipher suites) enforced on every open/public network transmission; reject SSLv3, TLS 1.0, TLS 1.1, RC4, 3DES, NULL ciphers, and `InsecureSkipVerify` / `verify=False`. Trusted certificate inventory maintained (4.2.1.1). |
| **4.2.2** | No | PAN never sent via unencrypted end-user messaging (email, chat, SMS), HTTP `GET` query parameters, unencrypted cookies, or plaintext internal/external message brokers. |

## Requirement 5: Protect All Systems and Networks from Malicious Software
**Owner:** `pci-scope-boundary` (IaC/Host/Container) & `pci-appsec-client` (App/Upload) | **Profiles:** `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **5.2.x / 5.3.x** | No | IaC/host/container definitions include anti-malware/runtime threat protection (or documented TRA per Req 5.2.3.1 for systems not commonly affected); user file-upload handlers scan untrusted payloads and never execute uploaded files. |
| **5.4.1** | **Yes** | Automated mechanisms (SPF/DKIM/DMARC, phishing protection, email/ingress filtering) documented in holistic architectures with user/operator mail or communication paths. |

## Requirement 6: Develop and Maintain Secure Systems and Software
**Owner:** `pci-appsec-client` (App/SDLC/Client) & `pci-scope-boundary` (IaC OS Patching 6.3.3 & WAF Infra 6.4.1–6.4.2) | **Profiles:** `SAQ A` (6.4.3), `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **6.2.2 / 6.2.4** | No | Secure coding controls prevent SQLi, command injection, XSS, SSRF, CSRF, insecure deserialization, broken access control, and memory corruption; parameterized queries and strict input validation enforced. |
| **6.3.1 / 6.3.2 / 6.3.3** | **Yes (6.3.2)** | Bespoke and custom software inventory (including third-party libraries/SBOM) maintained (6.3.2); critical security patches deployed within 1 month (IaC base image pinning, automated SCA/CVE scanning). |
| **6.4.1 / 6.4.2** | **Yes (6.4.2)** | Public-facing web applications protected by an automated technical solution (WAF / RASP) continually detecting and preventing web-based attacks (configured in IaC/ingress or documented in design). |
| **6.4.3** | **Yes** | **All payment-page scripts loaded and executed in the consumer's browser** MUST have: (1) explicit authorization method, (2) integrity verification (e.g., Subresource Integrity `integrity="sha384-..."`, strict nonce/hash Content-Security-Policy, or verified script-monitoring agent), and (3) a maintained script inventory with written business/technical justification. Flag unpinned third-party `<script src="...">`, `unsafe-inline`, or wildcard CSP on checkout pages as `Blocker`. |
| **6.5.1 / 6.5.3 / 6.5.4** | No | Separation of dev/test/prod environments; zero live PANs in test/staging environments or fixtures; change-control and peer code review gates before production deploy. |

## Requirement 7: Restrict Access to System Components and Cardholder Data by Business Need to Know
**Owner:** `pci-auth-access` | **Profiles:** `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **7.2.1 / 7.2.2 / 7.2.5** | **Yes (7.2.5 / 7.2.5.1)** | Role-based access control (RBAC) enforcing least privilege; flag wildcard IAM permissions (`*:*`, `s3:*`, `cluster-admin`), missing authorization middleware on payment APIs, or over-privileged application/service accounts (7.2.5). |
| **7.3.1 / 7.3.2** | No | Access control system configured to **deny all by default**; explicit allow rules required for every CDE resource and database table/query. |

## Requirement 8: Identify Users and Authenticate Access to System Components
**Owner:** `pci-auth-access` | **Profiles:** `SAQ A` (admin access), `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **8.2.1 / 8.2.2** | No | Unique user IDs for all users/admins; strictly prohibit shared, group, or generic credentials in code, IaC, or ops docs. |
| **8.2.8** | No | Idle session timeout set to **<= 15 minutes** requiring re-authentication for interactive CDE/admin sessions. |
| **8.3.4 / 8.3.6** | **Yes (8.3.6)** | Invalid authentication lockout after **<= 10 attempts** for **>= 30 minutes** (or admin unlock); passwords/passphrases **>= 12 characters** (or >= 8 if system cannot support 12) containing numeric + alphabetic characters. |
| **8.4.2 / 8.5.1** | **Yes (8.4.2, 8.5.1)** | **MFA enforced for ALL access into the CDE** (not only remote access) and all non-console admin access (`Blocker` if bypassed); MFA resists replay and cannot be bypassed by any user including admins (8.5.1). |
| **8.6.1 / 8.6.2 / 8.6.3** | **Yes (8.6.1–8.6.3)** | System/application/service accounts cannot be used for interactive login, are never hardcoded in scripts/source/IaC, and use managed short-lived credentials or rotated secrets. |

## Requirement 9: Restrict Physical Access to Cardholder Data
**Owner:** `pci-auth-access` (Engineering-Relevant Physical/POI/Media Interfaces) | **Profiles:** `SAQ D`, `ROC` (N/A for pure cloud-native software with zero POI/hardware/physical media)

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **9.5.1 / 9.5.1.2.1** | **Yes (9.5.1.2.1)** | Where Point-of-Interaction (POI) terminals, hardware card readers, or physical media appear in design docs/code, verify tamper-detection telemetry, device inventory bindings, and P2PE/key-injection security controls. For pure cloud software without POI/physical media, note as N/A. |

## Requirement 10: Log and Monitor All Access to System Components and Cardholder Data
**Owner:** `pci-logging-audit` | **Profiles:** `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **10.2.1.1–10.2.1.7** | No | Audit logs capture: individual access to CHD, all root/admin actions, access to audit logs, invalid logical access attempts, identification/authentication changes, log initialization/stop/pause, and creation/deletion of system objects. |
| **10.2.2** | No | Every audit record includes the **6 mandatory elements**: (1) User ID, (2) Event type, (3) Date & time, (4) Success/failure indicator, (5) Origination of event, (6) Identity/name of affected data/resource/component. **Strict Prohibition**: Application logs, HTTP request/response dumps, stack traces, APM/Sentry, and analytics MUST NEVER record PAN or SAD (`Blocker`). |
| **10.3.1–10.3.4** | No | Audit logs protected from destruction/modification (append-only/WORM S3 Object Lock, centralized immutable SIEM, read-restricted log groups, file integrity checks). |
| **10.4.1.1** | **Yes** | **Automated mechanisms** perform daily audit log review and alerting for anomalies/suspicious events. |
| **10.5.1** | No | Audit log history retained for **>= 12 months**, with **>= 3 months immediately available** for analysis (flag IaC log group retention `< 365` days without archival pipeline as `Blocker`/`Major`). |
| **10.6.1–10.6.3** | No | Critical systems synchronize clocks via authenticated/consistent time-synchronization technology (NTP/chrony/cloud time sync). |
| **10.7.1 / 10.7.2** | **Yes (10.7.2)** | Automated detection, alerting, and prompt response for failures of critical security controls (NSCs, IDS/IPS, FIM, anti-malware, audit logging, segmentation controls). **10.7.2 is mandatory for ALL entities (expanded from SP-only 10.7.1)**. |

## Requirement 11: Test Security of Systems and Networks Regularly
**Owner:** `pci-scope-boundary` (11.1–11.5 & 11.6.1 Infra) & `pci-appsec-client` (11.6.1 Client) | **Profiles:** `SAQ A` (11.6.1), `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **11.3.1.2** | **Yes** | Internal vulnerability scans performed via **authenticated scanning**; IaC/design supports least-privilege authenticated scanner credentials or documented exceptions. |
| **11.4.5 / 11.4.6** | No (`11.4.6` **Service Provider Only**) | Network segmentation controls testable and verified at least annually (Merchant) or **every 6 months (Service Provider, Req 11.4.6)**. |
| **11.5.1 / 11.5.1.1 / 11.5.2** | **Yes (11.5.1.1)** | IDS/IPS monitors CDE perimeter & critical points; **Service Providers** detect/alert/prevent covert malware communication channels (11.5.1.1); change-detection / File Integrity Monitoring (FIM) alerts on unauthorized modifications to critical files/configs at least weekly (11.5.2). |
| **11.6.1** | **Yes** | **Change- and tamper-detection mechanism** deployed to alert personnel to unauthorized modification of **security-impacting HTTP headers** (CSP, HSTS, X-Frame-Options, etc.) and **contents of payment pages** as received by the consumer's browser (evaluated at least every 7 days or per TRA). Must verify both CDN/Ingress header configuration (`pci-scope-boundary`) and client/page monitoring (`pci-appsec-client`). |

## Requirement 12: Support Information Security with Organizational Policies and Programs
**Owner:** `pci-scope-challenger` (12.3.1–12.3.2, 12.5.2, 12.8–12.9), `pci-data-crypto` (12.3.3), `pci-logging-audit` (12.10) | **Profiles:** `SAQ A` (12.8), `SAQ A-EP`, `SAQ D`, `ROC`

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **12.3.1 / 12.3.2** | **Yes** | Targeted Risk Analysis (TRA) documented wherever PCI-DSS permits entity-defined frequencies or Customized Approach controls. |
| **12.3.3** | **Yes** | **Cryptographic cipher suites and protocols inventory** documented and monitored for deprecation/vulnerabilities (owned by `pci-data-crypto`). |
| **12.5.2 / 12.5.2.1** | No (`12.5.2.1` **Service Provider Only**) | PCI-DSS scope (CDE, Connected-to, Out-of-Scope, data flows) explicitly documented and confirmed annually (Merchant) or every 6 months (Service Provider). |
| **12.8.1–12.8.5 / 12.9** | No (`12.9` **Service Provider Only**) | Third-Party Service Provider (TPSP / PSP) inventory and **clear responsibility matrix** specifying which PCI-DSS requirements are managed by the TPSP vs. the entity (critical for `SAQ A` Hosted Fields / Redirect boundaries). |
| **12.10.1 / 12.10.5 / 12.10.7** | **Yes (12.10.7)** | Incident response hooks/alerting integrated with monitoring systems (IDS/IPS, FIM, 11.6.1 tamper alerts) and automated PAN-discovery incident procedures when unexpected PAN is found outside the CDE (12.10.7). |

## Appendix A1: Additional PCI-DSS Requirements for Multi-Tenant Service Providers
**Owner:** `pci-scope-boundary` (Isolation) & `pci-auth-access` (Tenant AuthZ) | **Profiles:** **Service Provider Only**

| Control | v4.0.1 Mandatory (Mar 2025) | Design / Code / IaC Inspection Checks |
| :--- | :--- | :--- |
| **A1.1.1–A1.1.4** | No | Strict logical/network/storage/key separation between tenants; tenant ID enforced on every query, cache key, queue message, and KMS context so one customer cannot access another customer's Account Data or audit logs. |
| **A1.2.1–A1.2.3** | No | Per-tenant audit logging and incident-reporting separation so tenant forensic evidence is isolated and exportable without cross-tenant data leakage. |
