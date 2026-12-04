"""auth-identity API routes with PostgreSQL persistence and PyJWT rotation."""

from __future__ import annotations

import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from shared_python.config import get_settings
from shared_python.security import UserContext, get_current_user
from infrastructure.database import (
    create_user,
    delete_user,
    get_user,
    get_user_by_email,
    is_refresh_token_valid,
    reset_password_by_token,
    revoke_all_user_tokens,
    revoke_refresh_token,
    set_email_verified,
    set_reset_token,
    store_refresh_token,
    update_user_login,
)
from infrastructure.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])

_FAILED_LOGINS: dict[str, list[float]] = defaultdict(list)
_MAX_FAILED_ATTEMPTS = 5
_LOCKOUT_SECONDS = 60


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: str


class UserProfileResponse(BaseModel):
    user_id: str
    email: str
    role: str
    full_name: Optional[str] = None
    is_verified: bool
    status: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


def _issue_token_pair(user: dict) -> TokenResponse:
    settings = get_settings()
    user_id = str(user["id"])
    email = user["email"]
    role = user.get("role", "candidate")
    access_token = create_access_token(user_id=user_id, email=email, role=role)
    refresh_token = create_refresh_token(user_id=user_id, email=email, role=role)
    payload = decode_token(refresh_token, expected_type="refresh")
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.refresh_token_expires_days
    )
    store_refresh_token(
        user_id=user_id,
        jti=payload.jti,
        token_hash=hash_token(refresh_token),
        expires_at=expires_at,
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expires_minutes * 60,
        user_id=user_id,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest) -> TokenResponse:
    existing = get_user_by_email(request.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email address already registered",
        )
    verification_token = secrets.token_urlsafe(32)
    user = create_user(
        email=request.email,
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        role="candidate",
        verification_token=hash_token(verification_token),
    )
    return _issue_token_pair(user)


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest) -> TokenResponse:
    email_key = request.email.lower()
    now = time.time()
    recent_failures = [t for t in _FAILED_LOGINS[email_key] if t > now - _LOCKOUT_SECONDS]
    _FAILED_LOGINS[email_key] = recent_failures
    if len(recent_failures) >= _MAX_FAILED_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Try again later.",
        )

    user = get_user_by_email(request.email)
    if not user or not verify_password(request.password, user["password_hash"]):
        _FAILED_LOGINS[email_key].append(now)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    _FAILED_LOGINS.pop(email_key, None)
    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not active",
        )
    update_user_login(user["id"])
    return _issue_token_pair(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(request: RefreshRequest) -> TokenResponse:
    try:
        payload = decode_token(request.refresh_token, expected_type="refresh")
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    token_hash = hash_token(request.refresh_token)
    if not is_refresh_token_valid(payload.jti, token_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token revoked or expired",
        )

    user = get_user(payload.sub)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    revoke_refresh_token(payload.jti)
    return _issue_token_pair(user)


@router.post("/logout")
def logout(
    body: LogoutRequest | None = None,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    if body and body.refresh_token:
        try:
            payload = decode_token(body.refresh_token, expected_type="refresh")
            if payload.sub == current_user.user_id:
                revoke_refresh_token(payload.jti)
        except ValueError:
            pass
    else:
        revoke_all_user_tokens(current_user.user_id)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: UserContext = Depends(get_current_user)) -> UserProfileResponse:
    user = get_user(current_user.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserProfileResponse(
        user_id=user["id"],
        email=user["email"],
        role=user["role"],
        full_name=user.get("full_name"),
        is_verified=bool(user.get("email_verified", False)),
        status=user.get("status", "active"),
    )


@router.post("/verify-email")
def verify_email(current_user: UserContext = Depends(get_current_user)) -> dict:
    ok = set_email_verified(current_user.user_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"status": "verified", "user_id": current_user.user_id}


@router.post("/password-reset/request")
def request_password_reset(request: PasswordResetRequest) -> dict:
    raw_token = secrets.token_urlsafe(32)
    set_reset_token(request.email, hash_token(raw_token))
    return {"status": "reset_requested"}


@router.post("/password-reset/confirm")
def confirm_password_reset(request: PasswordResetConfirm) -> dict:
    ok = reset_password_by_token(
        hash_token(request.token), hash_password(request.new_password)
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    return {"status": "password_reset"}


@router.delete("/account")
def delete_account(current_user: UserContext = Depends(get_current_user)) -> dict:
    ok = delete_user(current_user.user_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"status": "deleted", "user_id": current_user.user_id}
