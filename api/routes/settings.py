"""GET/PUT /api/settings/notifications — user notification preferences."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.auth_db import get_user_settings, update_user_settings
from api.deps import DB_PATH, get_current_user

router = APIRouter(prefix="/api/settings", tags=["settings"])


class NotificationSettings(BaseModel):
    notify_day_15: bool
    notify_day_30: bool


@router.get("/notifications", response_model=NotificationSettings)
def get_notifications(user: dict = Depends(get_current_user)) -> NotificationSettings:
    row = get_user_settings(DB_PATH, user["id"])
    return NotificationSettings(
        notify_day_15=bool(row["notify_day_15"]),
        notify_day_30=bool(row["notify_day_30"]),
    )


@router.put("/notifications", response_model=NotificationSettings)
def update_notifications(
    body: NotificationSettings,
    user: dict = Depends(get_current_user),
) -> NotificationSettings:
    row = update_user_settings(
        DB_PATH,
        user["id"],
        notify_day_15=body.notify_day_15,
        notify_day_30=body.notify_day_30,
    )
    return NotificationSettings(
        notify_day_15=bool(row["notify_day_15"]),
        notify_day_30=bool(row["notify_day_30"]),
    )
