# Codex Integration

## Install

### Codex CLI

```sh
codex plugin marketplace add irihit/pci-dss-agent-plugin
codex plugin add pci-dss-agent-plugins@pci-dss-agent-plugins
```

### Enterprise / Workspace Catalog

Import the repository `https://github.com/irihit/pci-dss-agent-plugin` with marketplace path `.agents/plugins`.

Start a fresh session after installation and pick any `PCI *` skill from the skill picker (`skills/pci-scope`, `skills/pci-review`, `skills/pci-review-loop`, `skills/pci-resolve`, `skills/pci-drift-report`).

## Plugin Root Resolution

From the discovered absolute skill path `<PLUGIN_ROOT>/skills/<skill>/SKILL.md`, ascend three parent directories to resolve `<PLUGIN_ROOT>`. Resolve `agents/`, `resources/`, `scripts/`, and `docs/` against `<PLUGIN_ROOT>`. Never substitute project files for bundled personas or PCI-DSS v4.0.1 standards.

## Fresh-Context Subagent Isolation

When dispatching the 6 specialist auditors via `spawn_agent`:
- Explicitly set **`fork_context: false`** (or **`fork_turns: "none"`**, depending on the exposed tool schema) for every auditor.
- Pass absolute paths to the canonical persona in `<PLUGIN_ROOT>/agents/<file>.md`, `<PLUGIN_ROOT>/resources/pci_dss_v4_0_1_controls.md`, target files, and explicit context (`pci_scope_map.md` / redacted scanner report).
- Never pass parent conversation transcripts or `pci_resolution_log.md` to the auditors.
- Wait for all dispatched auditors to finish and confirm each reported `Status: Complete` with actual file reads; otherwise emit `Overall Verdict: Incomplete`.
- If the current session cannot spawn fresh isolated subagents, stop and report `Incomplete` rather than simulating auditors in the parent thread.

Note: `fork_context: false` / `fork_turns: "none"` excludes parent conversation turns, but some Codex CLI releases may still inject workspace `AGENTS.md` files into child contexts.

## Artifact Links & Directory Override

- Write artifacts to the working directory, or to `<path>` when `PCI artifact directory: <path>` is specified in the prompt or `AGENTS.md`.
- Link generated Markdown reports in Codex chat using absolute paths (e.g., `[pci_review_report.md](/absolute/path/pci_review_report.md)`), not `file://` URLs.
