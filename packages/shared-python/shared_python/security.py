"""Real JWT (HS256 via PyJWT) authentication, RBAC, and ownership enforcement."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from shared_python.config import get_settings

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class TokenPayload:
    sub: str
    email: str
    role: str
    token_type: str
    jti: str
    exp: int
    iat: int


@dataclass(frozen=True)
class UserContext:
    user_id: str
    email: str
    role: str
    jti: str


def create_access_token(
    user_id: str,
    email: str = "",
    role: str = "candidate",
    expires_delta: timedelta | None = None,
    secret_key: str | None = None,
    algorithm: str | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    secret = secret_key or settings.jwt_secret
    alg = algorithm or settings.jwt_algorithm
    now = datetime.now(timezone.utc)
    exp = now + (expires_delta or timedelta(minutes=settings.access_token_expires_minutes))
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=alg)


def create_refresh_token(
    user_id: str,
    email: str = "",
    role: str = "candidate",
    expires_delta: timedelta | None = None,
    secret_key: str | None = None,
    algorithm: str | None = None,
) -> str:
    """Create a signed JWT refresh token."""
    settings = get_settings()
    secret = secret_key or settings.jwt_secret
    alg = algorithm or settings.jwt_algorithm
    now = datetime.now(timezone.utc)
    exp = now + (expires_delta or timedelta(days=settings.refresh_token_expires_days))
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=alg)


def decode_token(
    token: str,
    secret_key: str | None = None,
    algorithm: str | None = None,
    expected_type: str | None = None,
) -> TokenPayload:
    """Verify signature, expiration, and claims of a JWT token."""
    settings = get_settings()
    secret = secret_key or settings.jwt_secret
    alg = algorithm or settings.jwt_algorithm
    try:
        raw: dict[str, Any] = jwt.decode(token, secret, algorithms=[alg])
    except jwt.ExpiredSignatureError as exc:
        raise ValueError("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise ValueError(f"Invalid token: {exc}") from exc

    sub = raw.get("sub")
    if not sub:
        raise ValueError("Token missing subject")

    token_type = raw.get("type", "access")
    if expected_type and token_type != expected_type:
        raise ValueError(f"Expected {expected_type} token, got {token_type}")

    return TokenPayload(
        sub=str(sub),
        email=str(raw.get("email", "")),
        role=str(raw.get("role", "candidate")),
        token_type=str(token_type),
        jti=str(raw.get("jti", "")),
        exp=int(raw.get("exp", 0)),
        iat=int(raw.get("iat", 0)),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> UserContext:
    """FastAPI dependency that enforces a valid Bearer access JWT."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return UserContext(
        user_id=payload.sub,
        email=payload.email,
        role=payload.role,
        jti=payload.jti,
    )


def require_role(*allowed_roles: str) -> Callable[[UserContext], UserContext]:
    """Dependency factory enforcing RBAC role membership."""

    def _checker(user: UserContext = Depends(get_current_user)) -> UserContext:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' lacks permission; required: {allowed_roles}",
            )
        return user

    return _checker


def require_owner(resource_user_id: str, current_user: UserContext) -> None:
    """Enforce resource ownership (admins may bypass)."""
    if current_user.role == "admin":
        return
    if str(resource_user_id) != str(current_user.user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: resource belongs to another user",
        )
