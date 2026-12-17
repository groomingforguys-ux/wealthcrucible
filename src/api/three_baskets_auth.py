"""Fail-closed admin authentication for 3-Basket Ops & mutation endpoints (AWS Cognito + Ops Key)."""

from __future__ import annotations

import hmac
import os

from fastapi import Header, HTTPException, status

from src.api.client_auth import verify_cognito_jwt


def require_ops_admin(
    x_sikka_ops_key: str | None = Header(default=None, alias="X-Sikka-Ops-Key"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str:
    """Fail-closed dependency protecting Ops mutation endpoints.

    Validates `X-Sikka-Ops-Key` (constant-time `hmac.compare_digest` against
    `SIKKA_OPS_ADMIN_KEY`) OR a verified AWS Cognito RS256 JWT whose
    `cognito:groups` claim includes `ops_admin`.
    """
    configured_key = (os.getenv("SIKKA_OPS_ADMIN_KEY") or "").strip()

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        claims = verify_cognito_jwt(token)
        if claims:
            groups = claims.get("cognito:groups") or []
            if isinstance(groups, list) and "ops_admin" in groups:
                return f"cognito:{claims['sub']}"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or unauthorized Cognito ops_admin JWT.",
        )

    if x_sikka_ops_key is not None:
        if not configured_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="SIKKA_OPS_ADMIN_KEY is not configured on the server (fail-closed).",
            )
        if hmac.compare_digest(x_sikka_ops_key.strip(), configured_key):
            return "key:ops_admin"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid X-Sikka-Ops-Key.",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing ops admin credentials (X-Sikka-Ops-Key or Cognito ops_admin Bearer JWT required).",
    )
