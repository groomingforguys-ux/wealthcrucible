"""
FastAPI Routes for Sapt Alpha 8-Phase Institutional User Journey
================================================================
Exposes all endpoints corresponding to the 8 phases & 5 authentication gates:

Phase 1: /api/v1/pipeline/auth/request-otp, /verify-otp
Phase 2: /api/v1/pipeline/mandate/preview
Phase 3: /api/v1/pipeline/kyc/verify-pan, /depository/request-consent, /depository/verify-consent, /depository/upload-cas
Phase 4: /api/v1/pipeline/agreement/contract, /agreement/esign (with idempotency_key)
Phase 5: /api/v1/pipeline/optimization/synthesize
Phase 6: /api/v1/pipeline/broker/init-session, /broker/execute-basket (with idempotency_key, market hours)
Phase 7: /api/v1/pipeline/rebalance/drift-check/{client_id}
Phase 8: /api/v1/pipeline/compliance/audit-vault/{client_id}, /compliance/export-iaasb/{client_id}

All state is managed via Redis (sessions, OTP, AA consent, idempotency, broker tokens).
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import RedirectResponse

from src.api.auth import (
    CLIENT_COOKIE_NAME,
    has_active_subscription,
    require_client_auth,
)
from src.config import get_settings

from src.crucible.account_aggregator import process_cas_upload
from src.crucible.advisor_chat import AdvisorChatRequest, advise_conversational_turn
from src.crucible.pipeline_engine import (
    AaConsentRequest,
    AaVerifyConsentRequest,
    BrokerExecuteRequest,
    BrokerInitRequest,
    ConversationalRiskAnswers,
    OptimizeMandateRequest,
    PanKycRequest,
    RequestOtpRequest,
    SignAgreementRequest,
    VerifyOtpRequest,
    check_portfolio_drift_status,
    execute_broker_basket,
    export_bse_iaasb_package,
    generate_sebi_advisory_contract,
    get_compliance_audit_vault,
    init_broker_gateway,
    request_depository_consent,
    request_phone_otp,
    score_conversational_mandate,
    sign_sebi_advisory_contract,
    synthesize_mip_portfolio,
    verify_depository_consent,
    verify_pan_ckyc,
    verify_phone_otp,
)
from src.db.redis import get_redis_health
from src.db.session import init_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/pipeline", tags=["sapt-alpha-pipeline"])


# =============================================================================
# Phase 1: Top-of-Funnel & Account Creation (Auth 1)
# =============================================================================

@router.post("/auth/request-otp")
def api_request_otp(req: RequestOtpRequest) -> dict[str, Any]:
    try:
        return request_phone_otp(req.phone)
    except Exception as exc:
        logger.error("[PIPELINE] request-otp failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/auth/verify-otp")
def api_verify_otp(req: VerifyOtpRequest, response: Response) -> dict[str, Any]:
    try:
        init_db()
        res = verify_phone_otp(req.phone, req.otp)
        settings = get_settings()
        response.set_cookie(
            key=CLIENT_COOKIE_NAME,
            value=res["session_token"],
            httponly=True,
            secure=settings.app_env != "development",
            samesite="lax",
            max_age=settings.client_session_ttl_hours * 3600,
            path="/",
        )
        return res
    except Exception as exc:
        logger.error("[PIPELINE] verify-otp failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/auth/logout")
def api_logout(response: Response) -> dict[str, str]:
    response.delete_cookie(key=CLIENT_COOKIE_NAME, path="/")
    return {"status": "LOGGED_OUT"}


@router.get("/me")
def api_get_me(claims: dict[str, Any] = Depends(require_client_auth)) -> dict[str, Any]:
    """Authenticated client bootstrap for both /app and web landing continuity."""
    from src.crucible.prices import load_latest_prices
    from src.db.models import (
        AdvisoryProposal,
        ClientAccount,
        ClientTaxLotRow,
        CustomBlueprintSnapshot,
        RebalanceDeepLink,
    )
    from src.db.session import session_scope

    init_db()
    client_id = str(claims["sub"])
    sub = has_active_subscription(client_id)

    with session_scope() as session:
        account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
        bp = (
            session.query(CustomBlueprintSnapshot)
            .filter_by(client_id=client_id)
            .order_by(CustomBlueprintSnapshot.created_at.desc())
            .first()
        )
        lot_rows = (
            session.query(ClientTaxLotRow)
            .filter_by(client_id=client_id, is_exhausted=False)
            .all()
        )
        latest_prop = (
            session.query(AdvisoryProposal)
            .filter_by(client_id=client_id)
            .order_by(AdvisoryProposal.created_at.desc())
            .first()
        )
        links = (
            session.query(RebalanceDeepLink)
            .filter_by(client_id=client_id)
            .order_by(RebalanceDeepLink.approved_at.desc())
            .limit(10)
            .all()
        )

        # Aggregate holdings by ticker from real tax lots
        agg: dict[str, dict[str, Any]] = {}
        for row in lot_rows:
            t = row.ticker.upper()
            cur = agg.setdefault(t, {"ticker": t, "shares": 0, "cost_basis": 0.0, "lots": 0})
            cur["shares"] += int(row.quantity or 0)
            cur["cost_basis"] += float(row.quantity or 0) * float(row.purchase_price or 0.0)
            cur["lots"] += 1

        tickers = sorted(agg.keys())
        prices, price_source = load_latest_prices(tickers) if tickers else ({}, "PARQUET")
        holdings_out = []
        total_val = 0.0
        for t in tickers:
            qty = agg[t]["shares"]
            if qty <= 0:
                continue
            cmp_px = float(prices.get(t) or (agg[t]["cost_basis"] / qty))
            val = round(qty * cmp_px, 2)
            total_val += val
            holdings_out.append({
                "ticker": t,
                "shares": qty,
                "avg_buy_price": round(agg[t]["cost_basis"] / qty, 2),
                "current_price": cmp_px,
                "market_value_inr": val,
                "lots_count": agg[t]["lots"],
            })

        return {
            "client_id": client_id,
            "phone_masked": claims.get("phone", ""),
            "pipeline_phase": account.pipeline_phase if account else "AUTHENTICATED",
            "broker": account.broker if account else "ZERODHA",
            "ltcg_exemption_used_inr": float(account.ltcg_exemption_used or 0.0) if account else 0.0,
            "subscription": (
                {
                    "subscription_id": sub.subscription_id,
                    "plan_type": sub.plan_type,
                    "billing_cycle": sub.billing_cycle,
                    "status": sub.status,
                    "active_blueprint_id": sub.active_blueprint_id,
                    "current_period_end": sub.current_period_end.isoformat(),
                }
                if sub
                else None
            ),
            "latest_blueprint": (
                {
                    "blueprint_id": bp.blueprint_id,
                    "plan_type": bp.plan_type,
                    "capital_inr": bp.capital_inr,
                    "is_unlocked": bool(bp.is_unlocked or (sub is not None)),
                    "policy": bp.policy_json,
                    "sector_breakdown": bp.sector_breakdown_json,
                }
                if bp
                else None
            ),
            "holdings": holdings_out,
            "portfolio_value_inr": round(total_val, 2),
            "price_source": price_source,
            "latest_proposal": (
                {
                    "proposal_id": latest_prop.proposal_id,
                    "model_tier": latest_prop.model_tier,
                    "status": latest_prop.status,
                    "created_at": latest_prop.created_at.isoformat(),
                }
                if latest_prop
                else None
            ),
            "deep_links": [
                {
                    "link_id": l.link_id,
                    "proposal_id": l.proposal_id,
                    "gateway": l.gateway_provider,
                    "short_url": l.short_url,
                    "state": l.state,
                }
                for l in links
            ],
        }


# =============================================================================
# Phase 2: Conversational Risk Profiling & Mandate Assignment
# =============================================================================

@router.post("/mandate/preview")
def api_score_mandate(req: ConversationalRiskAnswers) -> dict[str, Any]:
    try:
        init_db()
        return score_conversational_mandate(req)
    except Exception as exc:
        logger.error("[PIPELINE] mandate preview failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/advisor/chat")
def api_advisor_chat(req: AdvisorChatRequest) -> dict[str, Any]:
    try:
        init_db()
        return advise_conversational_turn(req)
    except Exception as exc:
        logger.error("[PIPELINE] advisor chat failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# Phase 3: Statutory Central KYC & Depository Ingestion (Auth 2 & Auth 3)
# =============================================================================

@router.post("/kyc/verify-pan")
def api_verify_pan(req: PanKycRequest) -> dict[str, Any]:
    try:
        init_db()
        return verify_pan_ckyc(req)
    except Exception as exc:
        logger.error("[PIPELINE] KYC PAN verification failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/depository/request-consent")
def api_depository_request_consent(req: AaConsentRequest) -> dict[str, Any]:
    try:
        return request_depository_consent(req)
    except Exception as exc:
        logger.error("[PIPELINE] Depository consent request failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/depository/verify-consent")
def api_depository_verify_consent(req: AaVerifyConsentRequest) -> dict[str, Any]:
    try:
        init_db()
        return verify_depository_consent(req)
    except Exception as exc:
        logger.error("[PIPELINE] Depository consent verification failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/depository/upload-cas")
async def api_upload_cas(
    client_id: str = Query(...),
    file: UploadFile | None = None,
) -> dict[str, Any]:
    try:
        if not file:
            raise ValueError("Please upload a valid CDSL/NSDL/CAMS/KFintech CAS PDF file.")
        import tempfile
        from datetime import date as _date
        from src.db.models import ClientAccount, ClientTaxLotRow
        from src.db.session import session_scope

        init_db()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            content = await file.read()
            tmp.write(content)
            cas_path = tmp.name

        res = process_cas_upload(client_id, cas_path)
        with session_scope() as session:
            for idx, item in enumerate(res.get("detected_holdings") or []):
                session.add(
                    ClientTaxLotRow(
                        client_id=client_id,
                        lot_id=f"CAS_{item['isin']}_{idx}",
                        ticker=item["ticker"],
                        quantity=int(item["qty"]),
                        purchase_price=float(item["buy_price"] or 1.0),
                        purchase_date=_date.fromisoformat(item["buy_date"]),
                        source="CAS_IMPORT",
                        is_exhausted=False,
                    )
                )
            account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if account:
                account.pipeline_phase = "DEMAT_INGESTED"
        return res
    except Exception as exc:
        logger.error("[PIPELINE] CAS upload failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# Phase 4: SEBI Advisory Agreement Execution (Auth 4) — with idempotency
# =============================================================================

@router.get("/agreement/contract")
def api_get_contract(
    client_id: str = Query(...),
    mandate: str = Query(default="SAMANVAY"),
) -> dict[str, Any]:
    try:
        return generate_sebi_advisory_contract(client_id, mandate)
    except Exception as exc:
        logger.error("[PIPELINE] Agreement generation failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/agreement/esign")
def api_sign_agreement(req: SignAgreementRequest) -> dict[str, Any]:
    try:
        init_db()
        return sign_sebi_advisory_contract(req)
    except Exception as exc:
        logger.error("[PIPELINE] Agreement eSign failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# Phase 5: Quantitative MIP Optimization & Tax-Aware Synthesis
# =============================================================================

@router.post("/optimization/synthesize")
def api_optimize_portfolio(req: OptimizeMandateRequest) -> dict[str, Any]:
    try:
        init_db()
        return synthesize_mip_portfolio(req)
    except Exception as exc:
        logger.error("[PIPELINE] Portfolio optimization failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# Phase 6: Broker Gateway Authentication & 1-Tap Execution (Auth 5)
# =============================================================================

@router.post("/broker/init-session")
def api_broker_init(req: BrokerInitRequest) -> dict[str, Any]:
    try:
        init_db()
        return init_broker_gateway(req)
    except Exception as exc:
        logger.error("[PIPELINE] Broker gateway init failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/broker/execute-basket")
def api_broker_execute(req: BrokerExecuteRequest) -> dict[str, Any]:
    try:
        init_db()
        return execute_broker_basket(req)
    except Exception as exc:
        logger.error("[PIPELINE] Broker execution failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# Phase 7: Real-Time Drift Tracking & Rebalance Loop
# =============================================================================

@router.get("/rebalance/drift-check/{client_id}")
def api_drift_check(client_id: str) -> dict[str, Any]:
    try:
        return check_portfolio_drift_status(client_id)
    except Exception as exc:
        logger.error("[PIPELINE] Drift check failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# Phase 8: Immutable Compliance Logging & Regulatory Auditing
# =============================================================================

@router.get("/compliance/audit-vault/{client_id}")
def api_compliance_vault(client_id: str) -> dict[str, Any]:
    try:
        init_db()
        return get_compliance_audit_vault(client_id)
    except Exception as exc:
        logger.error("[PIPELINE] Compliance vault retrieval failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/compliance/export-iaasb/{client_id}")
def api_export_iaasb(client_id: str) -> dict[str, Any]:
    try:
        init_db()
        return export_bse_iaasb_package(client_id)
    except Exception as exc:
        logger.error("[PIPELINE] BSE IAASB export failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# =============================================================================
# System Health
# =============================================================================

@router.get("/health")
def pipeline_health() -> dict[str, Any]:
    return {
        "service": "SaptAlpha Pipeline",
        "version": "2.0.0",
        "redis": get_redis_health(),
        "pipeline_phases": [
            "ANONYMOUS", "AUTHENTICATED", "MANDATE_ASSIGNED",
            "KYC_VERIFIED", "DEMAT_INGESTED", "AGREEMENT_SIGNED",
            "PORTFOLIO_SYNTHESIZED", "EXECUTED", "ACTIVE", "SUSPENDED",
        ],
    }


# =============================================================================
# Live Multi-Broker OAuth & Demat Holdings Sync
# =============================================================================

@router.get("/broker/oauth/authorize")
def api_broker_oauth_authorize(
    request: Request,
    broker: str = Query(..., description="ZERODHA, UPSTOX, FYERS, ANGELONE, DHAN"),
    mode: str = Query(default="json"),
    claims: dict[str, Any] = Depends(require_client_auth),
):
    from src.brokers.oauth_gateway import build_authorize_url

    client_id = str(claims["sub"])
    origin = f"{request.url.scheme}://{request.url.netloc}"
    redirect_uri = f"{origin}/api/v1/pipeline/broker/oauth/callback"
    try:
        res = build_authorize_url(broker=broker, client_id=client_id, redirect_uri=redirect_uri)
        if mode == "redirect":
            return RedirectResponse(url=res["authorize_url"], status_code=302)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/broker/oauth/callback")
def api_broker_oauth_callback(request: Request):
    from src.brokers.oauth_gateway import (
        exchange_broker_code,
        save_client_broker_session,
        verify_oauth_state,
    )

    params = dict(request.query_params)
    state = params.get("state", "")
    code_or_token = (
        params.get("auth_code")
        or params.get("request_token")
        or (params.get("code") if params.get("code") not in {"200", "308"} else None)
        or params.get("token")
        or params.get("code")
        or ""
    )
    try:
        decoded = verify_oauth_state(state)
        client_id = str(decoded["sub"])
        broker = params.get("broker") or str(decoded["broker"])
        if not code_or_token:
            raise ValueError("Missing broker authorization token or code.")
        origin = f"{request.url.scheme}://{request.url.netloc}"
        redirect_uri = f"{origin}/api/v1/pipeline/broker/oauth/callback"
        token_data = exchange_broker_code(
            broker=broker,
            code_or_token=code_or_token,
            redirect_uri=redirect_uri,
            extra_params=params,
        )
        init_db()
        save_client_broker_session(
            client_id=client_id,
            broker=token_data["broker"],
            account_id=token_data["account_id"],
            access_token=token_data["access_token"],
            expires_at=token_data["expires_at"],
            metadata=token_data.get("metadata"),
        )
        return RedirectResponse(url=f"/app?broker_connected={token_data['broker']}", status_code=302)
    except Exception as exc:
        logger.warning("[BROKER-OAUTH] Callback failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/broker/status")
def api_broker_connection_status(
    broker: str | None = Query(default=None),
    claims: dict[str, Any] = Depends(require_client_auth),
) -> dict[str, Any]:
    from src.brokers.oauth_gateway import get_active_broker_credentials

    init_db()
    creds = get_active_broker_credentials(str(claims["sub"]), broker=broker)
    if not creds:
        return {"connected": False, "broker": broker}
    return {
        "connected": True,
        "broker": creds["broker"],
        "account_id": creds["account_id"],
        "expires_at": creds["expires_at"],
    }


@router.get("/broker/holdings")
def api_broker_live_holdings(
    broker: str | None = Query(default=None),
    claims: dict[str, Any] = Depends(require_client_auth),
) -> dict[str, Any]:
    from src.brokers.execution_adapter import fetch_broker_holdings
    from src.brokers.oauth_gateway import get_active_broker_credentials
    from src.db.models import IborHolding
    from src.db.session import session_scope

    init_db()
    client_id = str(claims["sub"])
    creds = get_active_broker_credentials(client_id, broker=broker)
    if not creds:
        raise HTTPException(status_code=404, detail="No active broker OAuth session found. Connect broker first.")
    try:
        holdings = fetch_broker_holdings(creds["broker"], creds)
        with session_scope() as session:
            for row in holdings:
                existing = (
                    session.query(IborHolding)
                    .filter_by(client_id=client_id, ticker=row["ticker"])
                    .one_or_none()
                )
                if existing:
                    existing.settled_qty = row["quantity"]
                    existing.avg_cost = row["avg_cost"]
                else:
                    session.add(
                        IborHolding(
                            client_id=client_id,
                            ticker=row["ticker"],
                            settled_qty=row["quantity"],
                            avg_cost=row["avg_cost"],
                        )
                    )
        return {"broker": creds["broker"], "count": len(holdings), "holdings": holdings}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
