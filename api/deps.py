"""Shared FastAPI dependencies — LLM provider, store, AgentContext, auth."""

from __future__ import annotations

import os

from fastapi import Cookie, HTTPException
from leverage_platform.runtime import AgentContext
from leverage_platform.storage import SQLiteStore

from ai_leverage_audit.cli import _build_provider  # reuse CLI provider builder

DB_PATH = os.environ.get("AUDIT_DB", "audit.db")
TENANT_ID = os.environ.get("AUDIT_TENANT_ID", "default")


def get_store() -> SQLiteStore:
    return SQLiteStore(DB_PATH)


def get_ctx() -> AgentContext:
    provider = _build_provider()
    if provider is None:
        raise RuntimeError(
            "LLM provider not configured. Set ANTHROPIC_API_KEY (or OPENAI_API_KEY "
            "with LLM_PROVIDER=openai) before running the audit."
        )
    store = get_store()
    return AgentContext(tenant_id=TENANT_ID, provider=provider, store=store)


def get_current_user(
    access_token: str | None = Cookie(default=None, alias="access_token"),
) -> dict:
    from api.jwt_utils import decode_access_token
    payload = decode_access_token(access_token or "")
    if not payload:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return {"id": payload["sub"], "email": payload["email"]}


def get_optional_user(
    access_token: str | None = Cookie(default=None, alias="access_token"),
) -> dict | None:
    from api.jwt_utils import decode_access_token
    payload = decode_access_token(access_token or "")
    if not payload:
        return None
    return {"id": payload["sub"], "email": payload["email"]}
