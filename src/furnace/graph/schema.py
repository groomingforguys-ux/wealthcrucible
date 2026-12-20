"""
Strict Pydantic Schema for Furnace One Layer 2 Supply-Chain Graph (`src/furnace/graph/schema.py`).

ZERO FABRICATION RULE:
- Any edge marked `verification_status == "VERIFIED_FILING"` MUST carry a
  non-empty `source_doc`, `filing_date`, and verbatim `evidence_quote`.
  Otherwise Pydantic raises `ValueError`.
- Skeleton/unextracted edges must use `verification_status == "UNVERIFIED"`
  with numeric fields (`cogs_share_pct`, `inventory_lag_days`,
  `pass_through_elasticity`) left `None`.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

VerificationStatus = Literal["VERIFIED_FILING", "UNVERIFIED"]

StarterSector = Literal[
    "PAINTS_CHEMICALS",
    "BANKS_NBFC",
    "IT_SERVICES",
    "AUTOS_OMC",
    "REAL_ESTATE_REITS",
    "ENERGY_O2C",
    "PHARMA_HEALTHCARE",
    "FMCG_CONSUMER",
    "INFRA_CAPEX",
    "POWER_UTILITIES",
]


class EvidenceCitation(BaseModel):
    source_doc: str = ""
    filing_date: date | None = None
    page_or_section: str = ""
    evidence_quote: str = ""
    verification_status: VerificationStatus = "UNVERIFIED"

    @model_validator(mode="after")
    def validate_verified_evidence(self) -> "EvidenceCitation":
        if self.verification_status == "VERIFIED_FILING":
            if not self.source_doc or not self.source_doc.strip():
                raise ValueError("VERIFIED_FILING requires non-empty source_doc.")
            if self.filing_date is None:
                raise ValueError("VERIFIED_FILING requires a filing_date.")
            if not self.evidence_quote or not self.evidence_quote.strip():
                raise ValueError("VERIFIED_FILING requires a non-empty verbatim evidence_quote.")
        return self


class CostDriverEdge(BaseModel):
    input_name: str
    proxy_series: str
    direction: Literal["POSITIVE_MARGIN", "NEGATIVE_MARGIN", "MIXED"] = "MIXED"
    cogs_share_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    inventory_lag_days: int | None = Field(default=None, ge=0, le=1825)
    pass_through_elasticity: float | None = Field(default=None, ge=0.0, le=2.0)
    pass_through_or_hedge_mechanism: str | None = None
    lag_window_text: str | None = None
    applicable_fiscal_period: str | None = None
    is_historical_anecdote: bool = False
    fx_sensitivity: str | None = None
    evidence: EvidenceCitation = Field(default_factory=EvidenceCitation)

    @model_validator(mode="after")
    def forbid_unverified_numeric_fabrication(self) -> "CostDriverEdge":
        has_numeric = any(
            v is not None
            for v in (self.cogs_share_pct, self.inventory_lag_days, self.pass_through_elasticity)
        )
        if has_numeric and self.evidence.verification_status != "VERIFIED_FILING":
            raise ValueError(
                f"CostDriverEdge '{self.input_name}' cannot carry numeric COGS/lag/elasticity "
                "values unless evidence.verification_status == 'VERIFIED_FILING'."
            )
        return self


class RegimeModifier(BaseModel):
    modifier_name: str
    description: str
    evidence: EvidenceCitation = Field(default_factory=EvidenceCitation)


class SupplyChainEntity(BaseModel):
    entity_id: str  # e.g. "NSE:ASIANPAINT" or "SECTOR:PAINTS_CHEMICALS"
    display_name: str
    sector: StarterSector
    effective_from: date
    cost_drivers: list[CostDriverEdge] = Field(default_factory=list)
    regime_modifiers: list[RegimeModifier] = Field(default_factory=list)
    invalidation_trigger: str | None = None
    verification_status: VerificationStatus = "UNVERIFIED"

    @model_validator(mode="after")
    def validate_entity_verification(self) -> "SupplyChainEntity":
        if self.verification_status == "VERIFIED_FILING":
            if not self.cost_drivers and not self.regime_modifiers:
                raise ValueError(
                    f"Entity '{self.entity_id}' marked VERIFIED_FILING must include at least one "
                    "verified cost driver or regime modifier."
                )
            for edge in self.cost_drivers:
                if edge.evidence.verification_status != "VERIFIED_FILING":
                    raise ValueError(
                        f"Entity '{self.entity_id}' marked VERIFIED_FILING contains unverified "
                        f"edge '{edge.input_name}'."
                    )
        return self
