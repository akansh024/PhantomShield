"""
PhantomShield - Forensic Webhook Alert Dispatcher.

Dispatches non-blocking, cryptographically signed HTTP alerts to security operations
centers, SIEM pipelines, or messaging channels (Slack, Discord, PagerDuty) when
critical canary tripwires or deception honeypots are detonated.
"""

from __future__ import annotations

import hmac
import hashlib
import json
import logging
import os
import threading
import time
import urllib.request
from typing import Any, Optional

logger = logging.getLogger("phantomshield.forensics.webhook")


def _send_payload_background(webhook_url: str, payload_bytes: bytes, signature: str) -> None:
    try:
        req = urllib.request.Request(
            webhook_url,
            data=payload_bytes,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "PhantomShield-Alert-Dispatcher/2.1",
                "X-Phantom-Signature": signature,
                "X-Phantom-Event": "canary_detonation",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            logger.info("Canary webhook alert delivered: status=%s", resp.status)
    except Exception as exc:
        logger.warning("Canary webhook delivery to %s failed (non-blocking): %s", webhook_url, exc)


def dispatch_canary_webhook_alert(
    *,
    canary_name: str,
    path: str,
    session_id: str,
    ip_address: str,
    risk_score: float,
    details: Optional[dict[str, Any]] = None,
) -> bool:
    """
    Asynchronously fires a signed alert notification to CANARY_WEBHOOK_URL.
    Never blocks the requesting HTTP thread and swallows network errors safely.
    """
    webhook_url = os.getenv("CANARY_WEBHOOK_URL", "").strip()
    if not webhook_url:
        logger.debug("CANARY_WEBHOOK_URL not configured. Alert logged locally.")
        return False

    secret_key = os.getenv("JWT_SECRET", "phantom-webhook-signing-key").encode("utf-8")
    payload = {
        "event": "canary_detonation",
        "timestamp": time.time(),
        "canary_name": canary_name,
        "targeted_path": path,
        "session_id": session_id,
        "ip_address": ip_address,
        "post_detonation_risk": round(risk_score, 4),
        "details": details or {},
    }
    payload_bytes = json.dumps(payload, sort_keys=True).encode("utf-8")
    signature = hmac.new(secret_key, payload_bytes, hashlib.sha256).hexdigest()

    # Dispatch via detached background daemon thread to ensure zero latency overhead
    thread = threading.Thread(
        target=_send_payload_background,
        args=(webhook_url, payload_bytes, signature),
        daemon=True,
    )
    thread.start()
    return True
