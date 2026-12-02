"""
Unified forensic tracking entrypoints.
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Any, Optional

from fastapi import Request

from app.core.config import get_settings
from app.forensics.schemas import ForensicEvent
from app.forensics.sink import write_forensic_event
from app.session.models import SessionState


def _normalize_mode(raw_mode: Optional[str]) -> str:
    mode = (raw_mode or "REAL").upper()
    return "DECOY" if mode == "DECOY" else "REAL"


def mask_email(email: str) -> str:
    """Mask email for privacy compliance: john.doe@example.com -> j***e@e***m"""
    if not email or "@" not in email:
        return "***"
    user_part, domain_part = email.split("@", 1)
    masked_user = user_part[0] + "***" + (user_part[-1] if len(user_part) > 1 else "")
    if "." in domain_part:
        d_name, d_ext = domain_part.rsplit(".", 1)
        masked_domain = (d_name[0] + "***" if len(d_name) > 1 else "***") + "." + d_ext
    else:
        masked_domain = domain_part[0] + "***" if len(domain_part) > 1 else "***"
    return f"{masked_user}@{masked_domain}"


def pseudonymize_identifier(val: str) -> str:
    """Computes a keyed HMAC-SHA256 pseudonym for an email or sensitive ID."""
    if not val:
        return ""
    salt = get_settings().telemetry_salt.encode("utf-8")
    return hmac.new(salt, val.strip().lower().encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def sanitize_telemetry_payload(payload: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Redacts, masks, or hashes sensitive customer fields in telemetry payloads."""
    if not payload:
        return {}
    clean = {}
    for k, v in payload.items():
        if k in ("email", "user_email") and isinstance(v, str):
            clean[k + "_masked"] = mask_email(v)
            clean[k + "_hash"] = pseudonymize_identifier(v)
        elif k in ("name", "user_name", "customer_name") and isinstance(v, str):
            clean[k] = v[0] + "***" if len(v) > 0 else "***"
        elif k in ("password", "passcode", "secret") and isinstance(v, str):
            clean[k + "_length"] = len(v)
        elif k in ("card_number", "cvv", "pan"):
            continue  # Completely discard raw payment secrets
        else:
            clean[k] = v
    return clean


def track_session_event(
    *,
    session: SessionState,
    action: str,
    route: str,
    payload: Optional[dict[str, Any]] = None,
    method: Optional[str] = None,
    client_ip: Optional[str] = None,
    notes: Optional[str] = None,
) -> None:
    """
    Write a forensic event when only session context is available.
    """
    sanitized_payload = sanitize_telemetry_payload(payload)
    event = ForensicEvent(
        session_id=session.session_id,
        user_id=session.user_id,
        action=action,
        route=route,
        payload=sanitized_payload,
        mode=_normalize_mode(session.routing_state),
        method=method,
        client_ip=client_ip,
        risk_score=round(session.risk_score, 4),
        notes=notes,
    )
    write_forensic_event(event.to_record())


def track_event(
    request: Request,
    action: str,
    payload: Optional[dict[str, Any]] = None,
    notes: Optional[str] = None,
) -> None:
    """
    Write a forensic event from a request context.
    """
    session = getattr(request.state, "session", None)
    if session is None:
        return

    track_session_event(
        session=session,
        action=action,
        route=request.url.path,
        payload=payload,
        method=request.method,
        client_ip=request.client.host if request.client else "unknown",
        notes=notes,
    )
