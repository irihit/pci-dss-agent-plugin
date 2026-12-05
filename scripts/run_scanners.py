#!/usr/bin/env python3
"""Read-only local CLI scanner wrapper with deterministic Luhn PAN & secret redaction.

Zero third-party dependencies (Python 3 standard library only).
Intended to be executed only by the stateful parent orchestrator upon explicit user opt-in.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

SUPPORTED_SCANNERS = ("gitleaks", "semgrep", "checkov", "trivy")
MAX_SCANNER_CHARS = 32_000

# Grouped PANs with a consistent single separator (space or hyphen): 4-4-4-4, 4-6-5, 4-4-4-4-3, etc.
_GROUPED_PAN_RE = re.compile(r"(?<!\d)\d{4,6}(?P<sep>[ -])\d{4,6}(?:(?P=sep)\d{1,7}){1,3}(?!\d)")
# Contiguous 13-19 digit PAN candidates.
_CONTIGUOUS_PAN_RE = re.compile(r"(?<!\d)\d{13,19}(?!\d)")
# Genuine UUID or >=32-char pure hexadecimal digest (MD5/SHA-1/SHA-256/SHA-512).
_UUID_RE = re.compile(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$")
_HEX_DIGEST_RE = re.compile(r"^[0-9A-Fa-f]{32,}$")

# Deterministic secret & SAD (CVV/CVC/CID) redaction patterns.
_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9\-._~+/]+=*"), r"\1[REDACTED_SECRET]"),
    (re.compile(r"\b(?:sk_live_|sk_test_|rk_live_|rk_test_|pk_live_)[A-Za-z0-9_]{8,}\b"), "[REDACTED_SECRET]"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "[REDACTED_SECRET]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[REDACTED_SECRET]"),
    (
        re.compile(
            r'(?i)(["\']?(?:[A-Za-z0-9_]*_)?(?:cvv|cvc|cvv2|cvc2|cid|security_code)["\']?\s*[:=]\s*)(["\'])\d{3,4}\2'
        ),
        r"\1\2[REDACTED_SAD]\2",
    ),
    (
        re.compile(
            r'(?i)(["\']?(?:[A-Za-z0-9_]*_)?(?:cvv|cvc|cvv2|cvc2|cid|security_code)["\']?\s*[:=]\s*)\d{3,4}(?!\d)'
        ),
        r"\1[REDACTED_SAD]",
    ),
    (
        re.compile(
            r'(?i)(["\']?[A-Za-z0-9_]*(?:api_?key|secret(?:_?key|_?access_?key)?|password|passwd|(?:access_?|auth_?)?token|private_?key)["\']?\s*[:=]\s*)(["\'])([^"\']{4,})\2'
        ),
        r"\1\2[REDACTED_SECRET]\2",
    ),
    (
        re.compile(
            r'(?i)(["\']?[A-Za-z0-9_]*(?:api_?key|secret(?:_?key|_?access_?key)?|password|passwd|(?:access_?|auth_?)?token|private_?key)["\']?\s*[:=]\s*)([^"\'\s,;}\]]{6,})'
        ),
        r"\1[REDACTED_SECRET]",
    ),
)


def _is_inside_hex_or_uuid(text: str, start: int, end: int) -> bool:
    """Return True if the span sits inside a UUID or >=32-char hex digest (with hex letters)."""
    lo = start
    while lo > 0 and text[lo - 1] in "0123456789abcdefABCDEF-":
        lo -= 1
    hi = end
    while hi < len(text) and text[hi] in "0123456789abcdefABCDEF-":
        hi += 1
    token = text[lo:hi].strip("-")
    if _UUID_RE.match(token):
        return True
    if _HEX_DIGEST_RE.match(token) and any(ch in "abcdefABCDEF" for ch in token):
        return True
    return False


def luhn_is_valid(digits: str) -> bool:
    """Return True if digits is an ASCII 13-19 digit string satisfying the Luhn checksum."""
    if not digits.isascii() or not digits.isdigit():
        return False
    if not (13 <= len(digits) <= 19):
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        val = ord(ch) - 48
        if idx % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


def _mask_digits(digits: str) -> str:
    return f"{digits[:6]}{'*' * (len(digits) - 10)}{digits[-4:]}"


def redact_pans(text: str) -> str:
    """Mask every Luhn-valid 13-19 digit sequence (contiguous, spaced, or hyphenated)."""

    def _replace_grouped(match: re.Match[str]) -> str:
        if _is_inside_hex_or_uuid(text, match.start(), match.end()):
            return match.group(0)
        raw = match.group(0)
        sep = match.group("sep")
        groups = raw.split(sep)
        # Try shortest valid >=3-group prefix first so trailing CVV/expiry tokens are never swallowed.
        for count in range(3, len(groups) + 1):
            prefix_digits = "".join(groups[:count])
            if luhn_is_valid(prefix_digits):
                remainder = sep + sep.join(groups[count:]) if count < len(groups) else ""
                return _mask_digits(prefix_digits) + remainder
        return raw

    stage1 = _GROUPED_PAN_RE.sub(_replace_grouped, text)

    def _replace_contiguous(match: re.Match[str]) -> str:
        if _is_inside_hex_or_uuid(stage1, match.start(), match.end()):
            return match.group(0)
        digits = match.group(0)
        if not luhn_is_valid(digits):
            return digits
        return _mask_digits(digits)

    return _CONTIGUOUS_PAN_RE.sub(_replace_contiguous, stage1)


def redact_secrets(text: str) -> str:
    """Deterministically mask common bearer tokens, API keys, credential assignments, and CVV/SAD fields."""
    result = text
    for pattern, repl in _SECRET_PATTERNS:
        result = pattern.sub(repl, result)
    return result


def sanitize_output(text: str) -> str:
    """Apply both PAN redaction and secret redaction before output enters LLM context."""
    return redact_secrets(redact_pans(text))


def detect_scanners(requested: Sequence[str] | None = None) -> list[str]:
    """Return installed scanners from the requested list (or all supported scanners)."""
    candidates = SUPPORTED_SCANNERS if not requested else tuple(s.strip().lower() for s in requested if s.strip())
    found: list[str] = []
    for name in candidates:
        if name in SUPPORTED_SCANNERS and shutil.which(name):
            found.append(name)
    return found


def _build_command(scanner: str, target: Path) -> list[str]:
    t = str(target.resolve())
    if scanner == "gitleaks":
        return ["gitleaks", "detect", "--no-git", "--source", t, "--redact"]
    if scanner == "semgrep":
        return ["semgrep", "scan", "--config", "auto", "--quiet", t]
    if scanner == "checkov":
        flag = "-d" if target.is_dir() else "-f"
        return ["checkov", flag, t, "--compact", "--quiet"]
    if scanner == "trivy":
        return ["trivy", "config", t, "--quiet"]
    raise ValueError(f"Unsupported scanner: {scanner}")


def run_scanners(
    targets: Sequence[Path],
    out_path: Path,
    scanners: Sequence[str] | None = None,
    timeout_sec: int = 120,
) -> int:
    """Execute available local read-only CLI scanners and write a PAN-redacted Markdown summary."""
    if scanners:
        unknown = [s.strip() for s in scanners if s.strip() and s.strip().lower() not in SUPPORTED_SCANNERS]
        if unknown:
            print(
                f"Error: unsupported scanner(s): {', '.join(unknown)}. "
                f"Supported scanners: {', '.join(SUPPORTED_SCANNERS)}",
                file=sys.stderr,
            )
            return 2

    installed = detect_scanners(scanners)
    lines: list[str] = [
        "# Sanitized Local CLI Scanner Summary",
        "",
        f"- **Targets:** {', '.join(str(t) for t in targets)}",
        f"- **Detected Scanners:** {', '.join(installed) if installed else 'None'}",
        "- **Sanitization:** Deterministic Luhn PAN redaction (`BIN(6)******LAST(4)`) and secret masking applied.",
        "",
    ]

    if not installed:
        lines.append("No supported local CLI scanners detected on PATH (`gitleaks`, `semgrep`, `checkov`, `trivy`).")
        lines.append("Proceeding with pure LLM read-only audit.")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return 0

    for scanner in installed:
        lines.append(f"## Scanner: `{scanner}`")
        for target in targets:
            if not target.exists():
                lines.append(f"- Target `{target}` does not exist (skipped).")
                continue
            cmd = _build_command(scanner, target)
            try:
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    check=False,
                )
                combined = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
                sanitized = sanitize_output(combined).strip()
                if len(sanitized) > MAX_SCANNER_CHARS:
                    sanitized = sanitized[:MAX_SCANNER_CHARS] + "\n... [OUTPUT TRUNCATED]"
                lines.append(f"### Target: `{target}` (exit code: {proc.returncode})")
                lines.append("")
                if sanitized:
                    lines.append("```text")
                    lines.append(sanitized)
                    lines.append("```")
                else:
                    lines.append("_No findings reported._")
                lines.append("")
            except subprocess.TimeoutExpired:
                lines.append(f"### Target: `{target}` (timed out after {timeout_sec}s)")
                lines.append("")
            except OSError as exc:
                lines.append(f"### Target: `{target}` (execution error: {sanitize_output(str(exc))})")
                lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run installed local CLI security scanners and redact Luhn PANs & secrets."
    )
    parser.add_argument("--target", nargs="+", required=True, help="One or more file or directory paths to scan.")
    parser.add_argument("--out", required=True, help="Output Markdown path for sanitized scanner summary.")
    parser.add_argument(
        "--scanners",
        default="",
        help="Optional comma-separated subset of scanners (gitleaks,semgrep,checkov,trivy).",
    )
    parser.add_argument("--timeout", type=int, default=120, help="Per-scanner timeout in seconds (default: 120).")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    requested = [s.strip() for s in args.scanners.split(",") if s.strip()] if args.scanners else None
    targets = [Path(t) for t in args.target]
    return run_scanners(targets=targets, out_path=Path(args.out), scanners=requested, timeout_sec=args.timeout)


if __name__ == "__main__":
    sys.exit(main())
