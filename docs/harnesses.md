# Multi-Harness Support Matrix & Isolation Guarantees

`pci-dss-agent-plugins` ships one canonical bundle of skills (`skills/`), stateless specialist auditors (`agents/`), PCI-DSS v4.0.1 references (`resources/`), and PAN-redacted scanner wrapper (`scripts/run_scanners.py`), paired with thin adapters for four host harnesses.

## Support Matrix

| Harness | Manifest / Entry Point | Auditor Isolation Mechanism | Post-Hoc Synthesis | Guide |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** (IDE & `agy` CLI) | `plugin.json` + `rules/AGENTS.md` | Fresh `invoke_subagent` per specialist reading `agents/*.md` | `pci-synthesizer` via `invoke_subagent` | [README](../README.md#antigravity) |
| **Claude Code & Cowork** | `.claude-plugin/plugin.json` + `.claude-plugin/marketplace.json` | `.claude-plugin/agents/*.md` (`omitClaudeMd: true`, `tools: [Read, Grep, Glob]`, `model: inherit`) | Post-hoc `pci-dss-agent-plugins:pci-synthesizer` (`tools: [Read, Grep, Glob, Write]`) | [Claude Guide](claude.md) |
| **Codex** (CLI & Desktop) | `.codex-plugin/plugin.json` + `.agents/plugins/marketplace.json` + `skills/*/agents/openai.yaml` | `spawn_agent` with explicit `fork_context: false` or `fork_turns: "none"` reading `agents/*.md` | Post-hoc `pci-synthesizer` or parent synthesis | [Codex Guide](codex.md) |
| **Cursor** (Local Agent) | `.cursor-plugin/plugin.json` + `.cursor-plugin/marketplace.json` + `.cursor-plugin/rules/pci-dss-agent-plugins.mdc` | `.cursor-plugin/agents/*.md` (`readonly: true`, `permissionMode: readonly`, `is_background: false`) | Parent executes `agents/synthesizer.md` rules directly | [Cursor Guide](cursor.md) |

## Architectural Guarantee: Flat Parent Dispatch + Post-Hoc Synthesis

1. **No Nested Subagents Required**: The stateful parent dispatches all applicable stateless auditors directly in parallel, waits for every auditor to complete, and confirms every auditor read its assigned target files and `resources/pci_dss_v4_0_1_controls.md`.
2. **Incomplete Over False-Pass**: If any host cannot spawn isolated subagents, or if any auditor fails, times out, or cannot read required files, the workflow stops or records **`Overall Verdict: Incomplete`** — never simulating auditors in the parent thread and never issuing a false `Pass`.
3. **Blind Auditors / Synthesizer-Only Deferrals**: The 6 auditors never receive `pci_resolution_log.md`. Only post-hoc synthesis reconciles valid, non-expired deferrals (and automatically promotes expired deferrals back to active `Major`).
4. **Known Host Limits**:
   - **Claude Code**: Requires Claude Code with `omitClaudeMd` support for instruction-file isolation; headless runs require read permissions on the installed plugin's `agents/`, `docs/`, `resources/`, and `skills/` directories.
   - **Codex**: `fork_context: false` / `fork_turns: "none"` isolates parent conversation history, though some Codex versions may still load workspace `AGENTS.md` files.
   - **Cursor**: Keeps synthesis in the parent context (`agents/synthesizer.md` is intentionally excluded from `.cursor-plugin/agents/` so no unrestricted write-enabled subagent is registered).
