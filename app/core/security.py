"""
PhantomShield - Core Security & Cryptography Utilities.

Enforces Argon2id (OWASP & NIST Gold Standard) password hashing with memory-hardness
and GPU resistance, while maintaining backward compatibility with legacy bcrypt hashes.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any, Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import bcrypt
from jose import jwt, JWTError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Argon2id hasher configured with recommended OWASP parameters
_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,  # 64 MiB
    parallelism=1,
    hash_len=32,
)


def _secret_key() -> str:
    return get_settings().jwt_secret


def hash_password(password: str) -> str:
    """
    Hashes a password using Argon2id.
    """
    return _hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """
    Verifies a password against an Argon2id or legacy bcrypt hash.
    """
    if hashed.startswith("$argon2"):
        try:
            return _hasher.verify(hashed, plain)
        except VerifyMismatchError:
            return False
        except Exception as e:
            logger.warning("Argon2 verification failed: %s", e)
            return False

    # Fallback to bcrypt for legacy hashes
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(data: dict[str, Any]) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, _secret_key(), algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict[str, Any]]:
    try:
        return jwt.decode(token, _secret_key(), algorithms=[ALGORITHM])
    except JWTError:
        return None
