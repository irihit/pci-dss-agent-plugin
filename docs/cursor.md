# Cursor Local Agent Integration

## Local Installation

Install a clean copy of this repository into Cursor's local plugins directory (excluding root `plugin.json` so Cursor selects `.cursor-plugin/plugin.json` explicitly):

```sh
target="$HOME/.cursor/plugins/local/pci-dss-agent-plugins"
mkdir -p "$(dirname "$target")"
mkdir "$target" && cp -R .cursor-plugin skills agents resources scripts docs LICENSE "$target/"
```

Reload Cursor and verify under **Customize → Plugins**:
- 5 skills (`pci-scope`, `pci-review`, `pci-review-loop`, `pci-resolve`, `pci-drift-report`)
- 6 read-only specialist auditors (`pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`)
- 1 active runtime routing rule (`.cursor-plugin/rules/pci-dss-agent-plugins.mdc`)

## Runtime Routing & Isolation

1. The always-on rule `.cursor-plugin/rules/pci-dss-agent-plugins.mdc` activates only during `pci-dss-agent-plugins` workflows and resolves `PCI_PLUGIN_ROOT` three directories above the invoked `SKILL.md`.
2. Every registered auditor adapter in `.cursor-plugin/agents/` declares `readonly: true`, `permissionMode: readonly`, `model: inherit`, and `is_background: false`.
3. Pass `PCI_PLUGIN_ROOT: /absolute/path/to/plugin` as an explicit task value (not an environment variable) along with absolute paths to target files and explicit review context. Never pass parent conversation history or `pci_resolution_log.md`.
4. **Parent-Owned Synthesis**: `.cursor-plugin/agents/` intentionally omits `synthesizer.md` so no unrestricted write-enabled subagent is created. After all read-only auditors return, the parent reads `PCI_PLUGIN_ROOT/agents/synthesizer.md` and `PCI_PLUGIN_ROOT/resources/pci_report_templates.md`, reconciles `pci_resolution_log.md` (if present), and writes `pci_review_report.md` or `pci_drift_report.md` to the user's working directory (or `PCI artifact directory: <path>`).
5. If any auditor cannot launch, read required files, or finish, stop and record `Overall Verdict: Incomplete` without simulating the reviewer in the parent thread.
