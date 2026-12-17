"""Pydantic v2 domain models for the Personalized Portfolio Pipeline."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.three_baskets.models import ClientRegulatoryMode, ExecutionRail, RiskProfile

HoldingSource = Literal["CAS_MF", "DEMAT_BROKER", "MANUAL_JSON"]
SuitabilityStatus = Literal["SUITABLE", "OVERRIDE_LOGGED", "BLOCKED"]
TransitionAction = Literal["KEEP_AND_MAP", "SELL_NOW", "STAGED_EXIT", "BUY_NOW", "STAGED_BUY"]
TransitionPlanStatus = Literal["DRAFT", "ACTIVE", "COMPLETED"]
TransitionLegStatus = Literal["PENDING", "PROPOSED", "EXECUTED"]


class HouseholdContext(BaseModel):
    model_config = ConfigDict(extra="allow")

    physical_real_estate_inr: float = Field(default=0.0, ge=0.0)
    employer_tickers: list[str] = Field(default_factory=list)
    employer_stock_inr: float = Field(default=0.0, ge=0.0)
    existing_sgb_gold_inr: float = Field(default=0.0, ge=0.0)
    liquid_cash_fd_inr: float = Field(default=0.0, ge=0.0)


class ClientProfileModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    external_user_id: str
    full_name: str
    pan_hash: str
    regulatory_mode: ClientRegulatoryMode
    kyc_verified: bool = False
    mitc_accepted_at: datetime | None = None
    agreement_signed_at: datetime | None = None
    cefcom_mandate_ref: str | None = None
    household_context: HouseholdContext = Field(default_factory=HouseholdContext)

    @model_validator(mode="after")
    def validate_sebi_cefcom(self) -> ClientProfileModel:
        if self.regulatory_mode == "DISTRIBUTOR" and self.cefcom_mandate_ref is not None:
            raise ValueError("DISTRIBUTOR client cannot carry a cefcom_mandate_ref")
        return self


class RiskQuestionnaireAnswers(BaseModel):
    horizon_years: int = Field(ge=1, le=50)
    max_drawdown_tolerance_pct: int = Field(ge=5, le=60)
    liquidity_need_12m_pct: int = Field(default=10, ge=0, le=100)
    income_stability: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    leverage_or_emi_pct: int = Field(default=15, ge=0, le=90)
    equity_experience_years: int = Field(default=3, ge=0, le=40)


class RiskAssessmentModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    client_id: str
    answers_json: RiskQuestionnaireAnswers
    risk_score: int = Field(ge=1, le=100)
    risk_tier: RiskProfile
    goal_horizon_years: int = Field(gt=0)
    ips_json: dict[str, Any]
    assessed_at: datetime
    expires_at: datetime


class ExternalHoldingLot(BaseModel):
    isin: str = Field(min_length=6, max_length=16)
    symbol: str | None = None
    name: str
    asset_class: Literal["EQUITY", "ETF", "REIT", "INVIT", "MF", "DEBT", "GOLD"] = "MF"
    plan_type: Literal["REGULAR", "DIRECT", "NA"] = "NA"
    sector: str | None = None
    folio_or_dp: str = "DEFAULT"
    purchase_date: date
    units: float = Field(gt=0)
    cost_basis_per_unit: float = Field(ge=0)
    current_price: float = Field(gt=0)
    current_value: float = Field(ge=0)
    ter_bps: int = Field(default=0, ge=0)
    exit_load_days: int = Field(default=365, ge=0)
    exit_load_bps: int = Field(default=100, ge=0)


class ClientPortfolioConstraintsModel(BaseModel):
    capital_inr: float = Field(gt=0)
    monthly_sip_inr: float = Field(default=0.0, ge=0.0)
    excluded_isins: list[str] = Field(default_factory=list)
    excluded_sectors: list[str] = Field(default_factory=list)
    do_not_sell_isins: list[str] = Field(default_factory=list)
    max_single_weight_bps: int = Field(default=1200, ge=500, le=10000)
    annual_ltcg_tax_budget_inr: float = Field(default=125000.0, ge=0.0)
    custom_sleeve_bounds: dict[str, dict[str, int]] = Field(default_factory=dict)
    glide_path_target_date: date | None = None
    allow_suitability_override: bool = False
    override_acknowledgement: dict[str, Any] | None = None


class PersonalizedTargetWeight(BaseModel):
    instrument_id: str
    isin: str
    symbol: str
    name: str
    sleeve: str
    execution_rail: ExecutionRail
    base_weight_bps: int = Field(ge=0, le=10000)
    target_weight_bps: int = Field(gt=0, le=10000)
    delta_bps: int
    locked_do_not_sell: bool = False


class ClientTargetAllocationModel(BaseModel):
    id: str
    client_id: str
    basket_version_id: str
    target_weights_json: list[PersonalizedTargetWeight]
    tracking_error_bps: int = Field(ge=0)
    suitability_status: SuitabilityStatus
    solver_notes: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    @model_validator(mode="after")
    def validate_sum_and_rail(self) -> ClientTargetAllocationModel:
        total = sum(w.target_weight_bps for w in self.target_weights_json)
        if total != 10000:
            raise ValueError(f"target_weights_json must sum to 10000 bps, got {total}")
        rails = {w.execution_rail for w in self.target_weights_json}
        if len(rails) > 1:
            raise ValueError(f"Cannot mix execution rails in target allocation: {rails}")
        return self


class ScheduledTransitionLegModel(BaseModel):
    id: str
    isin: str
    symbol: str | None = None
    name: str
    action: TransitionAction
    scheduled_date: date
    units_or_amount: float = Field(ge=0)
    estimated_value_inr: float = Field(ge=0)
    reason: str
    estimated_gain_inr: float = 0.0
    estimated_exit_load_inr: float = 0.0
    status: TransitionLegStatus = "PENDING"


class TransitionPlanModel(BaseModel):
    id: str
    client_id: str
    target_allocation_id: str
    estimated_exit_load_inr: float = 0.0
    estimated_stcg_inr: float = 0.0
    estimated_ltcg_inr: float = 0.0
    tax_saved_vs_immediate_inr: float = 0.0
    exit_load_saved_inr: float = 0.0
    status: TransitionPlanStatus = "DRAFT"
    legs: list[ScheduledTransitionLegModel] = Field(default_factory=list)
