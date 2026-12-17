"""AWS Cognito RS256 JWKS authentication & client ownership helpers."""

from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass
from typing import Any

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from fastapi import Header, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class AuthenticatedClient:
    user_id: str
    email: str | None = None
    role: str = "authenticated"
    is_ops_admin: bool = False


_JWKS_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_JWKS_TTL_SECONDS = 3600


def _b64url_decode(data: str) -> bytes:
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _b64url_int(data: str) -> int:
    return int.from_bytes(_b64url_decode(data), byteorder="big")


def fetch_cognito_jwks(region: str, user_pool_id: str) -> list[dict[str, Any]]:
    """Fetch and cache AWS Cognito public JWKS keys."""
    cache_key = f"{region}:{user_pool_id}"
    cached = _JWKS_CACHE.get(cache_key)
    if cached and time.time() < cached[0]:
        return cached[1]

    url = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}/.well-known/jwks.json"
    resp = httpx.get(url, timeout=8.0)
    resp.raise_for_status()
    keys = (resp.json() or {}).get("keys") or []
    _JWKS_CACHE[cache_key] = (time.time() + _JWKS_TTL_SECONDS, keys)
    return keys


def verify_cognito_jwt(token: str) -> dict[str, Any] | None:
    """Verify an AWS Cognito RS256 JWT against Cognito's public JWKS.

    Validates signature, `iss`, `exp`, `token_use` in {'id', 'access'},
    and `aud`/`client_id` when `COGNITO_CLIENT_ID` is configured.
    """
    pool_id = (os.getenv("COGNITO_USER_POOL_ID") or "").strip()
    if not pool_id:
        return None
    region = (os.getenv("AWS_REGION") or "ap-south-1").strip()
    client_id = (os.getenv("COGNITO_CLIENT_ID") or "").strip()

    parts = token.split(".")
    if len(parts) != 3:
        return None
    header_b64, payload_b64, sig_b64 = parts

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        signature = _b64url_decode(sig_b64)
    except Exception:
        return None

    if header.get("alg") != "RS256" or not header.get("kid"):
        return None

    try:
        jwks = fetch_cognito_jwks(region, pool_id)
    except Exception:
        return None

    jwk = next((k for k in jwks if k.get("kid") == header["kid"]), None)
    if jwk is None or jwk.get("kty") != "RSA":
        return None

    try:
        pub_numbers = rsa.RSAPublicNumbers(_b64url_int(jwk["e"]), _b64url_int(jwk["n"]))
        pub_key = pub_numbers.public_key()
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        pub_key.verify(signature, signing_input, padding.PKCS1v15(), hashes.SHA256())
    except Exception:
        return None

    expected_iss = f"https://cognito-idp.{region}.amazonaws.com/{pool_id}"
    if claims.get("iss") != expected_iss:
        return None

    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or time.time() > float(exp):
        return None

    token_use = claims.get("token_use")
    if token_use not in ("id", "access"):
        return None

    if client_id:
        if token_use == "id" and claims.get("aud") != client_id:
            return None
        if token_use == "access" and claims.get("client_id") != client_id:
            return None

    if not claims.get("sub"):
        return None
    return claims


def set_pg_rls_subject(db: Session, sub: str) -> None:
    """Bind Cognito `sub` to Postgres transaction-local RLS setting."""
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        db.execute(text("SELECT set_config('app.current_user_sub', :sub, true)"), {"sub": sub})


def get_optional_client_user(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_sikka_ops_key: str | None = Header(default=None, alias="X-Sikka-Ops-Key"),
) -> AuthenticatedClient | None:
    """Return AuthenticatedClient if valid Cognito Bearer JWT or X-Sikka-Ops-Key is present, else None."""
    import hmac

    ops_key = (os.getenv("SIKKA_OPS_ADMIN_KEY") or "").strip()
    if x_sikka_ops_key and ops_key and hmac.compare_digest(x_sikka_ops_key.strip(), ops_key):
        return AuthenticatedClient(user_id="ops_admin", role="ops_admin", is_ops_admin=True)

    if not authorization or not authorization.lower().startswith("bearer "):
        return None

    token = authorization[7:].strip()
    claims = verify_cognito_jwt(token)
    if not claims:
        return None

    groups = claims.get("cognito:groups") or []
    is_admin = isinstance(groups, list) and "ops_admin" in groups
    return AuthenticatedClient(
        user_id=str(claims["sub"]),
        email=claims.get("email"),
        role="ops_admin" if is_admin else "authenticated",
        is_ops_admin=is_admin,
    )


def require_client_user(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_sikka_ops_key: str | None = Header(default=None, alias="X-Sikka-Ops-Key"),
) -> AuthenticatedClient:
    """Fail-closed dependency requiring a verified AWS Cognito Bearer JWT or valid X-Sikka-Ops-Key."""
    import hmac

    ops_key = (os.getenv("SIKKA_OPS_ADMIN_KEY") or "").strip()
    if x_sikka_ops_key is not None:
        if ops_key and hmac.compare_digest(x_sikka_ops_key.strip(), ops_key):
            return AuthenticatedClient(user_id="ops_admin", role="ops_admin", is_ops_admin=True)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid X-Sikka-Ops-Key.")

    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required (Cognito Bearer JWT or X-Sikka-Ops-Key).",
        )

    pool_id = (os.getenv("COGNITO_USER_POOL_ID") or "").strip()
    if not pool_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="COGNITO_USER_POOL_ID is not configured on the server (fail-closed).",
        )

    token = authorization[7:].strip()
    claims = verify_cognito_jwt(token)
    if not claims:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired Cognito Bearer JWT.")

    groups = claims.get("cognito:groups") or []
    is_admin = isinstance(groups, list) and "ops_admin" in groups
    return AuthenticatedClient(
        user_id=str(claims["sub"]),
        email=claims.get("email"),
        role="ops_admin" if is_admin else "authenticated",
        is_ops_admin=is_admin,
    )


def assert_client_ownership(user: AuthenticatedClient, external_user_id: str) -> None:
    """Block cross-user access with HTTP 403 unless caller is ops_admin."""
    if user.is_ops_admin:
        return
    if user.user_id != external_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: resource belongs to another client.",
        )
