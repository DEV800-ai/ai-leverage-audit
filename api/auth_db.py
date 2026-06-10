"""Auth database — users, sessions, settings, audit linkage, notification log.

Schema is PostgreSQL-compatible: no SQLite-specific types, proper indexes,
foreign-key constraints (enabled per-connection via PRAGMA for SQLite).
Swapping to Postgres is a connection-string change in deps.py.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ── Schema ────────────────────────────────────────────────────────────────

_DDL = """
CREATE TABLE IF NOT EXISTS users (
    id          TEXT PRIMARY KEY,
    email       TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT UNIQUE NOT NULL,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    revoked_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user_id  ON refresh_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash     ON refresh_tokens(token_hash);

CREATE TABLE IF NOT EXISTS user_settings (
    user_id         TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    notify_day_15   INTEGER NOT NULL DEFAULT 1,
    notify_day_30   INTEGER NOT NULL DEFAULT 1,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_audits (
    id               TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    workflow_run_id  TEXT NOT NULL,
    created_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_user_audits_user_id         ON user_audits(user_id);
CREATE INDEX IF NOT EXISTS idx_user_audits_workflow_run_id ON user_audits(workflow_run_id);

CREATE TABLE IF NOT EXISTS notification_log (
    id                TEXT PRIMARY KEY,
    user_id           TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    workflow_run_id   TEXT NOT NULL,
    notification_type TEXT NOT NULL,
    sent_at           TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notif_log_lookup
    ON notification_log(user_id, workflow_run_id, notification_type);
"""


def init_auth_db(db_path: str) -> None:
    conn = _connect(db_path)
    try:
        conn.executescript(_DDL)
        conn.commit()
    finally:
        conn.close()


# ── User helpers ──────────────────────────────────────────────────────────

def create_user(db_path: str, email: str, password_hash: str) -> dict:
    user_id = str(uuid4())
    now = _now()
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO users (id, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (user_id, email.lower().strip(), password_hash, now),
        )
        # Create default settings row alongside the user.
        conn.execute(
            "INSERT INTO user_settings (user_id, notify_day_15, notify_day_30, updated_at)"
            " VALUES (?, 1, 1, ?)",
            (user_id, now),
        )
        conn.commit()
        return {"id": user_id, "email": email.lower().strip(), "created_at": now}
    finally:
        conn.close()


def get_user_by_email(db_path: str, email: str) -> dict | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.lower().strip(),)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_user_by_id(db_path: str, user_id: str) -> dict | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ── Refresh token helpers ─────────────────────────────────────────────────

def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def store_refresh_token(db_path: str, user_id: str, token: str, ttl_days: int = 30) -> None:
    now = datetime.now(timezone.utc)
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO refresh_tokens (id, user_id, token_hash, created_at, expires_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                str(uuid4()),
                user_id,
                _hash_token(token),
                now.isoformat(),
                (now + timedelta(days=ttl_days)).isoformat(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def validate_and_rotate_refresh_token(
    db_path: str, token: str
) -> dict | None:
    """Validate a refresh token, revoke it, and return the user row (or None)."""
    token_hash = _hash_token(token)
    now = datetime.now(timezone.utc)
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT rt.*, u.email FROM refresh_tokens rt"
            " JOIN users u ON u.id = rt.user_id"
            " WHERE rt.token_hash = ? AND rt.revoked_at IS NULL",
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_at"]) < now:
            return None
        # Revoke this token — caller will issue a new one.
        conn.execute(
            "UPDATE refresh_tokens SET revoked_at = ? WHERE token_hash = ?",
            (now.isoformat(), token_hash),
        )
        conn.commit()
        return dict(row)
    finally:
        conn.close()


def revoke_all_refresh_tokens(db_path: str, user_id: str) -> None:
    now = _now()
    conn = _connect(db_path)
    try:
        conn.execute(
            "UPDATE refresh_tokens SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
            (now, user_id),
        )
        conn.commit()
    finally:
        conn.close()


# ── Notification settings ─────────────────────────────────────────────────

def get_user_settings(db_path: str, user_id: str) -> dict:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM user_settings WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row:
            return dict(row)
        # Upsert default if missing (defensive).
        now = _now()
        conn.execute(
            "INSERT OR IGNORE INTO user_settings (user_id, notify_day_15, notify_day_30, updated_at)"
            " VALUES (?, 1, 1, ?)",
            (user_id, now),
        )
        conn.commit()
        return {"user_id": user_id, "notify_day_15": 1, "notify_day_30": 1, "updated_at": now}
    finally:
        conn.close()


def update_user_settings(
    db_path: str, user_id: str, notify_day_15: bool, notify_day_30: bool
) -> dict:
    now = _now()
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO user_settings (user_id, notify_day_15, notify_day_30, updated_at)"
            " VALUES (?, ?, ?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET"
            "   notify_day_15 = excluded.notify_day_15,"
            "   notify_day_30 = excluded.notify_day_30,"
            "   updated_at    = excluded.updated_at",
            (user_id, int(notify_day_15), int(notify_day_30), now),
        )
        conn.commit()
        return {
            "user_id": user_id,
            "notify_day_15": notify_day_15,
            "notify_day_30": notify_day_30,
            "updated_at": now,
        }
    finally:
        conn.close()


# ── User audits ───────────────────────────────────────────────────────────

def link_audit_to_user(db_path: str, user_id: str, workflow_run_id: str) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO user_audits (id, user_id, workflow_run_id, created_at)"
            " VALUES (?, ?, ?, ?)",
            (str(uuid4()), user_id, workflow_run_id, _now()),
        )
        conn.commit()
    finally:
        conn.close()


def get_user_workflow_ids(db_path: str, user_id: str) -> list[str]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT workflow_run_id FROM user_audits WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        return [r["workflow_run_id"] for r in rows]
    finally:
        conn.close()


def get_user_id_for_workflow(db_path: str, workflow_run_id: str) -> str | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT user_id FROM user_audits WHERE workflow_run_id = ?",
            (workflow_run_id,),
        ).fetchone()
        return row["user_id"] if row else None
    finally:
        conn.close()


# ── Notification log ──────────────────────────────────────────────────────

def notification_already_sent(
    db_path: str, user_id: str, workflow_run_id: str, notification_type: str
) -> bool:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT 1 FROM notification_log"
            " WHERE user_id = ? AND workflow_run_id = ? AND notification_type = ?",
            (user_id, workflow_run_id, notification_type),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def record_notification_sent(
    db_path: str, user_id: str, workflow_run_id: str, notification_type: str
) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO notification_log (id, user_id, workflow_run_id, notification_type, sent_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (str(uuid4()), user_id, workflow_run_id, notification_type, _now()),
        )
        conn.commit()
    finally:
        conn.close()


def get_audits_due_for_notification(
    db_path: str, days: int, notification_type: str
) -> list[dict]:
    """Return user+audit rows where the audit is exactly `days` old (±1 day window)
    and the notification hasn't been sent yet."""
    now = datetime.now(timezone.utc)
    window_start = (now - timedelta(days=days + 1)).isoformat()
    window_end = (now - timedelta(days=days - 1)).isoformat()
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT ua.user_id, ua.workflow_run_id, u.email, us.notify_day_15, us.notify_day_30
            FROM user_audits ua
            JOIN users u ON u.id = ua.user_id
            LEFT JOIN user_settings us ON us.user_id = ua.user_id
            WHERE ua.created_at BETWEEN ? AND ?
              AND NOT EXISTS (
                  SELECT 1 FROM notification_log nl
                  WHERE nl.user_id = ua.user_id
                    AND nl.workflow_run_id = ua.workflow_run_id
                    AND nl.notification_type = ?
              )
            """,
            (window_start, window_end, notification_type),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
