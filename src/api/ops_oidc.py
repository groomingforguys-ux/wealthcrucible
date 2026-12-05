"""Google Identity Services login and revocable ops sessions."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pydantic import BaseModel, Field
from sqlalchemy import func

from src.api.ops_auth import audit, ops_origin_allowed, ops_staff_dep
from src.config import get_settings
from src.db.models import OpsAuthSession, OpsOIDCNonce, OpsStaff
from src.db.redis import check_rate_limit
from src.db.session import session_scope

router = APIRouter(prefix="/ops/auth", tags=["ops-auth"])
SESSION_COOKIE = "ops_session"
NONCE_COOKIE = "ops_oidc_nonce"
NONCE_TTL_SECONDS = 300


class GoogleCredential(BaseModel):
    credential: str = Field(min_length=1, max_length=8192)
    nonce: str = Field(min_length=32, max_length=256)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _verify_google_credential(credential: str, client_id: str) -> dict:
    return id_token.verify_oauth2_token(credential, GoogleRequest(), audience=client_id)


@router.get("/nonce")
def issue_nonce(response: Response) -> dict[str, str]:
    settings = get_settings()
    if not settings.google_oidc_client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured.")
    nonce = secrets.token_urlsafe(32)
    now = datetime.utcnow()
    with session_scope() as session:
        session.add(
            OpsOIDCNonce(
                nonce_hash=_hash(nonce), expires_at=now + timedelta(seconds=NONCE_TTL_SECONDS)
            )
        )
        session.query(OpsOIDCNonce).filter(OpsOIDCNonce.expires_at <= now).delete(
            synchronize_session=False
        )
    response.set_cookie(
        NONCE_COOKIE,
        nonce,
        max_age=NONCE_TTL_SECONDS,
        httponly=True,
        secure=settings.ops_cookie_secure,
        samesite="strict",
        path="/ops/auth",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"nonce": nonce, "client_id": settings.google_oidc_client_id}


@router.post("/google")
def google_login(payload: GoogleCredential, request: Request, response: Response) -> dict:
    settings = get_settings()
    if not settings.google_oidc_client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured.")
    if not ops_origin_allowed(request):
        raise HTTPException(status_code=403, detail="Sign-in request origin is not allowed.")
    remote_ip = request.client.host if request.client else "unknown"
    if not check_rate_limit(
        f"ops_oidc:{_hash(remote_ip)}", max_requests=settings.ops_login_rate_limit_per_minute
    ):
        raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again shortly.")
    cookie_nonce = request.cookies.get(NONCE_COOKIE)
    if not cookie_nonce or not secrets.compare_digest(cookie_nonce, payload.nonce):
        raise HTTPException(status_code=401, detail="Google sign-in could not be verified.")
    try:
        claims = _verify_google_credential(payload.credential, settings.google_oidc_client_id)
    except Exception as exc:
        raise HTTPException(
            status_code=401, detail="Google sign-in could not be verified."
        ) from exc

    nonce = claims.get("nonce")
    email = str(claims.get("email", "")).strip().lower()
    domain = settings.ops_allowed_email_domain.strip().lower().lstrip("@")
    if (
        not nonce
        or not secrets.compare_digest(str(nonce), payload.nonce)
        or claims.get("email_verified") is not True
        or str(claims.get("hd", "")).lower() != domain
        or email.rpartition("@")[2] != domain
    ):
        raise HTTPException(
            status_code=403, detail="This Google account is not authorized for ops access."
        )

    now = datetime.utcnow()
    raw_session_token = secrets.token_urlsafe(32)
    with session_scope() as session:
        consumed = (
            session.query(OpsOIDCNonce)
            .filter(
                OpsOIDCNonce.nonce_hash == _hash(payload.nonce),
                OpsOIDCNonce.consumed_at.is_(None),
                OpsOIDCNonce.expires_at > now,
            )
            .update({OpsOIDCNonce.consumed_at: now}, synchronize_session=False)
        )
        if consumed != 1:
            raise HTTPException(status_code=401, detail="Google sign-in could not be verified.")

    with session_scope() as session:
        staff = (
            session.query(OpsStaff)
            .filter(func.lower(OpsStaff.email) == email, OpsStaff.is_active.is_(True))
            .one_or_none()
        )
        if staff is None:
            raise HTTPException(
                status_code=403, detail="This Google account is not authorized for ops access."
            )

        session.add(
            OpsAuthSession(
                staff_id=staff.staff_id,
                token_hash=_hash(raw_session_token),
                expires_at=now + timedelta(hours=settings.ops_session_ttl_hours),
            )
        )
        staff_data = {
            "staff_id": staff.staff_id,
            "name": staff.name,
            "email": staff.email,
            "role": staff.role,
        }

    audit(staff_data["staff_id"], "STAFF_LOGIN", payload={"provider": "GOOGLE"})
    response.set_cookie(
        SESSION_COOKIE,
        raw_session_token,
        max_age=settings.ops_session_ttl_hours * 3600,
        httponly=True,
        secure=settings.ops_cookie_secure,
        samesite="lax",
        path="/ops",
    )
    response.delete_cookie(
        NONCE_COOKIE,
        path="/ops/auth",
        secure=settings.ops_cookie_secure,
        httponly=True,
        samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"staff": staff_data}


@router.get("/me")
def current_ops_staff(staff: OpsStaff = Depends(ops_staff_dep)) -> dict:
    return {
        "staff_id": staff.staff_id,
        "name": staff.name,
        "email": staff.email,
        "role": staff.role,
    }


@router.post("/logout")
def logout(
    request: Request, response: Response, staff: OpsStaff = Depends(ops_staff_dep)
) -> JSONResponse:
    if not ops_origin_allowed(request):
        raise HTTPException(status_code=403, detail="Sign-out request origin is not allowed.")
    raw_token = request.cookies.get(SESSION_COOKIE, "")
    now = datetime.utcnow()
    with session_scope() as session:
        session.query(OpsAuthSession).filter(
            OpsAuthSession.staff_id == staff.staff_id,
            OpsAuthSession.token_hash == _hash(raw_token),
            OpsAuthSession.revoked_at.is_(None),
        ).update({OpsAuthSession.revoked_at: now}, synchronize_session=False)
    audit(staff.staff_id, "STAFF_LOGOUT", payload={"provider": "GOOGLE"})
    result = JSONResponse({"ok": True}, headers={"Cache-Control": "no-store"})
    result.delete_cookie(
        SESSION_COOKIE,
        path="/ops",
        secure=get_settings().ops_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return result
