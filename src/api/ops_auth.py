"""
Ops Console Authentication & Audit Helpers
==========================================
FastAPI dependencies for the internal ops terminal (/ops/api/v1):

- ``ops_staff_dep`` resolves the "acting as" staff member. In development
  (``ops_auth_enforced`` is False) it never blocks: it just reads the
  ``X-Ops-Staff`` header if present and returns None otherwise. When auth
  is enforced (``OPS_AUTH_REQUIRED=true`` or ``APP_ENV=production``) it
  requires either a static ``Authorization: Bearer <ops_api_token>`` or an
  ``X-Ops-Staff`` header matching an active ``ops_staff.staff_id``.
- ``require_role(*roles)`` is a dependency factory for role-gated routes.
  When auth is enforced the resolved staff must be active and hold one of
  the given roles (else 403); in development it is a bypass that still
  returns the resolved staff (if any).
- ``audit(...)`` appends an immutable SHA-256-hashed row to ``ops_audit_log``.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Callable

from fastapi import Depends, Header, HTTPException

from src.config import get_settings
from src.db.models import OpsAuditLog, OpsStaff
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


def _resolve_active_staff(staff_id: str | None) -> OpsStaff | None:
    """Load an active OpsStaff row by staff_id (detached, safe to use)."""
    if not staff_id:
        return None
    with session_scope() as session:
        staff = (
            session.query(OpsStaff)
            .filter_by(staff_id=staff_id, is_active=True)
            .one_or_none()
        )
        if staff is not None:
            # Detach before the scope commits so attribute access stays safe.
            session.expunge(staff)
        return staff


def ops_staff_dep(
    authorization: str | None = Header(default=None),
    x_ops_staff: str | None = Header(default=None),
) -> OpsStaff | None:
    """
    Resolve the acting ops staff member for the current request.

    Returns the OpsStaff row or None. Never raises in development when no
    credentials are supplied (dev bypass).
    """
    settings = get_settings()
    header_staff_id = (x_ops_staff or "").strip() or None

    if not settings.ops_auth_enforced:
        # Dev bypass: attach staff if the header names a known active staff.
        return _resolve_active_staff(header_staff_id)

    bearer_ok = False
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        if not settings.ops_api_token:
            raise HTTPException(
                status_code=503,
                detail="Ops API auth is enforced but OPS_API_TOKEN is not configured.",
            )
        bearer_ok = bool(token) and token == settings.ops_api_token

    if not bearer_ok and not header_staff_id:
        raise HTTPException(
            status_code=401,
            detail=(
                "Ops API authentication required: provide "
                "'Authorization: Bearer <token>' or an 'X-Ops-Staff' header."
            ),
        )

    staff = _resolve_active_staff(header_staff_id)
    if not bearer_ok and staff is None:
        raise HTTPException(
            status_code=401,
            detail="X-Ops-Staff does not match an active ops_staff.staff_id.",
        )
    return staff


def require_role(*roles: str, detail: str | None = None) -> Callable:
    """
    Dependency factory: require the acting staff to hold one of ``roles``.

    When auth is enforced: resolved staff must be active and have a matching
    role, else 403 (with ``detail`` as the message when provided). When auth
    is not enforced (development): allow, but still return the resolved staff.
    """

    def _dep(staff: OpsStaff | None = Depends(ops_staff_dep)) -> OpsStaff | None:
        if not get_settings().ops_auth_enforced:
            return staff  # dev bypass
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
