"""FastAPI entry point — AI Leverage Audit API."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.auth_db import init_auth_db
from api.beta_db import init_beta_db
from api.deps import DB_PATH
from api.routes.admin import router as admin_router
from api.routes.audit import router as audit_router
from api.routes.auth import router as auth_router
from api.routes.beta import router as beta_router
from api.routes.history import router as history_router
from api.routes.settings import router as settings_router
from api.scheduler import start_scheduler, stop_scheduler

STATIC_DIR = Path(__file__).parent.parent / "web" / "out"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    init_beta_db(DB_PATH)
    init_auth_db(DB_PATH)
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="AI Leverage Audit API",
    description="Diagnose → Test → Evolve for solopreneurs and small businesses.",
    version="0.1.0",
    lifespan=lifespan,
)

# Allow Next.js dev server and production origin.
origins = [
    "http://localhost:3000",
    os.environ.get("WEB_ORIGIN", ""),
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in origins if o],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(settings_router)
app.include_router(audit_router, prefix="/api")
app.include_router(history_router, prefix="/api")
app.include_router(beta_router)
app.include_router(admin_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# SPA shell routes for dynamic pages — registered before the static mount
# so FastAPI routes /api/* first, then these catch remaining dynamic paths.
@app.get("/report/{path:path}", include_in_schema=False)
async def _report_spa(path: str = "") -> FileResponse:
    return FileResponse(STATIC_DIR / "report" / "_" / "index.html")


@app.get("/bet/{path:path}", include_in_schema=False)
async def _bet_spa(path: str = "") -> FileResponse:
    return FileResponse(STATIC_DIR / "bet" / "_" / "index.html")


@app.get("/outcome/{path:path}", include_in_schema=False)
async def _outcome_spa(path: str = "") -> FileResponse:
    return FileResponse(STATIC_DIR / "outcome" / "_" / "index.html")


@app.get("/beta/{path:path}", include_in_schema=False)
async def _beta_spa(path: str = "") -> FileResponse:
    return FileResponse(STATIC_DIR / "beta" / "_" / "index.html")


@app.get("/feedback/{path:path}", include_in_schema=False)
async def _feedback_spa(path: str = "") -> FileResponse:
    return FileResponse(STATIC_DIR / "feedback" / "_" / "index.html")


@app.get("/login", include_in_schema=False)
async def _login_spa() -> FileResponse:
    return FileResponse(STATIC_DIR / "login" / "index.html")


@app.get("/register", include_in_schema=False)
async def _register_spa() -> FileResponse:
    return FileResponse(STATIC_DIR / "register" / "index.html")


@app.get("/settings", include_in_schema=False)
async def _settings_spa() -> FileResponse:
    return FileResponse(STATIC_DIR / "settings" / "index.html")


# Serve the Next.js static export — must be last so API routes take precedence.
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
