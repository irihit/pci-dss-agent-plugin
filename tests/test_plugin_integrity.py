"""Offline integrity, manifest, adapter, resource, and fixture tests for pci-dss-agent-plugins."""

from __future__ import annotations

import json
import re
import struct
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]

ANTIGRAVITY_ALLOWED_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
}

EXPECTED_PLUGIN_NAME = "pci-dss-agent-plugins"
EXPECTED_VERSION = "0.1.0"
EXPECTED_AUTHOR = "irihit"
EXPECTED_REPO_URL = "https://github.com/irihit/pci-dss-agent-plugin"


def parse_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    """Parse a YAML frontmatter subset (scalars, booleans, inline lists, folded strings)."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"Unclosed frontmatter in {path}")
    raw_meta = text[4:end].splitlines()
    body = text[end + 5 :]
    meta: dict[str, Any] = {}
    i = 0
    while i < len(raw_meta):
        line = raw_meta[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        if val in (">-", ">", "|-", "|"):
            block_lines: list[str] = []
            i += 1
            while i < len(raw_meta) and (raw_meta[i].startswith("  ") or not raw_meta[i].strip()):
                block_lines.append(raw_meta[i].strip())
                i += 1
            meta[key] = " ".join(part for part in block_lines if part).strip()
            continue
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            items = [item.strip().strip('"').strip("'") for item in inner.split(",") if item.strip()]
            meta[key] = items
        elif val.lower() in ("true", "false"):
            meta[key] = val.lower() == "true"
        else:
            meta[key] = val.strip('"').strip("'")
        i += 1
    return meta, body


class TestManifestsAndRule(unittest.TestCase):
    def test_antigravity_root_manifest(self) -> None:
        manifest_path = REPO_ROOT / "plugin.json"
        self.assertTrue(manifest_path.is_file(), "Root plugin.json is missing")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertTrue(
            set(data.keys()).issubset(ANTIGRAVITY_ALLOWED_KEYS),
            f"Unsupported Antigravity keys: {set(data.keys()) - ANTIGRAVITY_ALLOWED_KEYS}",
        )
        self.assertEqual(data.get("name"), EXPECTED_PLUGIN_NAME)
        self.assertEqual(data.get("version"), EXPECTED_VERSION)
        self.assertTrue(data.get("description"))
        prompts = data.get("suggestedPrompts")
        self.assertIsInstance(prompts, list)
        self.assertEqual(len(prompts), 3)
        for prompt in prompts:
            self.assertIsInstance(prompt, str)
            self.assertTrue(prompt.strip())
        logo_rel = data.get("logo", "")
        self.assertTrue(logo_rel)
        self.assertTrue((REPO_ROOT / logo_rel).is_file(), f"Logo missing: {logo_rel}")

    def test_harness_manifests_consistency(self) -> None:
        for rel in (
            ".claude-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
        ):
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing manifest: {rel}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data.get("name"), EXPECTED_PLUGIN_NAME, rel)
            self.assertEqual(data.get("version"), EXPECTED_VERSION, rel)
            self.assertEqual(data.get("author", {}).get("name"), EXPECTED_AUTHOR, rel)
            self.assertEqual(data.get("repository"), EXPECTED_REPO_URL, rel)

    def test_marketplace_catalogs(self) -> None:
        for rel in (
            ".claude-plugin/marketplace.json",
            ".cursor-plugin/marketplace.json",
            ".agents/plugins/marketplace.json",
        ):
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing marketplace catalog: {rel}")
            data = json.loads(path.read_text(encoding="utf-8"))
            plugins = data.get("plugins", [])
            self.assertTrue(plugins, f"No plugins registered in {rel}")
            match = [p for p in plugins if p.get("name") == EXPECTED_PLUGIN_NAME]
            self.assertEqual(len(match), 1, f"{EXPECTED_PLUGIN_NAME} not registered in {rel}")
            self.assertEqual(match[0].get("source"), "./", rel)

    def test_rules_agents_md_has_no_frontmatter(self) -> None:
        rule_path = REPO_ROOT / "rules/AGENTS.md"
        self.assertTrue(rule_path.is_file(), "rules/AGENTS.md is missing")
        text = rule_path.read_text(encoding="utf-8")
        self.assertTrue(text.strip())
        self.assertFalse(text.startswith("---"), "rules/AGENTS.md must not have YAML frontmatter")
        for token in ("PAN", "Incomplete", "PCI artifact directory:", "stateless"):
            self.assertIn(token.lower(), text.lower(), f"rules/AGENTS.md missing {token}")

    def test_icons_and_logo_exist(self) -> None:
        viewbox_re = re.compile(r'viewBox="0 0 (\d+) (\d+)"')
        for rel in ("assets/logo.svg", "assets/icon.svg", ".cursor-plugin/assets/icon.svg"):
            svg_path = REPO_ROOT / rel
            self.assertTrue(svg_path.is_file(), f"Missing SVG: {rel}")
            svg_text = svg_path.read_text(encoding="utf-8")
            self.assertIn("<svg", svg_text)
            m = viewbox_re.search(svg_text)
            self.assertIsNotNone(m, f"Missing square viewBox in {rel}")
            assert m is not None
            self.assertEqual(m.group(1), m.group(2), f"Non-square SVG in {rel}")
            self.assertGreaterEqual(int(m.group(1)), 128, f"SVG viewBox < 128 in {rel}")

        png_path = REPO_ROOT / ".claude-plugin/icon.png"
        self.assertTrue(png_path.is_file(), "Missing .claude-plugin/icon.png")
        raw = png_path.read_bytes()
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), "Invalid PNG signature")
        width, height = struct.unpack(">II", raw[16:24])
        self.assertEqual(width, height, "Claude icon.png must be square")
        self.assertGreaterEqual(width, 128, "Claude icon.png must be >= 128px")


class TestResources(unittest.TestCase):
    def test_controls_reference_complete(self) -> None:
        controls_path = REPO_ROOT / "resources/pci_dss_v4_0_1_controls.md"
        self.assertTrue(controls_path.is_file(), "resources/pci_dss_v4_0_1_controls.md is missing")
        text = controls_path.read_text(encoding="utf-8")
        for req_num in range(1, 13):
            self.assertIn(f"Requirement {req_num}", text, f"Missing Requirement {req_num}")
        self.assertIn("Appendix A1", text)
        for v4_control in (
            "3.5.1.1",
            "3.5.1.2",
            "6.4.3",
            "8.4.2",
            "10.4.1.1",
            "10.7.2",
            "11.3.1.2",
            "11.4.6",
            "11.5.1.1",
            "11.6.1",
            "12.3.1",
            "12.3.3",
        ):
            self.assertIn(v4_control, text, f"Missing v4.0.1 control {v4_control}")
        for auditor in (
            "pci-scope-boundary",
            "pci-data-crypto",
            "pci-auth-access",
            "pci-appsec-client",
            "pci-logging-audit",
            "pci-scope-challenger",
        ):
            self.assertIn(auditor, text, f"Missing auditor owner {auditor}")
        for tag in ("Merchant", "Service Provider", "SAQ A", "SAQ A-EP", "SAQ D"):
            self.assertIn(tag, text, f"Missing profile tag {tag}")

    def test_report_templates_complete(self) -> None:
        tpl_path = REPO_ROOT / "resources/pci_report_templates.md"
        self.assertTrue(tpl_path.is_file(), "resources/pci_report_templates.md is missing")
        text = tpl_path.read_text(encoding="utf-8")
        for artifact in (
            "pci_scope_map.md",
            "pci_review_report.md",
            "pci_resolution_log.md",
            "pci_drift_report.md",
        ):
            self.assertIn(artifact, text, f"Missing template for {artifact}")
        for marker in (
            "Overall Verdict",
            "Incomplete",
            "Fingerprint",
            "Verification Method",
            "Unverified / Outside Artifact Scope",
            "Deferred (Compensating Control / TRA Logged)",
            "Skipped Auditors",
            "Expires",
            "YYYY-MM-DD",
        ):
            self.assertIn(marker, text, f"Missing template field/section {marker}")

    def test_controls_reference_pci_v4_0_1_accuracy(self) -> None:
        controls = (REPO_ROOT / "resources/pci_dss_v4_0_1_controls.md").read_text(encoding="utf-8")
        # Profile matrix row for EntityRole must NOT misclassify 3.5.1.2 or 10.7.2 as SP-only
        entity_row = next(line for line in controls.splitlines() if "**`EntityRole`**" in line)
        self.assertNotIn("3.5.1.2", entity_row)
        self.assertNotIn("10.7.2", entity_row)
        self.assertIn("3.6.1.1", entity_row)
        self.assertIn("10.7.1", entity_row)

        # Req 10.2.2 has 6 mandatory data elements (10.2.1.1-10.2.1.7 has 7 mandatory events)
        for rel in (
            "resources/pci_dss_v4_0_1_controls.md",
            "agents/logging_audit.md",
            "README.md",
            "README.ja.md",
        ):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("7 mandatory elements", text, rel)
            self.assertNotIn("7 mandatory audit log fields", text, rel)
            self.assertNotIn("7 log fields", text, rel)
            self.assertNotIn("監査ログ必須 7 項目", text, rel)

        for rel in ("README.md", "README.ja.md"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            sp_lines = [line for line in text.splitlines() if "Service Provider" in line and "Appendix A1" in line]
            self.assertTrue(sp_lines, f"Expected Service Provider summary line in {rel}")
            for line in sp_lines:
                self.assertNotIn("10.7.2", line, f"{rel} misclassifies Req 10.7.2 as SP-only")
                self.assertIn("10.7.1", line, f"{rel} should cite SP-only Req 10.7.1")


class TestAgentsAndAdapters(unittest.TestCase):
    AUDITOR_SPECS = (
        ("scope_boundary.md", "pci-scope-boundary"),
        ("data_crypto.md", "pci-data-crypto"),
        ("auth_access.md", "pci-auth-access"),
        ("appsec_client.md", "pci-appsec-client"),
        ("logging_audit.md", "pci-logging-audit"),
        ("scope_challenger.md", "pci-scope-challenger"),
    )
    FORBIDDEN_CANONICAL_KEYS = {"tools", "permissionMode", "readonly", "omitClaudeMd"}

    def test_canonical_agents_purity_and_modes(self) -> None:
        for filename, expected_name in self.AUDITOR_SPECS:
            path = REPO_ROOT / "agents" / filename
            self.assertTrue(path.is_file(), f"Missing canonical agent: {path}")
            meta, body = parse_frontmatter(path)
            self.assertEqual(meta.get("name"), expected_name, filename)
            self.assertTrue(meta.get("description"), filename)
            self.assertEqual(meta.get("license"), "Apache-2.0", filename)
            self.assertFalse(
                self.FORBIDDEN_CANONICAL_KEYS.intersection(meta.keys()),
                f"Harness-specific keys leaked into agents/{filename}",
            )
            for token in (
                "Mode: REVIEW",
                "Mode: DRIFT",
                "Incomplete",
                "Unverified / Outside Artifact Scope",
                "resources/pci_dss_v4_0_1_controls.md",
                "Fingerprint",
                "PAN",
            ):
                self.assertIn(token, body, f"agents/{filename} missing {token}")

        syn_path = REPO_ROOT / "agents/synthesizer.md"
        self.assertTrue(syn_path.is_file(), "Missing agents/synthesizer.md")
        meta, body = parse_frontmatter(syn_path)
        self.assertEqual(meta.get("name"), "pci-synthesizer")
        self.assertEqual(meta.get("license"), "Apache-2.0")
        self.assertFalse(self.FORBIDDEN_CANONICAL_KEYS.intersection(meta.keys()))
        for token in (
            "pci_resolution_log.md",
            "Incomplete",
            "Conditional Pass",
            "Fail",
            "Pass",
            "Major",
            "Unverified / Outside Artifact Scope",
            "resources/pci_report_templates.md",
        ):
            self.assertIn(token, body, f"agents/synthesizer.md missing {token}")

    def test_claude_adapters_isolation(self) -> None:
        manifest = json.loads((REPO_ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        declared = manifest.get("agents", [])
        self.assertEqual(len(declared), 7)
        for rel in declared:
            self.assertTrue((REPO_ROOT / rel).is_file(), f"Declared Claude agent missing: {rel}")

        for filename, expected_name in self.AUDITOR_SPECS:
            path = REPO_ROOT / ".claude-plugin/agents" / filename
            meta, body = parse_frontmatter(path)
            self.assertEqual(meta.get("name"), expected_name)
            self.assertIs(meta.get("omitClaudeMd"), True, filename)
            self.assertEqual(meta.get("model"), "inherit", filename)
            self.assertEqual(meta.get("tools"), ["Read", "Grep", "Glob"], filename)
            self.assertIn(f"${{CLAUDE_PLUGIN_ROOT}}/agents/{filename}", body)

        syn_path = REPO_ROOT / ".claude-plugin/agents/synthesizer.md"
        meta, body = parse_frontmatter(syn_path)
        self.assertEqual(meta.get("name"), "pci-synthesizer")
        self.assertEqual(meta.get("model"), "inherit")
        self.assertEqual(meta.get("tools"), ["Read", "Grep", "Glob", "Write"])
        self.assertNotIn("Agent", meta.get("tools", []))
        self.assertNotIn("Bash", meta.get("tools", []))
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/agents/synthesizer.md", body)

    def test_cursor_adapters_isolation_and_rule(self) -> None:
        for filename, expected_name in self.AUDITOR_SPECS:
            path = REPO_ROOT / ".cursor-plugin/agents" / filename
            self.assertTrue(path.is_file(), f"Missing Cursor adapter: {path}")
            meta, body = parse_frontmatter(path)
            self.assertEqual(meta.get("name"), expected_name)
            self.assertIs(meta.get("readonly"), True, filename)
            self.assertEqual(meta.get("permissionMode"), "readonly", filename)
            self.assertEqual(meta.get("model"), "inherit", filename)
            self.assertIs(meta.get("is_background"), False, filename)
            self.assertIn(f"PCI_PLUGIN_ROOT/agents/{filename}", body)

        self.assertFalse(
            (REPO_ROOT / ".cursor-plugin/agents/synthesizer.md").exists(),
            "Cursor must not register an unrestricted synthesizer subagent",
        )
        rule_path = REPO_ROOT / ".cursor-plugin/rules/pci-dss-agent-plugins.mdc"
        self.assertTrue(rule_path.is_file(), "Missing Cursor routing rule")
        meta, body = parse_frontmatter(rule_path)
        self.assertIs(meta.get("alwaysApply"), True)
        self.assertIn("PCI_PLUGIN_ROOT", body)
        self.assertIn("parent", body.lower())


class TestSkills(unittest.TestCase):
    SKILL_NAMES = (
        "pci-scope",
        "pci-review",
        "pci-review-loop",
        "pci-resolve",
        "pci-drift-report",
    )

    def test_all_five_skills_structure(self) -> None:
        for skill in self.SKILL_NAMES:
            skill_dir = REPO_ROOT / "skills" / skill
            skill_md = skill_dir / "SKILL.md"
            openai_yaml = skill_dir / "agents/openai.yaml"
            icon_svg = skill_dir / "assets/icon.svg"

            self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
            meta, _ = parse_frontmatter(skill_md)
            self.assertEqual(meta.get("name"), skill)
            self.assertEqual(meta.get("license"), "Apache-2.0")
            self.assertTrue(meta.get("description"), f"Empty description in {skill_md}")

            self.assertTrue(openai_yaml.is_file(), f"Missing {openai_yaml}")
            yaml_text = openai_yaml.read_text(encoding="utf-8")
            for field in (
                "display_name:",
                "short_description:",
                'icon_small: "./assets/icon.svg"',
                'icon_large: "./assets/icon.svg"',
            ):
                self.assertIn(field, yaml_text, f"{openai_yaml} missing {field}")

            self.assertTrue(icon_svg.is_file(), f"Missing {icon_svg}")
            self.assertIn("<svg", icon_svg.read_text(encoding="utf-8"))

    def test_stateless_skills_enforce_isolation_and_harnesses(self) -> None:
        for skill in ("pci-review", "pci-review-loop", "pci-drift-report"):
            text = (REPO_ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            for token in (
                "docs/claude.md",
                "docs/codex.md",
                "docs/cursor.md",
                "Incomplete",
                "PCI artifact directory:",
                "EntityRole",
                "ComplianceProfile",
                "EvaluationMode",
            ):
                self.assertIn(token, text, f"skills/{skill}/SKILL.md missing {token}")

    def test_review_and_resolve_contracts(self) -> None:
        review_text = (REPO_ROOT / "skills/pci-review/SKILL.md").read_text(encoding="utf-8")
        for token in (
            "--diff",
            "--with-scanners",
            "scripts/run_scanners.py",
            "--all",
            "pci_resolution_log.md",
            "pci-synthesizer",
            "pci_review_report.md",
        ):
            self.assertIn(token, review_text, f"pci-review missing {token}")

        loop_text = (REPO_ROOT / "skills/pci-review-loop/SKILL.md").read_text(encoding="utf-8")
        for preset in ("quick-pr", "design-only", "iac-only", "client-payment-page"):
            self.assertIn(preset, loop_text, f"pci-review-loop missing preset {preset}")

        resolve_text = (REPO_ROOT / "skills/pci-resolve/SKILL.md").read_text(encoding="utf-8")
        for token in ("Blocker", "Major", "Nit", "pci_resolution_log.md", "Fingerprint", "YYYY-MM-DD"):
            self.assertIn(token, resolve_text, f"pci-resolve missing {token}")

        drift_text = (REPO_ROOT / "skills/pci-drift-report/SKILL.md").read_text(encoding="utf-8")
        for token in ("Mode: DRIFT", "pci_drift_report.md"):
            self.assertIn(token, drift_text, f"pci-drift-report missing {token}")


class TestDocumentationAndLinks(unittest.TestCase):
    DOC_FILES = (
        "README.md",
        "README.ja.md",
        "docs/harnesses.md",
        "docs/claude.md",
        "docs/codex.md",
        "docs/cursor.md",
    )
    LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")

    def test_docs_and_readmes_exist(self) -> None:
        for rel in self.DOC_FILES:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing doc file: {rel}")
            self.assertTrue(path.read_text(encoding="utf-8").strip(), f"Empty doc file: {rel}")

    def test_all_relative_markdown_links_resolve(self) -> None:
        for rel in self.DOC_FILES:
            doc_path = REPO_ROOT / rel
            text = doc_path.read_text(encoding="utf-8")
            # Strip fenced code blocks and inline code spans before extracting links
            stripped = re.sub(r"```[\s\S]*?```", "", text)
            stripped = re.sub(r"`[^`]+`", "", stripped)
            for target in self.LINK_RE.findall(stripped):
                if target.startswith(("http://", "https://", "mailto:", "#", "customization://")):
                    continue
                clean = target.split("#", 1)[0]
                if not clean:
                    continue
                resolved = (doc_path.parent / clean).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken link in {rel}: {target} -> {resolved}",
                )

    def test_readme_and_ja_parity(self) -> None:
        en = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        ja = (REPO_ROOT / "README.ja.md").read_text(encoding="utf-8")
        self.assertIn("README.ja.md", en)
        self.assertIn("README.md", ja)
        self.assertRegex(ja, r"[\u3040-\u30ff\u4e00-\u9fff]", "README.ja.md must contain Japanese text")
        for label, content in (("README.md", en), ("README.ja.md", ja)):
            for token in (
                "/pci-scope",
                "/pci-review",
                "/pci-review-loop",
                "/pci-resolve",
                "/pci-drift-report",
                "Antigravity",
                "Claude Code",
                "Codex",
                "Cursor",
                "irihit/pci-dss-agent-plugin",
            ):
                self.assertIn(token, content, f"{label} missing {token}")


class TestFixtures(unittest.TestCase):
    FIXTURE_FILES = (
        "tests/fixtures/sample_checkout_design.md",
        "tests/fixtures/sample_payment_handler.py",
        "tests/fixtures/sample_cde_network.tf",
    )
    PAN_CANDIDATE_RE = re.compile(r"(?<![0-9A-Fa-f])(?:\d[ -]?){12,18}\d(?![0-9A-Fa-f])")

    def test_fixtures_exist(self) -> None:
        for rel in self.FIXTURE_FILES:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing fixture: {rel}")
            self.assertTrue(path.read_text(encoding="utf-8").strip(), f"Empty fixture: {rel}")

    def test_zero_luhn_valid_pans_in_repo_content(self) -> None:
        scripts_dir = str(REPO_ROOT / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        from run_scanners import luhn_is_valid  # noqa: PLC0415

        scan_roots = (
            REPO_ROOT / "tests/fixtures",
            REPO_ROOT / "docs",
            REPO_ROOT / "resources",
            REPO_ROOT / "agents",
            REPO_ROOT / "skills",
            REPO_ROOT / "rules",
        )
        files_to_scan: list[Path] = [REPO_ROOT / "README.md", REPO_ROOT / "README.ja.md"]
        allowed_suffixes = {".md", ".py", ".tf", ".json", ".yaml", ".mdc"}
        for root in scan_roots:
            if root.exists():
                for path in root.rglob("*"):
                    if path.is_file() and path.suffix in allowed_suffixes:
                        files_to_scan.append(path)

        offenders: list[str] = []
        for path in files_to_scan:
            text = path.read_text(encoding="utf-8")
            for match in self.PAN_CANDIDATE_RE.findall(text):
                digits = re.sub(r"[ -]", "", match)
                if luhn_is_valid(digits):
                    offenders.append(f"{path.relative_to(REPO_ROOT)}: {match}")
        self.assertEqual(offenders, [], f"Luhn-valid PAN sequences found in repo: {offenders}")

    def test_no_non_generic_tool_assumptions(self) -> None:
        banned_terms = ("o" + "hm", "owl-" + "hummingbird", "e" + "gm")
        banned_re = re.compile(r"\b(?:" + "|".join(banned_terms) + r")\b", re.IGNORECASE)
        allowed_suffixes = {".md", ".py", ".tf", ".json", ".yaml", ".mdc"}
        offenders: list[str] = []
        for path in REPO_ROOT.rglob("*"):
            if ".git" in path.parts or "__pycache__" in path.parts or ".superpowers" in path.parts:
                continue
            if path.is_file() and path.suffix in allowed_suffixes:
                text = path.read_text(encoding="utf-8")
                if banned_re.search(text):
                    offenders.append(str(path.relative_to(REPO_ROOT)))
        self.assertEqual(offenders, [], f"Unexpected tool-specific references found: {offenders}")


if __name__ == "__main__":
    unittest.main()
