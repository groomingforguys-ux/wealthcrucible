"""Pydantic v2 domain models and strict invariants for the 3-Basket Engine."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AssetClass = Literal["EQUITY", "ETF", "REIT", "INVIT", "MF"]
ExecutionRail = Literal["DEMAT_EXCHANGE", "RTA_MF"]
PlanType = Literal["REGULAR", "DIRECT", "NA"]
BasketCategory = Literal["EQUITY", "MULTI_ASSET", "MF"]
RegulatoryMode = Literal["MFD_REGULAR", "RIA_DIRECT", "RA_MODEL"]
ClientRegulatoryMode = Literal["DISTRIBUTOR", "ADVISORY"]
RebalanceCadence = Literal["MONTHLY", "QUARTERLY", "SEMI_ANNUAL", "ANNUAL", "DRIFT_ONLY"]
RiskProfile = Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]
BasketStatus = Literal["DRAFT", "ACTIVE", "ARCHIVED"]
VersionStatus = Literal["DRAFT", "PUBLISHED"]
ProposalStatus = Literal["PENDING_APPROVAL", "APPROVED", "EXECUTED", "REJECTED"]
OrderSide = Literal["BUY", "SELL", "REDEEM", "SWITCH"]
OrderStatus = Literal["PENDING", "DRY_RUN_SUBMITTED", "SUBMITTED", "FILLED", "FAILED", "CANCELLED"]


class InstrumentMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")

    min_initial_amt: float = Field(default=0.0, ge=0.0)
    min_additional_amt: float = Field(default=0.0, ge=0.0)
    investment_multiples: float = Field(default=1.0, gt=0.0)
    exit_load_days: int = Field(default=0, ge=0)
    exit_load_bps: int = Field(default=0, ge=0)
    lot_size: int = Field(default=1, ge=1)
    ter_bps: int = Field(default=0, ge=0)
    is_growth_nav: bool = True


class InstrumentModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(min_length=1)
    isin: str = Field(min_length=10, max_length=16)
    symbol: str = Field(min_length=1, max_length=32)
    amfi_code: int | None = Field(default=None, gt=0)
    name: str = Field(min_length=1)
    asset_class: AssetClass
    execution_rail: ExecutionRail
    plan_type: PlanType
    metadata: InstrumentMetadata = Field(default_factory=InstrumentMetadata)

    @model_validator(mode="after")
    def validate_rail_and_plan(self) -> InstrumentModel:
        if self.execution_rail == "DEMAT_EXCHANGE" and self.plan_type != "NA":
            raise ValueError(f"{self.symbol}: DEMAT_EXCHANGE instruments must have plan_type='NA'")
        if self.execution_rail == "RTA_MF":
            if self.plan_type not in ("REGULAR", "DIRECT"):
                raise ValueError(f"{self.symbol}: RTA_MF instruments must be REGULAR or DIRECT")
            if self.amfi_code is None:
                raise ValueError(f"{self.symbol}: RTA_MF instruments require amfi_code")
        return self


class BasketConstituentModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str | None = None
    version_id: str | None = None
    instrument_id: str = Field(min_length=1)
    sleeve: str = Field(min_length=1)
    target_weight_bps: int = Field(gt=0, le=10000)
    min_weight_bps: int = Field(default=0, ge=0, le=10000)
    max_weight_bps: int = Field(default=10000, ge=0, le=10000)

    @model_validator(mode="after")
    def validate_bounds(self) -> BasketConstituentModel:
        if self.max_weight_bps < self.min_weight_bps:
            raise ValueError("max_weight_bps must be >= min_weight_bps")
        return self


class BasketVersionModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(min_length=1)
    basket_id: str = Field(min_length=1)
    version_number: int = Field(gt=0)
    status: VersionStatus = "DRAFT"
    rationale: str = ""
    effective_from: date
    published_at: datetime | None = None
    constituents: list[BasketConstituentModel] = Field(default_factory=list)


class BasketModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(min_length=1)
    slug: str = Field(min_length=1)
    name: str = Field(min_length=1)
    category: BasketCategory
    execution_rail: ExecutionRail
    regulatory_mode: RegulatoryMode
    rebalance_drift_bps: int = Field(default=500, gt=0, le=2500)
    rebalance_cadence: RebalanceCadence = "QUARTERLY"
    risk_profile: RiskProfile = "BALANCED"
    status: BasketStatus = "ACTIVE"
    preset_weights: dict[str, dict[str, int]] | None = None
    description: str = ""

    @model_validator(mode="after")
    def validate_rail_and_regulatory_mode(self) -> BasketModel:
        if self.execution_rail == "DEMAT_EXCHANGE" and self.regulatory_mode not in ("RA_MODEL", "RIA_DIRECT"):
            raise ValueError("DEMAT_EXCHANGE baskets must use RA_MODEL or RIA_DIRECT regulatory_mode")
        if self.execution_rail == "RTA_MF" and self.regulatory_mode not in ("MFD_REGULAR", "RIA_DIRECT"):
            raise ValueError("RTA_MF baskets must use MFD_REGULAR or RIA_DIRECT regulatory_mode")
        return self


def validate_version_publish_invariants(
    basket: BasketModel,
    constituents: list[BasketConstituentModel],
    instruments_by_id: dict[str, InstrumentModel],
) -> None:
    """Enforce exact 10,000 bps sum and rail/plan homogeneity before publishing."""
    if not constituents:
        raise ValueError(f"{basket.slug}: cannot publish a version with zero constituents")

    total_bps = sum(c.target_weight_bps for c in constituents)
    if total_bps != 10000:
        raise ValueError(
            f"{basket.slug}: target_weight_bps must sum to exactly 10000 (100%), got {total_bps}"
        )

    expected_plan: PlanType = (
        "NA"
        if basket.execution_rail == "DEMAT_EXCHANGE"
        else ("REGULAR" if basket.regulatory_mode == "MFD_REGULAR" else "DIRECT")
    )

    seen: set[str] = set()
    for c in constituents:
        if c.instrument_id in seen:
            raise ValueError(f"{basket.slug}: duplicate instrument {c.instrument_id}")
        seen.add(c.instrument_id)

        inst = instruments_by_id.get(c.instrument_id)
        if inst is None:
            raise ValueError(f"{basket.slug}: unknown instrument_id {c.instrument_id}")
        if inst.execution_rail != basket.execution_rail:
            raise ValueError(
                f"{basket.slug}: instrument {inst.symbol} has rail {inst.execution_rail}, "
                f"expected {basket.execution_rail} (never mix DEMAT_EXCHANGE and RTA_MF)"
            )
        if inst.plan_type != expected_plan:
            raise ValueError(
                f"{basket.slug}: instrument {inst.symbol} has plan_type {inst.plan_type}, "
                f"expected {expected_plan} (never mix REGULAR and DIRECT)"
            )


def validate_client_regulatory_isolation(
    client_regulatory_mode: ClientRegulatoryMode,
    basket_regulatory_mode: RegulatoryMode,
) -> None:
    """Enforce strict SEBI MFD (DISTRIBUTOR) vs RIA/RA (ADVISORY) client isolation."""
    if client_regulatory_mode == "DISTRIBUTOR" and basket_regulatory_mode != "MFD_REGULAR":
        raise ValueError(
            f"SEBI isolation error: DISTRIBUTOR client cannot subscribe to {basket_regulatory_mode} basket"
        )
    if client_regulatory_mode == "ADVISORY" and basket_regulatory_mode == "MFD_REGULAR":
        raise ValueError(
            "SEBI isolation error: ADVISORY client cannot subscribe to MFD_REGULAR basket"
        )


class MarketPriceDailyModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    instrument_id: str
    trade_date: date
    raw_close: float = Field(gt=0)
    distribution_cash: float = Field(default=0.0, ge=0.0)
    split_ratio: float = Field(default=1.0, gt=0.0)
    adjusted_tri_price: float = Field(gt=0)
    source: str = "SEED"


class ClientPortfolioModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    client_id: str
    basket_id: str
    regulatory_mode: ClientRegulatoryMode
    basket_regulatory_mode: RegulatoryMode
    risk_preset: RiskProfile = "BALANCED"
    cash_balance_inr: float = 0.0

    @model_validator(mode="after")
    def validate_isolation(self) -> ClientPortfolioModel:
        validate_client_regulatory_isolation(self.regulatory_mode, self.basket_regulatory_mode)
        return self


class ClientTaxLotModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str
    instrument_id: str
    folio_number: str | None = None
    purchase_date: date
    units: float = Field(gt=0)
    cost_basis_per_unit: float = Field(ge=0)
    remaining_units: float = Field(ge=0)


class ProposedLeg(BaseModel):
    instrument_id: str
    symbol: str
    name: str
    side: OrderSide
    execution_rail: ExecutionRail
    quantity_or_amount: float = Field(gt=0)
    estimated_value_inr: float = Field(ge=0)
    limit_price: float | None = None
    sequence_order: int = Field(ge=0)
    exit_load_inr: float = 0.0
    tax_warning: str | None = None
    reason: str = ""


class RebalanceProposalModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str
    basket_version_id: str
    current_weights: dict[str, float]
    target_weights: dict[str, float]
    estimated_exit_load: float = 0.0
    estimated_tax_impact: float = 0.0
    proposed_legs: list[ProposedLeg] = Field(default_factory=list)
    status: ProposalStatus = "PENDING_APPROVAL"
    approved_at: datetime | None = None
    approval_meta: dict[str, Any] | None = None


class ExecutionOrderModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    proposal_id: str
    idempotency_key: str
    instrument_id: str
    side: OrderSide
    quantity_or_amount: float = Field(gt=0)
    limit_price: float | None = None
    execution_rail: ExecutionRail
    sequence_order: int = Field(ge=0)
    status: OrderStatus = "PENDING"
    external_order_id: str | None = None
