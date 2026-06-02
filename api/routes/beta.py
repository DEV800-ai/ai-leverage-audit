"""Beta routes — /api/beta/..."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ai_leverage_audit.render import load_state_from_db, render_audit_markdown
from ai_leverage_audit.schemas import AuditIntake
from ai_leverage_audit.workflow import run_audit
from api.beta_db import (
    complete_audit_session,
    create_audit_session,
    get_beta_user,
    get_session_by_token,
    mark_completed,
    mark_feedback_given,
    mark_started,
    save_feedback,
)
from api.deps import DB_PATH, get_ctx
from api.routes.audit import AuditResponse

router = APIRouter(prefix="/api/beta")


# ── request/response models ────────────────────────────────────────────────

class BetaValidateResponse(BaseModel):
    valid: bool
    name: str | None = None
    status: str | None = None
    session_id: str | None = None


class BetaSessionResponse(BaseModel):
    session_id: str
    workflow_run_id: str
    audit_markdown: str
    audit_result_json: dict[str, Any]


class BetaAuditRequest(BaseModel):
    token: str
    intake: AuditIntake


class BetaAuditResponse(AuditResponse):
    session_id: str


class BetaFeedbackRequest(BaseModel):
    session_id: str
    token: str
    clarity_score: int | None = None
    relevance_score: int | None = None
    too_generic: int | None = None
    would_try_bet: str | None = None
    willingness_to_pay: str | None = None
    most_useful_part: str | None = None
    most_confusing_part: str | None = None
    missing_or_wrong: str | None = None
    permission_to_contact: bool = False


# ── endpoints ──────────────────────────────────────────────────────────────

@router.get("/validate/{token}", response_model=BetaValidateResponse)
def validate_token(token: str) -> BetaValidateResponse:
    user = get_beta_user(DB_PATH, token)
    if not user:
        return BetaValidateResponse(valid=False)

    # Find latest completed session_id if any
    session = get_session_by_token(DB_PATH, token)
    return BetaValidateResponse(
        valid=True,
        name=user.get("name"),
        status=user.get("status"),
        session_id=session["id"] if session else None,
    )


@router.get("/session/{token}", response_model=BetaSessionResponse)
def get_session(token: str) -> BetaSessionResponse:
    user = get_beta_user(DB_PATH, token)
    if not user:
        raise HTTPException(status_code=404, detail="Token not found")

    session = get_session_by_token(DB_PATH, token)
    if not session:
        raise HTTPException(status_code=404, detail="No completed session found")

    audit_result = {}
    if session.get("audit_result_json"):
        try:
            audit_result = json.loads(session["audit_result_json"])
        except (json.JSONDecodeError, TypeError):
            audit_result = {}

    return BetaSessionResponse(
        session_id=session["id"],
        workflow_run_id=session["workflow_run_id"] or "",
        audit_markdown=session.get("audit_markdown") or "",
        audit_result_json=audit_result,
    )


@router.post("/audit", response_model=BetaAuditResponse)
async def run_beta_audit(body: BetaAuditRequest) -> BetaAuditResponse:
    user = get_beta_user(DB_PATH, body.token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid beta token")

    # Idempotent: if user already has a completed session, return it
    existing = get_session_by_token(DB_PATH, body.token)
    if existing and existing.get("workflow_run_id"):
        audit_result: dict[str, Any] = {}
        if existing.get("audit_result_json"):
            try:
                audit_result = json.loads(existing["audit_result_json"])
            except (json.JSONDecodeError, TypeError):
                audit_result = {}
        return BetaAuditResponse(
            workflow_run_id=existing["workflow_run_id"],
            accepted=audit_result.get("accepted", True),
            summary=audit_result.get("summary", ""),
            markdown=existing.get("audit_markdown") or "",
            state=audit_result.get("state", {}),
            session_id=existing["id"],
        )

    mark_started(DB_PATH, body.token)
    intake_json = body.intake.model_dump_json()
    session_id = create_audit_session(
        DB_PATH, user["id"], body.token, intake_json
    )

    ctx = get_ctx()
    try:
        workflow_id, report = await run_audit(ctx, body.intake)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    state = load_state_from_db(DB_PATH, workflow_run_id=str(workflow_id))
    md = render_audit_markdown(state) if report.accepted else ""

    serialized_state = {
        k: v.model_dump() if hasattr(v, "model_dump") else v
        for k, v in state.items()
    }

    result_payload = {
        "accepted": report.accepted,
        "summary": report.summary,
        "state": serialized_state,
    }
    complete_audit_session(
        DB_PATH,
        session_id,
        str(workflow_id),
        json.dumps(result_payload),
        md,
    )
    mark_completed(DB_PATH, body.token)

    return BetaAuditResponse(
        workflow_run_id=str(workflow_id),
        accepted=report.accepted,
        summary=report.summary,
        markdown=md,
        state=serialized_state,
        session_id=session_id,
    )


@router.post("/feedback")
def submit_feedback(body: BetaFeedbackRequest) -> dict[str, bool]:
    user = get_beta_user(DB_PATH, body.token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid beta token")

    feedback_dict = body.model_dump(exclude={"token", "session_id"})
    save_feedback(DB_PATH, user["id"], body.session_id, feedback_dict)
    mark_feedback_given(DB_PATH, body.token)
    return {"ok": True}
