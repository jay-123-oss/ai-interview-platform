"""notification service: Outbox-backed notifications and NATS dispatch."""

from __future__ import annotations

import json
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared_python.config import get_settings
from shared_python.db import check_db_health, get_conn
from shared_python.messaging import EventEnvelope, NatsBus
from shared_python.security import UserContext, get_current_user, require_owner

app = FastAPI(title="notification", version="1.0.0")


class NotificationCreate(BaseModel):
    channel: Literal["in_app", "email", "push"] = "in_app"
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "notification"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "notification", "depends": {"postgres": db_ok}}


@app.post("/v1/notifications", status_code=status.HTTP_201_CREATED)
async def create_notification(
    req: NotificationCreate,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO notifications (user_id, channel, title, body, status, metadata)
            VALUES (%s::uuid, %s, %s, %s, 'queued', %s::jsonb)
            RETURNING id::text, user_id::text, channel, title, body, status, is_read, metadata, created_at
            """,
            (current_user.user_id, req.channel, req.title, req.body, json.dumps(req.metadata)),
        ).fetchone()
    notif = dict(row)

    # Best-effort NATS outbox publish
    bus = NatsBus(get_settings().nats_url)
    if await bus.connect():
        await bus.publish_event(
            "events.notification.queued.v1",
            EventEnvelope(
                event_type="notification.queued",
                source_service="notification",
                payload={"notification_id": notif["id"], "user_id": current_user.user_id},
            ),
        )
        await bus.close()
        with get_conn() as conn:
            conn.execute(
                "UPDATE notifications SET status = 'dispatched', sent_at = NOW() WHERE id = %s::uuid",
                (notif["id"],),
            )
        notif["status"] = "dispatched"

    return {"notification": notif}


@app.get("/v1/notifications")
def list_notifications(
    unread_only: bool = False,
    limit: int = 50,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        if unread_only:
            rows = conn.execute(
                """
                SELECT id::text, channel, title, body, status, is_read, metadata, created_at
                FROM notifications WHERE user_id = %s::uuid AND is_read = FALSE
                ORDER BY created_at DESC LIMIT %s
                """,
                (current_user.user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id::text, channel, title, body, status, is_read, metadata, created_at
                FROM notifications WHERE user_id = %s::uuid
                ORDER BY created_at DESC LIMIT %s
                """,
                (current_user.user_id, limit),
            ).fetchall()
        unread_cnt = conn.execute(
            "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = %s::uuid AND is_read = FALSE",
            (current_user.user_id,),
        ).fetchone()
    return {"notifications": [dict(r) for r in rows], "unread_count": int(unread_cnt["cnt"])}


@app.post("/v1/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT user_id::text FROM notifications WHERE id = %s::uuid",
            (notification_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Notification not found")
        require_owner(row["user_id"], current_user)
        conn.execute(
            "UPDATE notifications SET is_read = TRUE WHERE id = %s::uuid",
            (notification_id,),
        )
    return {"status": "read", "notification_id": notification_id}
