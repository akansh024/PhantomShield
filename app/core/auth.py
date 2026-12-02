"""
PhantomShield – Authentication Utilities (Corrected)

Handles JWT generation and identity proofing.
Strict rule: JWT must only contain identity (user_id, session_id).
Authority remains with the server-side session.
"""

from __future__ import annotations
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

from app.core.config import get_settings
from app.core.security import hash_password, verify_password

# Config
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

def create_identity_token(user_id: str, session_id: str) -> str:
    """
    Creates a JWT containing ONLY identity proof.
    Never includes routing_state, risk_score, or permissions.
    """
    settings = get_settings()
    now_utc = datetime.now(timezone.utc)
    expire = now_utc + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # Payload is identity-only as per architectural rule #2
    payload = {
        "sub": user_id,
        "sid": session_id,
        "iat": now_utc,
        "exp": expire
    }
    
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)

def decode_identity_token(token: str) -> dict | None:
    """
    Decodes and validates a JWT identity proof.
    """
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except JWTError:
        return None
