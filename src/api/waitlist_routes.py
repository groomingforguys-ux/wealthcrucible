"""Pre-launch Waitlist Ingestion & Ops Waitlist Read Endpoints."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func

from src.api.crm_validation import normalize_crm_email, normalize_indian_mobile
from src.api.ops_auth import ops_staff_dep
from src.db.models import CRMLead, OpsStaff
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["waitlist"])

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WAITLIST_JSONL_PATH = PROJECT_ROOT / "data" / "waitlist" / "signups.jsonl"


import os
import urllib.error
import urllib.parse
import urllib.request

LeadTier = Literal["priority_xray", "feeder_xray", "general"]


class WaitlistSignupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=200)
    phone: str | None = None
    interest: Literal["equity", "mutual_funds", "both"] = "both"
    utm_source: str | None = None
    lead_tier: LeadTier = "general"
    xray_total_inr: float | None = Field(default=None, ge=0)
    xray_regular_mf_inr: float | None = Field(default=None, ge=0)
    xray_annual_drag_inr: float | None = Field(default=None, ge=0)


class GoogleWaitlistRequest(BaseModel):
    credential: str = Field(min_length=20, max_length=8192)
    interest: Literal["equity", "mutual_funds", "both"] = "both"
    utm_source: str | None = None
    lead_tier: LeadTier = "general"
    xray_total_inr: float | None = Field(default=None, ge=0)
    xray_regular_mf_inr: float | None = Field(default=None, ge=0)
    xray_annual_drag_inr: float | None = Field(default=None, ge=0)


def _format_xray_note(
    lead_tier: LeadTier,
    xray_total_inr: float | None,
    xray_regular_mf_inr: float | None,
    xray_annual_drag_inr: float | None,
) -> str:
    """Format aggregate-only X-Ray metadata for CRMLead.notes (no PII/PDF/schemes)."""
    parts: list[str] = [f"lead_tier={lead_tier}"]
    if xray_total_inr is not None:
        parts.append(f"xray_total_inr={round(xray_total_inr)}")
    if xray_regular_mf_inr is not None:
        parts.append(f"xray_regular_mf_inr={round(xray_regular_mf_inr)}")
    if xray_annual_drag_inr is not None:
        parts.append(f"xray_annual_drag_inr={round(xray_annual_drag_inr)}")
    return " | ".join(parts)


def _lead_score_for_tier(lead_tier: LeadTier, base_score: int) -> int:
    if lead_tier == "priority_xray":
        return max(base_score, 95)
    if lead_tier == "feeder_xray":
        return max(base_score, 75)
    return base_score


def _extract_xray_meta_from_notes(notes: str | None) -> dict[str, Any]:
    """Extract aggregate-only lead_tier & xray numbers from CRMLead.notes if present."""
    meta: dict[str, Any] = {
        "lead_tier": "general",
        "xray_total_inr": None,
        "xray_regular_mf_inr": None,
        "xray_annual_drag_inr": None,
    }
    if not notes:
        return meta
    for token in notes.replace("\n", " | ").split("|"):
        part = token.strip()
        if part.startswith("lead_tier="):
            val = part.split("=", 1)[1].strip()
            if val in {"priority_xray", "feeder_xray", "general"}:
                meta["lead_tier"] = val
        elif part.startswith("xray_total_inr="):
            try:
                meta["xray_total_inr"] = float(part.split("=", 1)[1].strip())
            except ValueError:
                pass
        elif part.startswith("xray_regular_mf_inr="):
            try:
                meta["xray_regular_mf_inr"] = float(part.split("=", 1)[1].strip())
            except ValueError:
                pass
        elif part.startswith("xray_annual_drag_inr="):
            try:
                meta["xray_annual_drag_inr"] = float(part.split("=", 1)[1].strip())
            except ValueError:
                pass
    return meta


def _verify_google_id_token(id_token: str) -> dict[str, Any]:
    """Verify a Google Identity Services ID token via Google's tokeninfo endpoint."""
    url = (
        "https://oauth2.googleapis.com/tokeninfo?id_token="
        + urllib.parse.quote(id_token, safe="")
    )
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise HTTPException(
            status_code=401,
            detail="Google sign-in token could not be verified. Please try again.",
        ) from exc
    except Exception as exc:
        logger.warning("[WAITLIST] Google tokeninfo request failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Unable to reach Google verification service right now. Please try again.",
        ) from exc

    expected_aud = (
        os.getenv("GOOGLE_CLIENT_ID")
        or os.getenv("NEXT_PUBLIC_GOOGLE_CLIENT_ID")
        or ""
    ).strip()
    if expected_aud and data.get("aud") != expected_aud:
        raise HTTPException(
            status_code=401,
            detail="Google sign-in token audience mismatch.",
        )

    email_verified = str(data.get("email_verified", "")).lower() in {"true", "1"}
    if not email_verified or not data.get("email"):
        raise HTTPException(
            status_code=400,
            detail="A verified Google email address is required.",
        )
    return data


def _append_jsonl(record: dict[str, Any]) -> None:
    WAITLIST_JSONL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with WAITLIST_JSONL_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _read_jsonl() -> list[dict[str, Any]]:
    if not WAITLIST_JSONL_PATH.exists():
        return []
    rows: list[dict[str, Any]] = []
    with WAITLIST_JSONL_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


@router.post("/waitlist")
def submit_waitlist_signup(payload: WaitlistSignupRequest, request: Request) -> dict[str, Any]:
    """Capture pre-launch waitlist signups into Postgres with JSONL fallback."""
    try:
        email = normalize_crm_email(payload.email)
        phone = normalize_indian_mobile(payload.phone) if payload.phone else None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    clean_name = payload.name.strip()
    now_iso = datetime.utcnow().isoformat()
    lead_id = f"WL-{uuid.uuid4().hex[:10].upper()}"
    interest_label = {
        "equity": "Direct Equity",
        "mutual_funds": "Direct Mutual Funds",
        "both": "Direct Equity & Mutual Funds",
    }[payload.interest]

    xray_note = _format_xray_note(
        payload.lead_tier,
        payload.xray_total_inr,
        payload.xray_regular_mf_inr,
        payload.xray_annual_drag_inr,
    )
    lead_score = _lead_score_for_tier(payload.lead_tier, 55)

    try:
        with session_scope() as session:
            existing = session.query(CRMLead).filter(func.lower(CRMLead.email) == email).first()
            if existing:
                existing.full_name = clean_name or existing.full_name
                if phone:
                    existing.phone = phone
                existing.risk_preference = payload.interest.upper()
                note = f"Waitlist interest updated: {interest_label} | {xray_note}"
                if payload.utm_source:
                    note += f" | utm_source={payload.utm_source}"
                existing.notes = f"{existing.notes}\n{note}" if existing.notes else note
                existing.lead_score = max(int(existing.lead_score or 0), lead_score)
                existing.updated_at = datetime.utcnow()
                return {
                    "status": "duplicate_updated",
                    "already_registered": True,
                    "lead_id": existing.lead_id,
                    "email": email,
                    "interest": payload.interest,
                    "lead_tier": payload.lead_tier,
                    "storage": "postgres",
                    "message": "You are already on the early-access waitlist. Preferences updated.",
                }

            lead = CRMLead(
                lead_id=lead_id,
                full_name=clean_name,
                email=email,
                phone=phone,
                city="India",
                risk_preference=payload.interest.upper(),
                pipeline_stage="WAITLIST",
                lead_score=lead_score,
                assigned_to="Advisory Desk",
                notes=f"Pre-launch waitlist ({interest_label}) | {xray_note}"
                + (f" | utm_source={payload.utm_source}" if payload.utm_source else ""),
                call_logs=[],
                source="WAITLIST_WEB",
                contact_consent=True,
                contact_consent_at=datetime.utcnow(),
            )
            session.add(lead)
        return {
            "status": "created",
            "lead_id": lead_id,
            "email": email,
            "interest": payload.interest,
            "lead_tier": payload.lead_tier,
            "storage": "postgres",
            "message": "Added to the Sikka Wealth early-access waitlist.",
        }
    except Exception as exc:
        logger.warning("[WAITLIST] Postgres unavailable, falling back to JSONL: %s", exc)
        existing_rows = _read_jsonl()
        for row in existing_rows:
            if str(row.get("email") or "").lower() == email:
                return {
                    "status": "duplicate_updated",
                    "already_registered": True,
                    "lead_id": row.get("lead_id", lead_id),
                    "email": email,
                    "interest": payload.interest,
                    "lead_tier": row.get("lead_tier", payload.lead_tier),
                    "storage": "jsonl",
                    "message": "You are already on the early-access waitlist.",
                }
        _append_jsonl(
            {
                "lead_id": lead_id,
                "name": clean_name,
                "email": email,
                "phone": phone,
                "interest": payload.interest,
                "utm_source": payload.utm_source,
                "lead_tier": payload.lead_tier,
                "xray_total_inr": payload.xray_total_inr,
                "xray_regular_mf_inr": payload.xray_regular_mf_inr,
                "xray_annual_drag_inr": payload.xray_annual_drag_inr,
                "lead_score": lead_score,
                "created_at": now_iso,
            }
        )
        return {
            "status": "created",
            "lead_id": lead_id,
            "email": email,
            "interest": payload.interest,
            "lead_tier": payload.lead_tier,
            "storage": "jsonl",
            "message": "Added to the Sikka Wealth early-access waitlist.",
        }


@router.post("/waitlist/google")
def submit_google_waitlist_signup(
    payload: GoogleWaitlistRequest,
) -> dict[str, Any]:
    """Verify a Google ID token and create/update a WAITLIST lead directly in Ops CRM."""
    claims = _verify_google_id_token(payload.credential)
    try:
        email = normalize_crm_email(str(claims.get("email") or ""))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not email:
        raise HTTPException(status_code=422, detail="A valid Google email address is required.")

    clean_name = (
        str(claims.get("name") or "").strip()
        or str(claims.get("given_name") or "").strip()
        or email.split("@")[0]
    )
    google_sub = str(claims.get("sub") or "").strip()
    now_iso = datetime.utcnow().isoformat()
    lead_id = f"WLG-{uuid.uuid4().hex[:10].upper()}"
    utm_suffix = f" | utm_source={payload.utm_source}" if payload.utm_source else ""
    xray_note = _format_xray_note(
        payload.lead_tier,
        payload.xray_total_inr,
        payload.xray_regular_mf_inr,
        payload.xray_annual_drag_inr,
    )
    lead_score = _lead_score_for_tier(payload.lead_tier, 70)

    try:
        with session_scope() as session:
            existing = session.query(CRMLead).filter(func.lower(CRMLead.email) == email).first()
            if existing:
                if clean_name and not existing.full_name:
                    existing.full_name = clean_name
                note = f"Google invitation confirmed ({now_iso}) | {xray_note}{utm_suffix}"
                existing.notes = f"{existing.notes}\n{note}" if existing.notes else note
                existing.lead_score = max(int(existing.lead_score or 0), lead_score)
                existing.updated_at = datetime.utcnow()
                return {
                    "status": "duplicate_updated",
                    "already_registered": True,
                    "lead_id": existing.lead_id,
                    "name": existing.full_name or clean_name,
                    "email": email,
                    "lead_tier": payload.lead_tier,
                    "source": existing.source or "WAITLIST_GOOGLE",
                    "storage": "postgres",
                    "message": "Your invitation request is already confirmed.",
                }

            lead = CRMLead(
                lead_id=lead_id,
                full_name=clean_name,
                email=email,
                phone=None,
                city="India",
                risk_preference=payload.interest.upper(),
                pipeline_stage="WAITLIST",
                lead_score=lead_score,
                assigned_to="Advisory Desk",
                notes=f"1-click Google invitation request (sub={google_sub[:12]}) | {xray_note}{utm_suffix}",
                call_logs=[],
                source="WAITLIST_GOOGLE",
                contact_consent=True,
                contact_consent_at=datetime.utcnow(),
            )
            session.add(lead)
        return {
            "status": "created",
            "already_registered": False,
            "lead_id": lead_id,
            "name": clean_name,
            "email": email,
            "lead_tier": payload.lead_tier,
            "source": "WAITLIST_GOOGLE",
            "storage": "postgres",
            "message": "Invitation requested with Google. Our team will reach out soon.",
        }
    except Exception as exc:
        logger.warning("[WAITLIST] Postgres unavailable for Google invite, falling back to JSONL: %s", exc)
        existing_rows = _read_jsonl()
        for row in existing_rows:
            if str(row.get("email") or "").lower() == email:
                return {
                    "status": "duplicate_updated",
                    "already_registered": True,
                    "lead_id": row.get("lead_id", lead_id),
                    "name": row.get("name") or clean_name,
                    "email": email,
                    "lead_tier": row.get("lead_tier", payload.lead_tier),
                    "source": row.get("source") or "WAITLIST_GOOGLE",
                    "storage": "jsonl",
                    "message": "Your invitation request is already confirmed.",
                }
        _append_jsonl(
            {
                "lead_id": lead_id,
                "name": clean_name,
                "email": email,
                "phone": None,
                "interest": payload.interest,
                "source": "WAITLIST_GOOGLE",
                "utm_source": payload.utm_source,
                "lead_tier": payload.lead_tier,
                "xray_total_inr": payload.xray_total_inr,
                "xray_regular_mf_inr": payload.xray_regular_mf_inr,
                "xray_annual_drag_inr": payload.xray_annual_drag_inr,
                "lead_score": lead_score,
                "created_at": now_iso,
            }
        )
        return {
            "status": "created",
            "already_registered": False,
            "lead_id": lead_id,
            "name": clean_name,
            "email": email,
            "lead_tier": payload.lead_tier,
            "source": "WAITLIST_GOOGLE",
            "storage": "jsonl",
            "message": "Invitation requested with Google. Our team will reach out soon.",
        }


@router.get("/ops/waitlist")
def get_ops_waitlist_signups(
    _staff: OpsStaff = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """Ops-protected endpoint returning total count and recent waitlist signups."""
    items: list[dict[str, Any]] = []
    seen_emails: set[str] = set()

    try:
        with session_scope() as session:
            rows = (
                session.query(CRMLead)
                .filter(CRMLead.pipeline_stage == "WAITLIST")
                .order_by(CRMLead.created_at.desc())
                .limit(100)
                .all()
            )
            for r in rows:
                em = (r.email or "").lower()
                if em:
                    seen_emails.add(em)
                xray_meta = _extract_xray_meta_from_notes(r.notes)
                items.append(
                    {
                        "lead_id": r.lead_id,
                        "name": r.full_name,
                        "email": r.email,
                        "phone": r.phone,
                        "interest": (r.risk_preference or "both").lower(),
                        "source": r.source or "WAITLIST_WEB",
                        "lead_score": r.lead_score,
                        "lead_tier": xray_meta["lead_tier"],
                        "xray_total_inr": xray_meta["xray_total_inr"],
                        "xray_regular_mf_inr": xray_meta["xray_regular_mf_inr"],
                        "xray_annual_drag_inr": xray_meta["xray_annual_drag_inr"],
                        "created_at": r.created_at.isoformat() if r.created_at else None,
                        "storage": "postgres",
                    }
                )
    except Exception as exc:
        logger.warning("[WAITLIST] Ops DB read failed, reading JSONL fallback: %s", exc)

    for row in reversed(_read_jsonl()):
        em = str(row.get("email") or "").lower()
        if em and em not in seen_emails:
            seen_emails.add(em)
            items.append({**row, "source": row.get("source") or "WAITLIST_WEB", "storage": "jsonl"})

    return {
        "total_count": len(items),
        "recent_signups": items[:50],
    }
