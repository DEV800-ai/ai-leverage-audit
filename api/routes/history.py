"""GET /api/history — list past audit runs for the authenticated user."""

from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.auth_db import get_user_workflow_ids
from api.deps import DB_PATH, get_current_user

router = APIRouter()


class RunSummary(BaseModel):
    workflow_run_id: str
    status: str
    started_at: str
    cycle_number: int | None = None


@router.get("/history", response_model=list[RunSummary])
def list_history(user: dict = Depends(get_current_user)) -> list[RunSummary]:
    try:
        workflow_ids = get_user_workflow_ids(DB_PATH, user["id"])
        if not workflow_ids:
            return []

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        placeholders = ",".join("?" * len(workflow_ids))
        rows = conn.execute(
            f"SELECT id, status, started_at FROM workflow_run"
            f" WHERE id IN ({placeholders}) ORDER BY started_at DESC",
            workflow_ids,
        ).fetchall()

        results = []
        for row in rows:
            cycle_row = conn.execute(
                "SELECT data FROM artifact"
                " WHERE workflow_run_id = ? AND type = 'first_playbook'",
                (row["id"],),
            ).fetchone()
            cycle = None
            if cycle_row:
                try:
                    cycle = json.loads(cycle_row["data"]).get("cycle_number", 1)
                except Exception:
                    cycle = 1
            results.append(RunSummary(
                workflow_run_id=row["id"],
                status=row["status"],
                started_at=row["started_at"],
                cycle_number=cycle,
            ))

        conn.close()
        return results
    except Exception:
        return []
