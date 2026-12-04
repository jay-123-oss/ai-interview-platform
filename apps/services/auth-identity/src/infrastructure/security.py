"""auth-identity security utilities backed by bcrypt and shared_python PyJWT."""

from __future__ import annotations

import hashlib
from datetime import timedelta
import bcrypt

from shared_python.security import (
    TokenPayload,
    UserContext,
    create_access_token as _create_access_token,
    create_refresh_token as _create_refresh_token,
    decode_token,
    get_current_user,
)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def hash_token(token: str) -> str:
    """SHA-256 hash for storing refresh/reset tokens safely in DB."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    user_id: str,
    email: str = "",
    role: str = "candidate",
    expires_delta: timedelta | None = None,
) -> str:
    return _create_access_token(
        user_id=user_id,
        email=email,
        role=role,
        expires_delta=expires_delta,
    )


def create_refresh_token(
    user_id: str,
    email: str = "",
    role: str = "candidate",
    expires_delta: timedelta | None = None,
) -> str:
    return _create_refresh_token(
        user_id=user_id,
        email=email,
        role=role,
        expires_delta=expires_delta,
    )


__all__ = [
    "TokenPayload",
    "UserContext",
    "hash_password",
    "verify_password",
    "hash_token",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "get_current_user",
]
