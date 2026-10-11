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

from fastapi import APIRouter, HTTPException, Query, UploadFile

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
def api_verify_otp(req: VerifyOtpRequest) -> dict[str, Any]:
    try:
        init_db()
        return verify_phone_otp(req.phone, req.otp)
    except Exception as exc:
        logger.error("[PIPELINE] verify-otp failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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
        if file:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                content = await file.read()
                tmp.write(content)
                cas_path = tmp.name
            return process_cas_upload(client_id, cas_path)
        return process_cas_upload(client_id, "inline_upload")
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
