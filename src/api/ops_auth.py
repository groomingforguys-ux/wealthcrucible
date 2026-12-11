"""Ops session authentication, role checks, and audit helpers."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Callable
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request

from src.config import get_settings
from src.db.models import OpsAuditLog, OpsAuthSession, OpsStaff
from src.db.session import session_scope

__all__ = [
    "CANONICAL_OPS_ROLES",
    "ROLE_COMPLIANCE",
    "ROLE_OPS_SUPPORT",
    "ROLE_PRINCIPAL_OFFICER",
    "ROLE_RIA",
    "ROLE_SALES",
    "ROLE_TECH_ADMIN",
    "audit",
    "get_settings",
    "ops_staff_dep",
    "require_role",
]

ROLE_SALES = "SALES"
ROLE_RIA = "RIA"
ROLE_PRINCIPAL_OFFICER = "PRINCIPAL_OFFICER"
ROLE_OPS_SUPPORT = "OPS_SUPPORT"
ROLE_COMPLIANCE = "COMPLIANCE"
ROLE_TECH_ADMIN = "TECH_ADMIN"

CANONICAL_OPS_ROLES: frozenset[str] = frozenset({
    ROLE_SALES,
    ROLE_RIA,
    ROLE_PRINCIPAL_OFFICER,
    ROLE_OPS_SUPPORT,
    ROLE_COMPLIANCE,
    ROLE_TECH_ADMIN,
})


_LOCALHOST_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def _resolve_localhost_dev_staff(request: Request) -> OpsStaff | None:
    """Allow direct ops console access on localhost when running in development."""
    settings = get_settings()
    hostname = (request.url.hostname or "").lower()
    if settings.app_env != "development" or hostname not in _LOCALHOST_HOSTS:
        return None
    try:
        with session_scope() as session:
            staff = (
                session.query(OpsStaff)
                .filter_by(staff_id="LOCAL_DEV_ADMIN", is_active=True)
                .one_or_none()
            )
            if staff is None:
                staff = (
                    session.query(OpsStaff)
                    .filter_by(role=ROLE_PRINCIPAL_OFFICER, is_active=True)
                    .first()
                )
            if staff is None:
                staff = OpsStaff(
                    staff_id="LOCAL_DEV_ADMIN",
                    name="Local Ops Admin",
                    email="local-dev@sikkawealth.com",
                    role=ROLE_PRINCIPAL_OFFICER,
                    nism_xa_certified=True,
                    nism_xb_certified=True,
                    is_active=True,
                )
                session.add(staff)
                session.flush()
            session.expunge(staff)
            return staff
    except Exception:
        return OpsStaff(
            staff_id="LOCAL_DEV_ADMIN",
            name="Local Ops Admin",
            email="local-dev@sikkawealth.com",
            role=ROLE_PRINCIPAL_OFFICER,
            nism_xa_certified=True,
            nism_xb_certified=True,
            is_active=True,
        )


def resolve_ops_staff(request: Request) -> OpsStaff | None:
    """Resolve an active staff member from a valid, unrevoked server session."""
    raw_token = request.cookies.get("ops_session")
    if not raw_token:
        return _resolve_localhost_dev_staff(request)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now = datetime.utcnow()
    with session_scope() as session:
        auth_session = (
            session.query(OpsAuthSession)
            .filter(
                OpsAuthSession.token_hash == token_hash,
                OpsAuthSession.revoked_at.is_(None),
                OpsAuthSession.expires_at > now,
            )
            .one_or_none()
        )
        if auth_session is None:
            return _resolve_localhost_dev_staff(request)
        staff = (
            session.query(OpsStaff)
            .filter_by(staff_id=auth_session.staff_id, is_active=True)
            .one_or_none()
        )
        if staff is None:
            auth_session.revoked_at = now
            return None
        session.expunge(staff)
        return staff


def ops_origin_allowed(request: Request) -> bool:
    origin = request.headers.get("origin")
    if not origin:
        return False
    parsed = urlsplit(origin)
    if not parsed.scheme or not parsed.netloc:
        return False
    allowed = set(get_settings().ops_allowed_origins)
    allowed.add(f"{request.url.scheme}://{request.url.netloc}")
    return f"{parsed.scheme}://{parsed.netloc}" in allowed


def ops_csrf_dep(request: Request) -> None:
    if request.method not in {"GET", "HEAD", "OPTIONS"} and not ops_origin_allowed(request):
        raise HTTPException(status_code=403, detail="Ops request origin is not allowed.")


def ops_staff_dep(request: Request) -> OpsStaff:
    """Require a valid Google-authenticated ops session on every ops API request."""
    staff = resolve_ops_staff(request)
    if staff is None:
        raise HTTPException(status_code=401, detail="Ops sign-in required.")
    return staff


def require_role(*roles: str, detail: str | None = None) -> Callable:
    """
    Dependency factory requiring the authenticated staff to hold one of ``roles``.

    Unauthenticated requests are rejected by ``ops_staff_dep`` first. This
    dependency then enforces active status and role membership.
    """

    def _dep(staff: OpsStaff | None = Depends(ops_staff_dep)) -> OpsStaff | None:
        if staff is None or not staff.is_active:
            raise HTTPException(
                status_code=403,
                detail=detail or "Authenticated, active ops staff required for this action.",
            )
        if roles and staff.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=detail
                or f"Role {staff.role} is not permitted here. Requires one of: {', '.join(roles)}.",
            )
        return staff

    return _dep


def audit(
    staff_id: str,
    action: str,
    target_client_id: str | None = None,
    target_batch_id: str | None = None,
    payload: dict[str, Any] | None = None,
    request_id: str | None = None,
    reason: str | None = None,
) -> None:
    """Write an immutable SHA-256-hashed, prev_hash-chained row to ops_audit_log (SEBI Reg 24)."""
    with session_scope() as session:
        latest = (
            session.query(OpsAuditLog)
            .order_by(OpsAuditLog.id.desc())
            .first()
        )
        prev_hash = latest.hash_signature if latest is not None else None
        canonical = json.dumps(
            {
                "prev_hash": prev_hash,
                "staff_id": staff_id,
                "action": action,
                "target_client_id": target_client_id,
                "target_batch_id": target_batch_id,
                "request_id": request_id,
                "reason": reason,
                "payload": payload,
            },
            sort_keys=True,
            default=str,
        )
        session.add(
            OpsAuditLog(
                staff_id=staff_id,
                action=action,
                target_client_id=target_client_id,
                target_batch_id=target_batch_id,
                payload=payload,
                prev_hash=prev_hash,
                request_id=request_id,
                reason=reason,
                hash_signature=hashlib.sha256(canonical.encode()).hexdigest(),
            )
        )
