"""Unit tests for scripts/run_scanners.py deterministic PAN & secret redaction."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def make_luhn(prefix: str) -> str:
    """Compute a synthetic Luhn-valid digit string from a numeric prefix."""
    digits = [int(ch) for ch in prefix]
    # Append placeholder check digit 0 and compute mod-10 complement
    total = 0
    for idx, d in enumerate(reversed(digits)):
        if idx % 2 == 0:
            doubled = d * 2
            total += doubled - 9 if doubled > 9 else doubled
        else:
            total += d
    check = (10 - (total % 10)) % 10
    return f"{prefix}{check}"


class TestScannerRedaction(unittest.TestCase):
    def test_luhn_is_valid(self) -> None:
        import run_scanners  # noqa: PLC0415

        pan16 = make_luhn("400000123456789")
        pan15 = make_luhn("37000012345678")
        bad_last = str((int(pan16[-1]) + 1) % 10)
        invalid_pan16 = pan16[:-1] + bad_last

        self.assertTrue(run_scanners.luhn_is_valid(pan16))
        self.assertTrue(run_scanners.luhn_is_valid(pan15))
        self.assertFalse(run_scanners.luhn_is_valid(invalid_pan16))
        self.assertFalse(run_scanners.luhn_is_valid("123456789012"))  # <13 digits
        self.assertFalse(run_scanners.luhn_is_valid("12345678901234567890"))  # >19 digits
        self.assertFalse(run_scanners.luhn_is_valid("400000abcdef7890"))

    def test_redact_pans_formats(self) -> None:
        import run_scanners  # noqa: PLC0415

        pan = make_luhn("400000123456789")
        dashed = f"{pan[0:4]}-{pan[4:8]}-{pan[8:12]}-{pan[12:16]}"
        spaced = f"{pan[0:4]} {pan[4:8]} {pan[8:12]} {pan[12:16]}"
        expected = f"{pan[:6]}******{pan[-4:]}"

        text = f"raw={pan} dashed={dashed} spaced={spaced}"
        redacted = run_scanners.redact_pans(text)
        self.assertNotIn(pan, redacted)
        self.assertNotIn(dashed, redacted)
        self.assertNotIn(spaced, redacted)
        self.assertEqual(redacted.count(expected), 3)

    def test_redact_pans_preserves_non_pan_identifiers(self) -> None:
        import run_scanners  # noqa: PLC0415

        pan = make_luhn("400000123456789")
        non_luhn_order = pan[:-1] + str((int(pan[-1]) + 1) % 10)
        text = (
            f"order_id={non_luhn_order} "
            "ts=2026-12-05T15:30:00Z "
            "uuid=550e8400-e29b-41d4-a716-446655440000 "
            "short=123456789012"
        )
        self.assertEqual(run_scanners.redact_pans(text), text)

    def test_redact_secrets(self) -> None:
        import run_scanners  # noqa: PLC0415

        stripe_sample = "sk_" + "live_" + "51FakeKeyMaterial0000000000"
        aws_sample = "AKIA" + "IOSFODNN7EXAMPLE"
        raw = (
            "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc.def\n"
            'api_key="super_secret_value_12345"\n'
            f"stripe_key={stripe_sample}\n"
            f"aws_key={aws_sample}\n"
        )
        cleaned = run_scanners.redact_secrets(raw)
        self.assertNotIn("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", cleaned)
        self.assertNotIn("super_secret_value_12345", cleaned)
        self.assertNotIn(stripe_sample, cleaned)
        self.assertNotIn(aws_sample, cleaned)
        self.assertGreaterEqual(cleaned.count("[REDACTED_SECRET]"), 4)

    def test_run_scanners_no_installed_scanners(self) -> None:
        import run_scanners  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_file = tmp_path / "scanner_summary.md"
            with mock.patch("shutil.which", return_value=None):
                rc = run_scanners.run_scanners([tmp_path], out_file)
            self.assertEqual(rc, 0)
            self.assertTrue(out_file.is_file())
            content = out_file.read_text(encoding="utf-8")
            self.assertIn("No supported local CLI scanners detected", content)

    def test_run_scanners_redacts_subprocess_output(self) -> None:
        import run_scanners  # noqa: PLC0415

        pan = make_luhn("510000987654321")
        masked = f"{pan[:6]}******{pan[-4:]}"
        fake_secret = "sk_" + "live_" + "99DummySecretPayload12345"

        completed = subprocess.CompletedProcess(
            args=["gitleaks"],
            returncode=1,
            stdout=f"Finding at checkout.py:42 pan={pan} key={fake_secret}\n",
            stderr="",
        )

        def fake_which(name: str) -> str | None:
            return "/usr/bin/gitleaks" if name == "gitleaks" else None

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_file = tmp_path / "scanner_summary.md"
            with (
                mock.patch("shutil.which", side_effect=fake_which),
                mock.patch("subprocess.run", return_value=completed),
            ):
                rc = run_scanners.run_scanners([tmp_path], out_file)
            self.assertEqual(rc, 0)
            content = out_file.read_text(encoding="utf-8")
            self.assertIn(masked, content)
            self.assertIn("[REDACTED_SECRET]", content)
            self.assertNotIn(pan, content)
            self.assertNotIn(fake_secret, content)

    def test_redact_pans_common_scanner_formats(self) -> None:
        import run_scanners  # noqa: PLC0415

        pan = make_luhn("411111111111111")
        dashed = f"{pan[0:4]}-{pan[4:8]}-{pan[8:12]}-{pan[12:16]}"
        spaced = f"{pan[0:4]} {pan[4:8]} {pan[8:12]} {pan[12:16]}"
        masked = f"{pan[:6]}******{pan[-4:]}"

        cases = [
            (f"checkout.py:43 {dashed}", f"checkout.py:43 {masked}"),
            (f"checkout.py:43 {pan}", f"checkout.py:43 {masked}"),
            (f"checkout.py:42 {dashed}", f"checkout.py:42 {masked}"),
            (f"2026-12-05 {spaced}", f"2026-12-05 {masked}"),
            (f"card: {spaced} 123", f"card: {masked} 123"),
            (f"card: {spaced} 12/28", f"card: {masked} 12/28"),
            (f"card{pan}", f"card{masked}"),
            (f"VISA{pan}", f"VISA{masked}"),
            (f"{pan}a", f"{masked}a"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                actual = run_scanners.redact_pans(raw)
                self.assertEqual(actual, expected)
                self.assertNotIn(pan, actual)
                self.assertNotIn(dashed, actual)
                self.assertNotIn(spaced, actual)

        # Pure SHA-256 hex digest containing a coincidental 16-digit decimal run must remain untouched
        sha_like = f"sha256=deadbeef{pan}cafe0123456789abcdef0123456789ab"
        self.assertEqual(run_scanners.redact_pans(sha_like), sha_like)

    def test_redact_secrets_json_env_spaces_and_cvv(self) -> None:
        import run_scanners  # noqa: PLC0415

        pem_header = "-----BEGIN " + "RSA PRIVATE KEY-----"
        pem_footer = "-----END " + "RSA PRIVATE KEY-----"
        aws_secret_sample = "wJalrXUtnFEMI/" + "K7MDENG/bPxRfiCYEXAMPLEKEY"
        raw = (
            '{"api_key": "secret123456", "token": "tok_json_998877"}\n'
            f"AWS_SECRET_ACCESS_KEY={aws_secret_sample}\n"
            'password = "my pass phrase with spaces"\n'
            f"{pem_header}\nMIIEowIBAAKCAQEA123456\n{pem_footer}\n"
            '{"cvv": "123", "cvc": "4567"}\n'
            "security_code=890\n"
        )
        cleaned = run_scanners.redact_secrets(raw)
        for leak in (
            "secret123456",
            "tok_json_998877",
            aws_secret_sample,
            "my pass phrase with spaces",
            "MIIEowIBAAKCAQEA123456",
            '"123"',
            '"4567"',
            "890",
        ):
            self.assertNotIn(leak, cleaned, f"Secret/SAD leaked: {leak}\n{cleaned}")
        self.assertGreaterEqual(cleaned.count("[REDACTED_SECRET]"), 4)
        self.assertIn("[REDACTED_PRIVATE_KEY]", cleaned)
        self.assertGreaterEqual(cleaned.count("[REDACTED_SAD]"), 3)

    def test_build_command_prevents_flag_injection(self) -> None:
        import run_scanners  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            tricky = Path(tmp) / "-payment.py"
            tricky.write_text("# test\n", encoding="utf-8")
            rel_tricky = Path("-payment.py")
            # Build command against resolved path from cwd=tmp
            import os  # noqa: PLC0415

            old_cwd = Path.cwd()
            try:
                os.chdir(tmp)
                for scanner in run_scanners.SUPPORTED_SCANNERS:
                    cmd = run_scanners._build_command(scanner, rel_tricky)
                    target_args = [arg for arg in cmd if arg.endswith("-payment.py")]
                    self.assertEqual(len(target_args), 1, f"{scanner}: {cmd}")
                    self.assertFalse(
                        target_args[0].startswith("-"),
                        f"{scanner} passed flag-like target path: {target_args[0]}",
                    )
            finally:
                os.chdir(old_cwd)

    def test_run_scanners_rejects_unknown_scanner_name(self) -> None:
        import run_scanners  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_file = tmp_path / "scanner_summary.md"
            rc = run_scanners.run_scanners([tmp_path], out_file, scanners=["gitleak"])
            self.assertNotEqual(rc, 0)
            self.assertFalse(out_file.exists())


if __name__ == "__main__":
    unittest.main()
