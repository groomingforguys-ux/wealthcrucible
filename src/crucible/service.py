"""RIA personalization, tax harvest, SIP, and client rebalance orchestration."""

from __future__ import annotations

import logging
import uuid
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.crucible.catalog import model_weights_and_sectors, published_metrics
from src.crucible.persist import (
    PLAN_ISSUABLE_PHASES,
    audit_event,
    latest_assessment,
    load_account,
    load_tax_lots,
    persist_assessment,
    persist_factbase,
    persist_financial_plan,
    persist_proposal,
    persist_tax_lots,
)
from src.crucible.prices import load_covariance, load_latest_prices
from src.crucible.suitability import SuitabilityAnswers, score_suitability
from src.exceptions import SuitabilityError
from src.personalization.financial_planner import HouseholdFactbase, compose_plan
from src.personalization.models import (
    ClientConstraint,
    ClientProfile,
    ConstraintType,
    RiskProfile,
    TaxLot,
)
from src.personalization.smart_sip import allocate_smart_sip
from src.personalization.solver import PersonalizationSolver
from src.personalization.tax_harvester import TaxHarvester

logger = logging.getLogger(__name__)

BROKER_MAP = {
    "ZERODHA": "ZERODHA",
    "ANGELONE": "ANGEL_ONE",
    "ANGEL_ONE": "ANGEL_ONE",
    "DHAN": "DHAN",
    "SMALLCASE": "SMALLCASE",
    "GROWW": "ZERODHA",
    "UPSTOX": "ZERODHA",
    "ICICI": "ZERODHA",
}

RIA_DISCLAIMERS = [
    "Non-discretionary SEBI RIA advice. Crucible does not execute without your confirmation.",
    "Securities remain in your own Demat. There is no pooled PMS account.",
    "Published SHIELD / CORE / EDGE backtests are not indicative of future results.",
    "No return, CAGR, or drawdown guardrail is promised or guaranteed.",
    "Suitability must be reviewed at least annually, or sooner if your circumstances change.",
    "Capital-gains tax estimates are indicative. Confirm with your CA before harvesting.",
]


class TaxLotIn(BaseModel):
    lot_id: str
    ticker: str
    quantity: int = Field(gt=0)
    purchase_price: float = Field(gt=0)
    purchase_date: date
    source: Literal["TRADE_FILL", "CAS_IMPORT", "MANUAL"] = "MANUAL"


class PersonalizeRequest(SuitabilityAnswers):
    client_id: str | None = None
    holdings: dict[str, int] = Field(default_factory=dict)
    cash_balance: float | None = None
    tax_lots: list[TaxLotIn] = Field(default_factory=list)
    ltcg_exemption_used_ytd: float = 0.0


class TaxHarvestRequest(BaseModel):
    client_id: str
    holdings: dict[str, int] = Field(default_factory=dict)
    tax_lots: list[TaxLotIn] = Field(default_factory=list)
    ltcg_exemption_used_ytd: float = 0.0
    client_consent: bool = False


class SmartSipRequest(BaseModel):
    client_id: str
    deposit_amount_inr: float = Field(gt=0)
    holdings: dict[str, int] = Field(default_factory=dict)
    cash_balance: float = 0.0
    assigned_basket: str | None = None
    excluded_sectors: list[str] = Field(default_factory=list)
    excluded_tickers: list[str] = Field(default_factory=list)
    client_consent: bool = False


class ClientRebalanceRequest(BaseModel):
    client_id: str
    holdings: dict[str, int] = Field(default_factory=dict)
    cash_balance: float = 0.0
    tax_lots: list[TaxLotIn] = Field(default_factory=list)
    force: bool = False
    client_consent: bool = False


class HouseholdPlanRequest(BaseModel):
    client_id: str
    factbase: HouseholdFactbase
    client_consent: bool = False


def _broker(raw: str) -> Literal["DHAN", "ANGEL_ONE", "ZERODHA", "SMALLCASE"]:
    return BROKER_MAP.get(raw.upper().replace(" ", ""), "ZERODHA")  # type: ignore[return-value]


def _constraints(answers: SuitabilityAnswers, sector_map: dict[str, str]) -> list[ClientConstraint]:
    constraints: list[ClientConstraint] = []
    excluded_secs = {s.upper() for s in answers.excluded_sectors if s and s.upper() != "NONE"}
    for ticker in answers.excluded_tickers:
        constraints.append(ClientConstraint(
            constraint_type=ConstraintType.EXCLUDE_BUY,
            ticker=ticker.upper(),
            reason="Client ticker exclusion (ESOP / negative list)",
        ))
    if excluded_secs:
        from src.crucible.catalog import _sector_excluded

        for ticker, sector in sector_map.items():
            if _sector_excluded(sector, excluded_secs):
                constraints.append(ClientConstraint(
                    constraint_type=ConstraintType.EXCLUDE_BUY,
                    ticker=ticker,
                    sector=sector,
                    reason=f"Client sector exclusion ({sector})",
                ))
    return constraints


def _lots_from(raw: list[TaxLotIn]) -> list[TaxLot]:
    return [
        TaxLot(
            lot_id=lot.lot_id,
            ticker=lot.ticker.upper(),
            quantity=lot.quantity,
            purchase_price=lot.purchase_price,
            purchase_date=lot.purchase_date,
            source=lot.source,
        )
        for lot in raw
    ]


def _fee_disclosure(capital: float) -> dict[str, Any]:
    if capital < 1_500_000:
        annual = 4999.0
        tier = "RIA Starter Retainer"
    elif capital < 5_000_000:
        annual = 19999.0
        tier = "RIA Advisory Retainer"
    else:
        annual = 49999.0
        tier = "RIA Family-Office Retainer"
    return {
        "tier": tier,
        "mode": "FLAT_ANNUAL_ADVISORY_FEE",
        "annual_fee_inr": annual,
        "aum_percent": round((annual / capital) * 100.0, 4) if capital else 0.0,
        "distribution_commission": 0.0,
        "regulatory_note": (
            "SEBI Registered Investment Adviser, non-discretionary. "
            "Flat advisory fee. Zero trail commission. Direct plans only."
        ),
    }


def _proposal_dict(proposal) -> dict[str, Any]:
    return {
        "proposal_id": proposal.proposal_id,
        "client_id": proposal.client_id,
        "model_tier": proposal.model_tier,
        "model_version_id": proposal.model_version_id,
        "drift_pct": proposal.drift_pct,
        "proposed_trades": [t.model_dump() for t in proposal.proposed_trades],
        "total_sell_value": proposal.total_sell_value,
        "total_buy_value": proposal.total_buy_value,
        "total_friction_inr": proposal.total_friction_inr,
        "net_tax_impact_inr": proposal.net_tax_impact_inr,
        "residual_cash_inr": proposal.residual_cash_inr,
        "suitability_rationale": proposal.suitability_rationale,
        "broker_payload": proposal.broker_payload,
        "hash_signature": proposal.hash_signature,
        "created_at": proposal.created_at.isoformat(),
    }


def personalize_client(req: PersonalizeRequest) -> dict[str, Any]:
    if not req.client_consent:
        raise SuitabilityError(
            "Client consent is required before a SEBI RIA suitability assessment "
            "or portfolio recommendation can be issued."
        )

    client_id = req.client_id or f"WEB_{uuid.uuid4().hex[:12].upper()}"
    scored = score_suitability(req)
    assessment_id = persist_assessment(client_id, scored, req.broker)

    weights, sector_map, names = model_weights_and_sectors(
        scored.assigned_basket,
        excluded_sectors=req.excluded_sectors,
        excluded_tickers=req.excluded_tickers,
    )
    if not weights:
        raise SuitabilityError(
            "No eligible securities remain after exclusions. Relax sector or ticker exclusions."
        )

    tickers = set(weights) | {t.upper() for t in req.holdings}
    prices, price_source = load_latest_prices(sorted(tickers))
    missing = [t for t in weights if t not in prices or prices[t] <= 0]
    for t in missing:
        weights.pop(t, None)
    if not weights:
        raise SuitabilityError("No priced securities available for the assigned sleeve.")

    equity_capital = req.capital * (scored.allocation["equity_pct"] / 100.0)
    holdings = {k.upper(): int(v) for k, v in req.holdings.items() if int(v) > 0}
    holding_value = sum(qty * prices.get(t, 0.0) for t, qty in holdings.items())
    cash = (
        req.cash_balance
        if req.cash_balance is not None
        else max(0.0, equity_capital - holding_value)
    )
    portfolio_value = max(equity_capital, holding_value + cash, 1.0)

    lots = _lots_from(req.tax_lots) or load_tax_lots(client_id)
    persist_tax_lots(client_id, lots)

    client = ClientProfile(
        client_id=client_id,
        risk_profile=scored.risk_profile,
        capital_band=scored.capital_band,
        portfolio_value=portfolio_value,
        cash_balance=cash,
        holdings=holdings,
        tax_lots=lots,
        constraints=_constraints(req, sector_map),
        ltcg_exemption_used_ytd=req.ltcg_exemption_used_ytd,
        broker=_broker(req.broker),
    )

    ordered = sorted(set(weights) | set(holdings))
    ordered = [t for t in ordered if t in prices]
    sigma = load_covariance(ordered, weights)
    solver = PersonalizationSolver()
    proposal = solver.solve(
        client=client,
        model_weights=weights,
        prices=prices,
        sector_map=sector_map,
        covariance_matrix=sigma,
        model_tier=scored.assigned_basket,
        model_version_id="published-v1",
    )

    harvest = []
    tax_impact = 0.0
    if lots:
        harvest = TaxHarvester().scan_client_tax_opportunities(client, prices)
        sell_tickers = {t.ticker for t in proposal.proposed_trades if t.side == "SELL"}
        tax_impact = round(
            sum(o.estimated_tax_benefit for o in harvest if o.ticker in sell_tickers),
            2,
        )
        proposal.net_tax_impact_inr = tax_impact

    proposal.suitability_rationale = scored.rationale + " " + proposal.suitability_rationale

    alloc_inr = {
        "equity_inr": round(req.capital * scored.allocation["equity_pct"] / 100.0, 2),
        "core_inr": round(req.capital * scored.allocation["core_pct"] / 100.0, 2),
        "satellite_inr": round(req.capital * scored.allocation["satellite_pct"] / 100.0, 2),
        "debt_inr": round(req.capital * scored.allocation["debt_pct"] / 100.0, 2),
        "gold_inr": round(req.capital * scored.allocation["gold_pct"] / 100.0, 2),
    }

    holdings_out = []
    for trade in proposal.proposed_trades:
        if trade.side != "BUY":
            continue
        holdings_out.append({
            "ticker": trade.ticker,
            "name": names.get(trade.ticker, trade.ticker),
            "sector": sector_map.get(trade.ticker, "Other"),
            "shares": trade.shares,
            "cmp_inr": trade.price,
            "allocated_inr": trade.trade_value,
            "side": "BUY",
        })

    payload = _proposal_dict(proposal)
    persist_proposal(
        client_id,
        proposal.proposal_id,
        scored.assigned_basket,
        payload,
        proposal.hash_signature,
        assessment_id,
    )

    return {
        "client_id": client_id,
        "operating_framework": "SEBI_RIA_NON_DISCRETIONARY",
        "suitability": {
            "risk_profile": scored.risk_profile.value,
            "assigned_basket": scored.assigned_basket,
            "capital_band": scored.capital_band.value,
            "capacity_score": scored.capacity_score,
            "tolerance_score": scored.tolerance_score,
            "capacity_band": scored.capacity_band.value,
            "tolerance_band": scored.tolerance_band.value,
            "gates_applied": scored.gates_applied,
            "answers_hash": scored.answers_hash,
            "review_due_on": scored.review_due_on.isoformat(),
            "retention_until": scored.retention_until.isoformat(),
            "rationale": scored.rationale,
        },
        "mandate_title": scored.mandate_title,
        "mandate_desc": scored.mandate_desc,
        "allocation": {**scored.allocation, **alloc_inr},
        "price_source": price_source,
        "covariance_used": sigma is not None,
        "proposal": payload,
        "equity_buys": holdings_out,
        "harvest_opportunities": [
            {
                "ticker": o.ticker,
                "lot_id": o.lot_id,
                "harvest_type": o.harvest_type,
                "shares_to_sell": o.shares_to_sell,
                "net_economic_benefit": o.net_economic_benefit,
                "estimated_tax_benefit": o.estimated_tax_benefit,
            }
            for o in harvest
        ],
        "published_metrics": published_metrics(scored.assigned_basket),
        "fee_disclosure": _fee_disclosure(req.capital),
        "disclaimers": RIA_DISCLAIMERS,
        "execution_requires_client_confirmation": True,
    }


def tax_harvest(req: TaxHarvestRequest) -> dict[str, Any]:
    if not req.client_consent:
        raise SuitabilityError("Client consent is required before tax-harvest recommendations.")
    lots = _lots_from(req.tax_lots) or load_tax_lots(req.client_id)
    if not lots:
        return {
            "client_id": req.client_id,
            "status": "NO_LOTS",
            "opportunities": [],
            "disclaimers": RIA_DISCLAIMERS,
        }
    persist_tax_lots(req.client_id, lots)
    tickers = list({lot.ticker for lot in lots} | set(req.holdings))
    prices, price_source = load_latest_prices(tickers)
    holdings = req.holdings or {lot.ticker: lot.quantity for lot in lots}
    value = sum(qty * prices.get(t, 0.0) for t, qty in holdings.items()) or 1.0
    client = ClientProfile(
        client_id=req.client_id,
        portfolio_value=value,
        holdings=holdings,
        tax_lots=lots,
        ltcg_exemption_used_ytd=req.ltcg_exemption_used_ytd,
    )
    opps = TaxHarvester().scan_client_tax_opportunities(client, prices)
    payload = {
        "opportunities": [
            {
                "ticker": o.ticker,
                "lot_id": o.lot_id,
                "harvest_type": o.harvest_type,
                "shares_to_sell": o.shares_to_sell,
                "purchase_price": o.purchase_price,
                "current_price": o.current_price,
                "realized_gain_or_loss": o.realized_gain_or_loss,
                "estimated_tax_benefit": o.estimated_tax_benefit,
                "estimated_roundtrip_friction": o.estimated_roundtrip_friction,
                "net_economic_benefit": o.net_economic_benefit,
                "recommended_proxy_ticker": o.recommended_proxy_ticker,
            }
            for o in opps
        ]
    }
    signature = audit_event(req.client_id, "TAX_HARVEST_SCAN", payload)
    return {
        "client_id": req.client_id,
        "status": "HARVEST_CANDIDATES" if opps else "NO_ACTION",
        "price_source": price_source,
        "hash_signature": signature,
        "execution_requires_client_confirmation": True,
        "disclaimers": RIA_DISCLAIMERS,
        **payload,
    }


def smart_sip(req: SmartSipRequest) -> dict[str, Any]:
    if not req.client_consent:
        raise SuitabilityError("Client consent is required before a Smart SIP recommendation.")
    basket = req.assigned_basket
    if not basket:
        row = latest_assessment(req.client_id)
        basket = row.assigned_basket if row else "CORE"
    weights, _, names = model_weights_and_sectors(
        basket,
        excluded_sectors=req.excluded_sectors,
        excluded_tickers=req.excluded_tickers,
    )
    prices, price_source = load_latest_prices(list(weights) + list(req.holdings))
    holding_value = sum(qty * prices.get(t.upper(), 0.0) for t, qty in req.holdings.items())
    client = ClientProfile(
        client_id=req.client_id,
        portfolio_value=max(holding_value + req.cash_balance, 1.0),
        cash_balance=req.cash_balance,
        holdings={k.upper(): int(v) for k, v in req.holdings.items()},
    )
    trades = allocate_smart_sip(client, req.deposit_amount_inr, weights, prices)
    payload = {
        "assigned_basket": basket,
        "deposit_amount_inr": req.deposit_amount_inr,
        "trades": [t.model_dump() for t in trades],
        "names": names,
    }
    signature = audit_event(req.client_id, "SMART_SIP", payload)
    return {
        "client_id": req.client_id,
        "status": "SIP_BUYS_READY" if trades else "NO_ACTION",
        "price_source": price_source,
        "hash_signature": signature,
        "execution_requires_client_confirmation": True,
        "disclaimers": RIA_DISCLAIMERS,
        **payload,
    }


def rebalance_client(req: ClientRebalanceRequest) -> dict[str, Any]:
    if not req.client_consent:
        raise SuitabilityError("Client consent is required before a rebalance recommendation.")
    row = latest_assessment(req.client_id)
    if row is None:
        raise SuitabilityError(
            "No suitability assessment on file. Complete the RIA questionnaire before rebalancing."
        )
    if row.review_due_on < date.today() and not req.force:
        raise SuitabilityError(
            f"Suitability review expired on {row.review_due_on.isoformat()}. "
            "Re-score the client before issuing a new rebalance."
        )

    weights, sector_map, names = model_weights_and_sectors(
        row.assigned_basket,
        excluded_sectors=(row.answers or {}).get("excluded_sectors") or [],
        excluded_tickers=(row.answers or {}).get("excluded_tickers") or [],
    )
    holdings = {k.upper(): int(v) for k, v in req.holdings.items()}
    prices, price_source = load_latest_prices(list(weights) + list(holdings))
    holding_value = sum(qty * prices.get(t, 0.0) for t, qty in holdings.items())
    portfolio_value = max(holding_value + req.cash_balance, 1.0)
    lots = _lots_from(req.tax_lots) or load_tax_lots(req.client_id)

    client = ClientProfile(
        client_id=req.client_id,
        risk_profile=RiskProfile(row.risk_profile),
        portfolio_value=portfolio_value,
        cash_balance=req.cash_balance,
        holdings=holdings,
        tax_lots=lots,
        broker=_broker((row.answers or {}).get("broker") or "ZERODHA"),
    )
    ordered = [t for t in sorted(set(weights) | set(holdings)) if t in prices]
    sigma = load_covariance(ordered, weights)
    proposal = PersonalizationSolver().solve(
        client=client,
        model_weights=weights,
        prices=prices,
        sector_map=sector_map,
        covariance_matrix=sigma,
        model_tier=row.assigned_basket,
        model_version_id="published-v1",
    )

    status = "PROPOSED"
    if not proposal.proposed_trades or (
        proposal.drift_pct < client.drift_threshold_pct and not req.force
    ):
        status = "REVIEWED_NO_ACTION"
        proposal.suitability_rationale = (
            f"Drift {proposal.drift_pct:.1f}% is inside the {client.drift_threshold_pct:.1f}% "
            "client threshold, or no integer-share trades clear friction. No rebalance issued."
        )

    payload = _proposal_dict(proposal)
    persist_proposal(
        req.client_id,
        proposal.proposal_id,
        row.assigned_basket,
        payload,
        proposal.hash_signature,
        row.id,
        status=status,
    )
    return {
        "client_id": req.client_id,
        "status": status,
        "assigned_basket": row.assigned_basket,
        "risk_profile": row.risk_profile,
        "review_due_on": row.review_due_on.isoformat(),
        "price_source": price_source,
        "covariance_used": sigma is not None,
        "proposal": payload,
        "names": names,
        "execution_requires_client_confirmation": True,
        "disclaimers": RIA_DISCLAIMERS,
    }


def issue_financial_plan(req: HouseholdPlanRequest) -> dict[str, Any]:
    if not req.client_consent:
        raise SuitabilityError(
            "Client consent is required before a household financial plan can be issued."
        )
    assessment = latest_assessment(req.client_id)
    if assessment is None:
        raise SuitabilityError(
            "No suitability assessment on file. "
            "Complete the RIA questionnaire before a household plan."
        )
    if assessment.review_due_on < date.today():
        raise SuitabilityError(
            f"Suitability review expired on {assessment.review_due_on.isoformat()}. "
            "Re-score the client before issuing a household plan."
        )
    account = load_account(req.client_id)
    phase = account.pipeline_phase if account else "ANONYMOUS"
    if phase not in PLAN_ISSUABLE_PHASES:
        raise SuitabilityError(
            "A signed IA agreement is required before a household plan can be issued. "
            f"Current pipeline phase: {phase}."
        )

    facts = req.factbase.model_copy(update={"client_id": req.client_id})
    plan = compose_plan(
        facts,
        suitability_allocation=assessment.allocation,
        gates=assessment.gates_applied,
        issued=True,
    )
    persist_factbase(req.client_id, facts.model_dump(mode="json"), plan.facts_hash)
    persist_financial_plan(
        req.client_id,
        plan.plan_id,
        plan.fy,
        plan.model_dump(mode="json"),
        plan.named_keys,
        plan.plan_hash,
        plan.review_due_on,
        assessment.id,
    )
    return {
        "client_id": req.client_id,
        "status": "ISSUED",
        "operating_framework": "SEBI_RIA_NON_DISCRETIONARY",
        "assigned_basket": assessment.assigned_basket,
        "risk_profile": assessment.risk_profile,
        "pipeline_phase": phase,
        "plan": plan.model_dump(mode="json"),
        "verified_facts": plan.named_keys,
        "zero_math_invariant": True,
        "execution_requires_client_confirmation": True,
        "disclaimers": plan.disclaimers,
    }
