"""Auth routes — register, login, logout, refresh, me."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, Cookie
from pydantic import BaseModel, EmailStr

from api.auth_db import (
    create_user,
    get_user_by_email,
    revoke_all_refresh_tokens,
    store_refresh_token,
    validate_and_rotate_refresh_token,
)
from api.deps import DB_PATH
from api.jwt_utils import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

_ACCESS_COOKIE = "access_token"
_REFRESH_COOKIE = "refresh_token"
_COOKIE_OPTS: dict = {"httponly": True, "samesite": "lax", "secure": False}


def _set_auth_cookies(response: Response, user_id: str, email: str) -> str:
    """Issue access + refresh tokens, set httpOnly cookies, return refresh token."""
    access = create_access_token(user_id, email)
    refresh = generate_refresh_token()
    store_refresh_token(DB_PATH, user_id, refresh)

    response.set_cookie(_ACCESS_COOKIE, access, max_age=900, **_COOKIE_OPTS)
    response.set_cookie(
        _REFRESH_COOKIE, refresh, max_age=30 * 24 * 3600, path="/api/auth", **_COOKIE_OPTS
    )
    return refresh


class RegisterBody(BaseModel):
    email: EmailStr
    password: str


class LoginBody(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str


@router.post("/register", response_model=UserOut)
async def register(body: RegisterBody, response: Response) -> UserOut:
    if len(body.password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters.")
    if get_user_by_email(DB_PATH, body.email):
        raise HTTPException(status_code=409, detail="An account with that email already exists.")
    user = create_user(DB_PATH, body.email, hash_password(body.password))
    _set_auth_cookies(response, user["id"], user["email"])
    return UserOut(id=user["id"], email=user["email"])


@router.post("/login", response_model=UserOut)
async def login(body: LoginBody, response: Response) -> UserOut:
    user = get_user_by_email(DB_PATH, body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    _set_auth_cookies(response, user["id"], user["email"])
    return UserOut(id=user["id"], email=user["email"])


@router.post("/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie(_ACCESS_COOKIE)
    response.delete_cookie(_REFRESH_COOKIE, path="/api/auth")
    return {"ok": True}


@router.post("/refresh", response_model=UserOut)
async def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=_REFRESH_COOKIE),
) -> UserOut:
    if not refresh_token:
        raise HTTPException(status_code=401, detail="No refresh token.")
    row = validate_and_rotate_refresh_token(DB_PATH, refresh_token)
    if not row:
        raise HTTPException(status_code=401, detail="Refresh token invalid or expired.")
    _set_auth_cookies(response, row["user_id"], row["email"])
    return UserOut(id=row["user_id"], email=row["email"])


@router.delete("/logout-all")
async def logout_all(
    response: Response,
    access_token: str | None = Cookie(default=None, alias=_ACCESS_COOKIE),
) -> dict:
    from api.jwt_utils import decode_access_token
    payload = decode_access_token(access_token or "")
    if payload:
        revoke_all_refresh_tokens(DB_PATH, payload["sub"])
    response.delete_cookie(_ACCESS_COOKIE)
    response.delete_cookie(_REFRESH_COOKIE, path="/api/auth")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
async def me(
    access_token: str | None = Cookie(default=None, alias=_ACCESS_COOKIE),
) -> UserOut:
    from api.jwt_utils import decode_access_token
    payload = decode_access_token(access_token or "")
    if not payload:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return UserOut(id=payload["sub"], email=payload["email"])
