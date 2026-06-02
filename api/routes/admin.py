"""Admin routes — /api/admin/..."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.beta_db import get_all_beta_users
from api.deps import DB_PATH

router = APIRouter(prefix="/api/admin")

ADMIN_SECRET = os.environ.get("ADMIN_SECRET", "")


def _check_secret(secret: str) -> None:
    if not ADMIN_SECRET:
        raise HTTPException(status_code=503, detail="Admin not configured")
    if secret != ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")


# ── request models ─────────────────────────────────────────────────────────

class InviteRequest(BaseModel):
    secret: str
    invite_token: str
    name: str | None = None
    email: str | None = None


# ── endpoints ──────────────────────────────────────────────────────────────

@router.get("/beta")
def list_beta_users(secret: str = "") -> list[dict]:
    _check_secret(secret)
    return get_all_beta_users(DB_PATH)


@router.post("/beta/invite")
def create_invite(body: InviteRequest) -> dict:
    _check_secret(body.secret)

    import sqlite3
    conn = sqlite3.connect(DB_PATH)
    try:
        user_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """INSERT INTO beta_users (id, invite_token, name, email, status, created_at)
               VALUES (?, ?, ?, ?, 'invited', ?)""",
            (user_id, body.invite_token, body.name, body.email, now),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409, detail="invite_token already exists"
        ) from exc
    finally:
        conn.close()

    return {
        "invite_token": body.invite_token,
        "url": f"/beta/{body.invite_token}",
    }
