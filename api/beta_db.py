"""Beta database helpers — manage beta_users, beta_audit_sessions, beta_feedback tables."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_beta_db(db_path: str) -> None:
    """Create beta tables if they don't exist."""
    conn = _connect(db_path)
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS beta_users (
                id TEXT PRIMARY KEY,
                invite_token TEXT UNIQUE NOT NULL,
                name TEXT,
                email TEXT,
                status TEXT NOT NULL DEFAULT 'invited',
                created_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT,
                feedback_given_at TEXT
            );

            CREATE TABLE IF NOT EXISTS beta_audit_sessions (
                id TEXT PRIMARY KEY,
                beta_user_id TEXT NOT NULL,
                invite_token TEXT NOT NULL,
                workflow_run_id TEXT,
                intake_json TEXT,
                audit_result_json TEXT,
                audit_markdown TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS beta_feedback (
                id TEXT PRIMARY KEY,
                beta_user_id TEXT NOT NULL,
                audit_session_id TEXT NOT NULL,
                clarity_score INTEGER,
                relevance_score INTEGER,
                too_generic INTEGER,
                would_try_bet TEXT,
                willingness_to_pay TEXT,
                most_useful_part TEXT,
                most_confusing_part TEXT,
                missing_or_wrong TEXT,
                permission_to_contact INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );
        """)
        conn.commit()
    finally:
        conn.close()


def get_beta_user(db_path: str, token: str) -> dict | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM beta_users WHERE invite_token = ?", (token,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def mark_started(db_path: str, token: str) -> None:
    """Set status=started and started_at=now (only if not already started/completed)."""
    conn = _connect(db_path)
    try:
        conn.execute(
            """UPDATE beta_users
               SET status = 'started', started_at = ?
               WHERE invite_token = ? AND status = 'invited'""",
            (_now(), token),
        )
        conn.commit()
    finally:
        conn.close()


def create_audit_session(
    db_path: str, user_id: str, token: str, intake_json: str
) -> str:
    session_id = str(uuid4())
    conn = _connect(db_path)
    try:
        conn.execute(
            """INSERT INTO beta_audit_sessions
               (id, beta_user_id, invite_token, intake_json, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (session_id, user_id, token, intake_json, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    return session_id


def complete_audit_session(
    db_path: str,
    session_id: str,
    workflow_run_id: str,
    audit_result_json: str,
    audit_markdown: str,
) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            """UPDATE beta_audit_sessions
               SET workflow_run_id = ?, audit_result_json = ?, audit_markdown = ?,
                   completed_at = ?
               WHERE id = ?""",
            (workflow_run_id, audit_result_json, audit_markdown, _now(), session_id),
        )
        conn.commit()
    finally:
        conn.close()


def mark_completed(db_path: str, token: str) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            """UPDATE beta_users
               SET status = 'completed', completed_at = ?
               WHERE invite_token = ?""",
            (_now(), token),
        )
        conn.commit()
    finally:
        conn.close()


def get_session_by_token(db_path: str, token: str) -> dict | None:
    """Return the latest completed session for this token."""
    conn = _connect(db_path)
    try:
        row = conn.execute(
            """SELECT * FROM beta_audit_sessions
               WHERE invite_token = ? AND completed_at IS NOT NULL
               ORDER BY completed_at DESC LIMIT 1""",
            (token,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def save_feedback(
    db_path: str, beta_user_id: str, session_id: str, feedback_dict: dict
) -> str:
    feedback_id = str(uuid4())
    conn = _connect(db_path)
    try:
        conn.execute(
            """INSERT INTO beta_feedback
               (id, beta_user_id, audit_session_id, clarity_score, relevance_score,
                too_generic, would_try_bet, willingness_to_pay, most_useful_part,
                most_confusing_part, missing_or_wrong, permission_to_contact, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                feedback_id,
                beta_user_id,
                session_id,
                feedback_dict.get("clarity_score"),
                feedback_dict.get("relevance_score"),
                feedback_dict.get("too_generic"),
                feedback_dict.get("would_try_bet"),
                feedback_dict.get("willingness_to_pay"),
                feedback_dict.get("most_useful_part"),
                feedback_dict.get("most_confusing_part"),
                feedback_dict.get("missing_or_wrong"),
                1 if feedback_dict.get("permission_to_contact") else 0,
                _now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return feedback_id


def mark_feedback_given(db_path: str, token: str) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            """UPDATE beta_users
               SET status = 'feedback_given', feedback_given_at = ?
               WHERE invite_token = ?""",
            (_now(), token),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_beta_users(db_path: str) -> list[dict]:
    """Return all beta users with latest session and feedback info."""
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            """SELECT
                   u.*,
                   s.id AS session_id,
                   s.workflow_run_id,
                   s.created_at AS session_created_at,
                   s.completed_at AS session_completed_at,
                   f.id AS feedback_id,
                   f.clarity_score,
                   f.relevance_score,
                   f.too_generic,
                   f.would_try_bet,
                   f.willingness_to_pay,
                   f.most_useful_part,
                   f.most_confusing_part,
                   f.missing_or_wrong,
                   f.permission_to_contact
               FROM beta_users u
               LEFT JOIN beta_audit_sessions s
                   ON s.invite_token = u.invite_token
                   AND s.completed_at = (
                       SELECT MAX(completed_at) FROM beta_audit_sessions
                       WHERE invite_token = u.invite_token
                   )
               LEFT JOIN beta_feedback f ON f.beta_user_id = u.id
               ORDER BY u.created_at DESC"""
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
