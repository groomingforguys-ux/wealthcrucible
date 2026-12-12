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


class WaitlistSignupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=200)
    phone: str | None = None
    interest: Literal["equity", "mutual_funds", "both"] = "both"
    utm_source: str | None = None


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

    try:
        with session_scope() as session:
            existing = session.query(CRMLead).filter(func.lower(CRMLead.email) == email).first()
            if existing:
                existing.full_name = clean_name or existing.full_name
                if phone:
                    existing.phone = phone
                existing.risk_preference = payload.interest.upper()
                note = f"Waitlist interest updated: {interest_label}"
                if payload.utm_source:
                    note += f" (utm_source={payload.utm_source})"
                existing.notes = f"{existing.notes}\n{note}" if existing.notes else note
                existing.updated_at = datetime.utcnow()
                return {
                    "status": "duplicate_updated",
                    "already_registered": True,
                    "lead_id": existing.lead_id,
                    "email": email,
                    "interest": payload.interest,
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
                lead_score=55,
                assigned_to="Advisory Desk",
                notes=f"Pre-launch waitlist ({interest_label})"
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
                "created_at": now_iso,
            }
        )
        return {
            "status": "created",
            "lead_id": lead_id,
            "email": email,
            "interest": payload.interest,
            "storage": "jsonl",
            "message": "Added to the Sikka Wealth early-access waitlist.",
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
                items.append(
                    {
                        "lead_id": r.lead_id,
                        "name": r.full_name,
                        "email": r.email,
                        "phone": r.phone,
                        "interest": (r.risk_preference or "both").lower(),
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
            items.append({**row, "storage": "jsonl"})

    return {
        "total_count": len(items),
        "recent_signups": items[:50],
    }
