"""Synthetic payment handler fixture with intentional PCI-DSS v4.0.1 violations.

All sample values are clearly non-Luhn synthetic placeholders; never commit real card data.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Any

logger = logging.getLogger(__name__)

# Intentionally insecure session timeout (8 hours > 15 min Req 8.2.8)
SESSION_IDLE_TIMEOUT_SECONDS = 28800

# Synthetic non-Luhn placeholder (sum=1 mod 10 != 0)
SYNTHETIC_NON_LUHN_CARD = "0000-0000-0000-0001"


def hash_pan_weakly(pan: str) -> str:
    """Intentional Req 3.5.1.1 violation: unkeyed MD5 hash of PAN."""
    return hashlib.md5(pan.encode("utf-8")).hexdigest()


def process_checkout(payload: dict[str, Any], db_conn: Any) -> dict[str, str]:
    """Intentional Req 3.3.1, 3.4.1, and 10.2.2 violations."""
    # Intentional Blocker: logs full request payload containing card_number and cvv
    logger.info("Incoming checkout request payload=%s", payload)

    card_number = str(payload["card_number"])
    cvv = str(payload["cvv"])
    pan_hash = hash_pan_weakly(card_number)

    # Intentional Blocker: persists post-auth CVV (SAD) and unmasked PAN
    db_conn.execute(
        "INSERT INTO payment_attempts (pan_plain, pan_hash, cvv) VALUES (%s, %s, %s)",
        (card_number, pan_hash, cvv),
    )

    # Intentional Req 3.4.1 violation: exposes 12 digits instead of max first-6/last-4
    return {
        "status": "authorized",
        "card_preview": card_number[:12] + "****",
    }
