"""Persist RIA suitability assessments, proposals, and audit hashes."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any

from src.crucible.suitability import SuitabilityResult
from src.db.models import (
    AdvisoryProposal,
    ClientAccount,
    ClientAuditLog,
    ClientTaxLotRow,
    FinancialPlanRow,
    HouseholdFactbaseRow,
    SuitabilityAssessment,
)
from src.db.session import session_scope
from src.personalization.models import TaxLot

logger = logging.getLogger(__name__)


PLAN_ISSUABLE_PHASES = frozenset({
    "AGREEMENT_SIGNED",
    "PORTFOLIO_SYNTHESIZED",
    "EXECUTED",
    "ACTIVE",
})


@dataclass
class StoredAssessment:
    id: int
    client_id: str
    assigned_basket: str
    risk_profile: str
    review_due_on: date
    answers: dict[str, Any]
    allocation: dict[str, Any]
    gates_applied: list[str]


@dataclass
class StoredAccount:
    client_id: str
    pipeline_phase: str
    last_basket: str | None
    last_risk_profile: str | None


def _hash_payload(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def persist_assessment(client_id: str, result: SuitabilityResult, broker: str) -> int | None:
    try:
        with session_scope() as session:
            account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if account is None:
                account = ClientAccount(client_id=client_id)
                session.add(account)
            account.broker = broker
            account.capital_band = result.capital_band.value
            account.last_risk_profile = result.risk_profile.value
            account.last_basket = result.assigned_basket
            account.updated_at = datetime.now(timezone.utc)

            row = SuitabilityAssessment(
                client_id=client_id,
                answers=result.answers,
                answers_hash=result.answers_hash,
                capacity_score=result.capacity_score,
                tolerance_score=result.tolerance_score,
                capacity_band=result.capacity_band.value,
                tolerance_band=result.tolerance_band.value,
                risk_profile=result.risk_profile.value,
                assigned_basket=result.assigned_basket,
                gates_applied=result.gates_applied,
                allocation=result.allocation,
                rationale=result.rationale,
                review_due_on=result.review_due_on,
                retention_until=result.retention_until,
            )
            session.add(row)
            session.flush()
            assessment_id = row.id
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="SUITABILITY_ASSESSED",
                payload={"assessment_id": assessment_id, "answers_hash": result.answers_hash},
                hash_signature=result.answers_hash,
            ))
            return assessment_id
    except Exception as exc:
        logger.warning("[CRUCIBLE] persist_assessment failed: %s", exc)
        return None


def persist_proposal(
    client_id: str,
    proposal_id: str,
    model_tier: str,
    payload: dict[str, Any],
    hash_signature: str,
    assessment_id: int | None,
    status: str = "PROPOSED",
) -> None:
    try:
        with session_scope() as session:
            session.add(AdvisoryProposal(
                proposal_id=proposal_id,
                client_id=client_id,
                assessment_id=assessment_id,
                model_tier=model_tier,
                status=status,
                payload=payload,
                hash_signature=hash_signature,
            ))
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="PROPOSAL_" + status,
                payload={"proposal_id": proposal_id, "model_tier": model_tier},
                hash_signature=hash_signature,
            ))
    except Exception as exc:
        logger.warning("[CRUCIBLE] persist_proposal failed: %s", exc)


def persist_tax_lots(client_id: str, lots: list[TaxLot]) -> None:
    if not lots:
        return
    try:
        with session_scope() as session:
            for lot in lots:
                existing = (
                    session.query(ClientTaxLotRow)
                    .filter_by(client_id=client_id, lot_id=lot.lot_id)
                    .one_or_none()
                )
                if existing is None:
                    session.add(ClientTaxLotRow(
                        client_id=client_id,
                        lot_id=lot.lot_id,
                        ticker=lot.ticker,
                        quantity=lot.quantity,
                        purchase_price=lot.purchase_price,
                        purchase_date=lot.purchase_date,
                        source=lot.source,
                        is_exhausted=lot.is_exhausted,
                    ))
                else:
                    existing.quantity = lot.quantity
                    existing.purchase_price = lot.purchase_price
                    existing.purchase_date = lot.purchase_date
                    existing.is_exhausted = lot.is_exhausted
        from src.crucible.valuation_engine import safe_refresh_ibor_holdings
        safe_refresh_ibor_holdings(client_id)
    except Exception as exc:
        logger.warning("[CRUCIBLE] persist_tax_lots failed: %s", exc)


def latest_assessment(client_id: str) -> StoredAssessment | None:
    try:
        with session_scope() as session:
            row = (
                session.query(SuitabilityAssessment)
                .filter_by(client_id=client_id)
                .order_by(SuitabilityAssessment.assessed_at.desc())
                .first()
            )
            if row is None:
                return None
            return StoredAssessment(
                id=row.id,
                client_id=row.client_id,
                assigned_basket=row.assigned_basket,
                risk_profile=row.risk_profile,
                review_due_on=row.review_due_on,
                answers=dict(row.answers or {}),
                allocation=dict(row.allocation or {}),
                gates_applied=list(row.gates_applied or []),
            )
    except Exception as exc:
        logger.warning("[CRUCIBLE] latest_assessment failed: %s", exc)
        return None


def load_tax_lots(client_id: str) -> list[TaxLot]:
    try:
        with session_scope() as session:
            rows = (
                session.query(ClientTaxLotRow)
                .filter_by(client_id=client_id, is_exhausted=False)
                .all()
            )
            return [
                TaxLot(
                    lot_id=r.lot_id,
                    ticker=r.ticker,
                    quantity=r.quantity,
                    purchase_price=r.purchase_price,
                    purchase_date=r.purchase_date,
                    source=r.source or "MANUAL",
                    is_exhausted=bool(r.is_exhausted),
                )
                for r in rows
            ]
    except Exception as exc:
        logger.warning("[CRUCIBLE] load_tax_lots failed: %s", exc)
        return []


def audit_event(client_id: str, event_type: str, payload: dict[str, Any]) -> str:
    signature = _hash_payload({"client_id": client_id, "event_type": event_type, **payload})
    try:
        with session_scope() as session:
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type=event_type,
                payload=payload,
                hash_signature=signature,
            ))
    except Exception as exc:
        logger.warning("[CRUCIBLE] audit_event failed: %s", exc)
    return signature


def load_account(client_id: str) -> StoredAccount | None:
    try:
        with session_scope() as session:
            row = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if row is None:
                return None
            return StoredAccount(
                client_id=row.client_id,
                pipeline_phase=row.pipeline_phase or "ANONYMOUS",
                last_basket=row.last_basket,
                last_risk_profile=row.last_risk_profile,
            )
    except Exception as exc:
        logger.warning("[CRUCIBLE] load_account failed: %s", exc)
        return None


def persist_factbase(client_id: str, payload: dict[str, Any], facts_hash: str) -> None:
    try:
        with session_scope() as session:
            row = session.query(HouseholdFactbaseRow).filter_by(client_id=client_id).one_or_none()
            if row is None:
                session.add(HouseholdFactbaseRow(
                    client_id=client_id,
                    payload=payload,
                    facts_hash=facts_hash,
                ))
            else:
                row.payload = payload
                row.facts_hash = facts_hash
                row.updated_at = datetime.now(timezone.utc)
    except Exception as exc:
        logger.warning("[CRUCIBLE] persist_factbase failed: %s", exc)


def persist_financial_plan(
    client_id: str,
    plan_id: str,
    fy: str,
    payload: dict[str, Any],
    named_keys: dict[str, Any],
    plan_hash: str,
    review_due_on: date,
    assessment_id: int | None,
) -> None:
    try:
        with session_scope() as session:
            session.add(FinancialPlanRow(
                plan_id=plan_id,
                client_id=client_id,
                assessment_id=assessment_id,
                fy=fy,
                payload=payload,
                named_keys=named_keys,
                plan_hash=plan_hash,
                review_due_on=review_due_on,
            ))
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="HOUSEHOLD_PLAN_ISSUED",
                payload={"plan_id": plan_id, "fy": fy, "facts_hash": payload.get("facts_hash")},
                hash_signature=plan_hash,
            ))
    except Exception as exc:
        logger.warning("[CRUCIBLE] persist_financial_plan failed: %s", exc)
