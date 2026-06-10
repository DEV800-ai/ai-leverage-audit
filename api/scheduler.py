"""APScheduler — daily bet reminder notifications.

Runs inside the FastAPI process. At scale, replace with Celery + Redis by
swapping this module; the auth_db query and email template calls are unchanged.
"""

from __future__ import annotations

import logging
import os

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from api.auth_db import (
    get_audits_due_for_notification,
    notification_already_sent,
    record_notification_sent,
)
from api.deps import DB_PATH
from api.email import build_email_provider
from api.email.templates import bet_reminder_html, bet_reminder_text

log = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


async def _send_reminders(days: int, notification_type: str) -> None:
    base_url = os.environ.get("WEB_ORIGIN", "http://localhost:3000")
    try:
        provider = build_email_provider()
    except Exception as exc:
        log.warning("Email provider not configured — skipping reminders: %s", exc)
        return

    rows = get_audits_due_for_notification(DB_PATH, days, notification_type)
    for row in rows:
        # Double-check the per-type preference flag.
        flag = "notify_day_15" if days == 15 else "notify_day_30"
        if not row.get(flag, 1):
            continue
        if notification_already_sent(DB_PATH, row["user_id"], row["workflow_run_id"], notification_type):
            continue

        bet_title = _get_bet_title(row["workflow_run_id"])
        try:
            await provider.send(
                to=row["email"],
                subject=f"Day {days} check-in: {bet_title}",
                html=bet_reminder_html(bet_title, days, row["workflow_run_id"], base_url),
                text=bet_reminder_text(bet_title, days, row["workflow_run_id"], base_url),
            )
            record_notification_sent(
                DB_PATH, row["user_id"], row["workflow_run_id"], notification_type
            )
            log.info("Sent %s reminder to %s", notification_type, row["email"])
        except Exception as exc:
            log.error("Failed to send %s reminder to %s: %s", notification_type, row["email"], exc)


def _get_bet_title(workflow_run_id: str) -> str:
    import json
    import sqlite3
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT data FROM artifact WHERE workflow_run_id = ? AND type = 'thirty_day_bet'",
            (workflow_run_id,),
        ).fetchone()
        conn.close()
        if row:
            return json.loads(row["data"]).get("title", "your 30-day bet")
    except Exception:
        pass
    return "your 30-day bet"


async def _daily_job() -> None:
    log.info("Running daily notification job")
    await _send_reminders(15, "day_15")
    await _send_reminders(30, "day_30")


def start_scheduler() -> AsyncIOScheduler:
    global _scheduler
    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(_daily_job, "cron", hour=9, minute=0, timezone="UTC")
    _scheduler.start()
    log.info("Notification scheduler started")
    return _scheduler


def stop_scheduler() -> None:
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
