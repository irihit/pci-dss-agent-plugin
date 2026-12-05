# Claude Code & Cowork Integration

## Install

```sh
claude plugin marketplace add irihit/pci-dss-agent-plugin
claude plugin install pci-dss-agent-plugins@pci-dss-agent-plugins
claude plugin enable pci-dss-agent-plugins@pci-dss-agent-plugins
```

Start a new session and invoke skills using the plugin namespace, for example:
- `/pci-dss-agent-plugins:pci-scope docs/designs/checkout.md`
- `/pci-dss-agent-plugins:pci-review docs/designs/checkout.md src/payments/ infra/terraform/`
- `/pci-dss-agent-plugins:pci-review-loop --preset quick-pr --diff main...HEAD`
- `/pci-dss-agent-plugins:pci-resolve`
- `/pci-dss-agent-plugins:pci-drift-report docs/designs/checkout.md src/payments/ infra/`

For local development or validation:

```sh
claude plugin validate .claude-plugin/plugin.json
claude --plugin-dir /absolute/path/to/pci-dss-agent-plugin
```

## Resource Resolution & Permissions

Claude Code substitutes `${CLAUDE_PLUGIN_ROOT}` in plugin skill and agent files. Pass absolute paths resolved against `${CLAUDE_PLUGIN_ROOT}` for `agents/`, `resources/`, `scripts/`, and `docs/`.

For headless or automated runs, grant read-only access in `/permissions` strictly to the installed plugin cache folders (replacing `<version>` with `*` to persist across updates):

```text
Read(//absolute/path/to/.claude/plugins/cache/pci-dss-agent-plugins/pci-dss-agent-plugins/*/agents/**)
Read(//absolute/path/to/.claude/plugins/cache/pci-dss-agent-plugins/pci-dss-agent-plugins/*/docs/**)
Read(//absolute/path/to/.claude/plugins/cache/pci-dss-agent-plugins/pci-dss-agent-plugins/*/resources/**)
Read(//absolute/path/to/.claude/plugins/cache/pci-dss-agent-plugins/pci-dss-agent-plugins/*/skills/**)
```

## Adapter Isolation & Post-Hoc Synthesis

`.claude-plugin/plugin.json` explicitly lists `.claude-plugin/agents/*.md` so Claude Code loads the restricted adapters rather than raw canonical prompts in `agents/` (the advisory notice `Default agents/ folder is ignored because the manifest sets "agents"` is expected):

- **6 Stateless Auditors** (`pci-scope-boundary`, `pci-data-crypto`, `pci-auth-access`, `pci-appsec-client`, `pci-logging-audit`, `pci-scope-challenger`): declare `tools: [Read, Grep, Glob]`, `model: inherit`, and `omitClaudeMd: true`. They cannot edit files, run shell commands, or call MCP tools.
- **Post-Hoc `pci-synthesizer`**: declares `tools: [Read, Grep, Glob, Write]` and `model: inherit` (no `Agent`, no `Bash`). The parent dispatches all applicable auditors directly in parallel—which works identically in **Claude Code** and **Claude Cowork**—and then invokes `pci-dss-agent-plugins:pci-synthesizer` with the collected outputs and resolved artifact directory (`PCI artifact directory: <path>` or working directory).

## Artifact Directory Override

By default, deliverables (`pci_scope_map.md`, `pci_review_report.md`, `pci_resolution_log.md`, `pci_drift_report.md`) are written to the user's working directory. Add `PCI artifact directory: <path>` to your prompt or `CLAUDE.md` / `AGENTS.md` to write them to a dedicated directory.
