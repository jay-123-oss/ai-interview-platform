"""auth-identity PostgreSQL database operations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from shared_python.db import get_conn


def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Fetch a user record by email address."""
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id::text, email, password_hash, full_name, role, status,
                   email_verified, verification_token, reset_token,
                   last_login_at, created_at, updated_at
            FROM users
            WHERE lower(email) = lower(%s)
            """,
            (email,),
        ).fetchone()
        return dict(row) if row else None


def get_user(user_id: str) -> dict[str, Any] | None:
    """Fetch a user record by UUID."""
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id::text, email, password_hash, full_name, role, status,
                   email_verified, verification_token, reset_token,
                   last_login_at, created_at, updated_at
            FROM users
            WHERE id = %s::uuid
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def create_user(
    email: str,
    password_hash: str,
    full_name: str | None = None,
    role: str = "candidate",
    verification_token: str | None = None,
) -> dict[str, Any]:
    """Insert a new user into PostgreSQL and return the created row."""
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO users (email, password_hash, full_name, role, verification_token, verification_sent_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id::text, email, password_hash, full_name, role, status,
                      email_verified, created_at, updated_at
            """,
            (
                email.lower(),
                password_hash,
                full_name,
                role,
                verification_token,
                datetime.now(timezone.utc) if verification_token else None,
            ),
        ).fetchone()
        return dict(row)


def update_user_login(user_id: str) -> None:
    """Update last_login_at timestamp."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET last_login_at = NOW() WHERE id = %s::uuid",
            (user_id,),
        )


def set_email_verified(user_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE users
            SET email_verified = TRUE, verification_token = NULL
            WHERE id = %s::uuid
            """,
            (user_id,),
        )
        return cur.rowcount > 0


def set_reset_token(email: str, token_hash: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE users
            SET reset_token = %s, reset_sent_at = NOW()
            WHERE lower(email) = lower(%s)
            """,
            (token_hash, email),
        )
        return cur.rowcount > 0


def reset_password_by_token(token_hash: str, new_password_hash: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE users
            SET password_hash = %s, reset_token = NULL, reset_sent_at = NULL
            WHERE reset_token = %s
            """,
            (new_password_hash, token_hash),
        )
        return cur.rowcount > 0


def delete_user(user_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM users WHERE id = %s::uuid", (user_id,))
        return cur.rowcount > 0


def store_refresh_token(
    user_id: str, jti: str, token_hash: str, expires_at: datetime
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO refresh_tokens (user_id, jti, token_hash, expires_at)
            VALUES (%s::uuid, %s, %s, %s)
            """,
            (user_id, jti, token_hash, expires_at),
        )


def is_refresh_token_valid(jti: str, token_hash: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id FROM refresh_tokens
            WHERE jti = %s AND token_hash = %s
              AND revoked = FALSE AND expires_at > NOW()
            """,
            (jti, token_hash),
        ).fetchone()
        return row is not None


def revoke_refresh_token(jti: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE refresh_tokens
            SET revoked = TRUE, revoked_at = NOW()
            WHERE jti = %s
            """,
            (jti,),
        )


def revoke_all_user_tokens(user_id: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE refresh_tokens
            SET revoked = TRUE, revoked_at = NOW()
            WHERE user_id = %s::uuid AND revoked = FALSE
            """,
            (user_id,),
        )
