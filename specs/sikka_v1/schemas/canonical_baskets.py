"""Pydantic v2 contract for the canonical 3-basket Sikka Wealth schema (`baskets.json`)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CanonicalBasketId = Literal["aggressive", "balanced", "conservative"]
CanonicalSleeveId = Literal[
    "core_equity",
    "small_cap_satellite",
    "ballast",
    "real_assets",
    "diversifier",
    "yield",
]
ExecutionRail = Literal["MF_AMFI", "DEMAT_EXCHANGE"]
TaxRegime = Literal[
    "EQUITY_112A",
    "NON_EQUITY_FOF_24M",
    "SPECIFIED_DEBT_50AA",
    "LISTED_INVIT_12M",
]


class _StrictBase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_assignment=True)


def _exact_sum(values: list[float]) -> Decimal:
    return sum((Decimal(str(v)) for v in values), Decimal("0"))


class CanonicalInstrument(_StrictBase):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    sleeve: CanonicalSleeveId
    amfi_code: int | None = Field(default=None, gt=0)
    nse_symbol: str | None = Field(default=None, min_length=1)
    rail: ExecutionRail
    tax_regime: TaxRegime
    inception_date: date

    @model_validator(mode="after")
    def validate_identifiers_for_rail(self) -> CanonicalInstrument:
        if self.rail == "MF_AMFI" and self.amfi_code is None:
            raise ValueError(f"{self.id}: MF_AMFI instrument requires amfi_code")
        if self.rail == "DEMAT_EXCHANGE" and not self.nse_symbol:
            raise ValueError(f"{self.id}: DEMAT_EXCHANGE instrument requires nse_symbol")
        return self


class CanonicalBasket(_StrictBase):
    id: CanonicalBasketId
    name: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    equity_target_pct: float = Field(ge=0, le=100)
    typical_holding_period_years_min: int = Field(gt=0)
    rebalance_cadence: Literal["annual", "quarterly", "monthly"]
    drift_band_pct_points: float = Field(gt=0, le=25)
    allocations: dict[str, float] = Field(min_length=9, max_length=9)

    @model_validator(mode="after")
    def validate_weights_sum_to_100(self) -> CanonicalBasket:
        if any(w <= 0 for w in self.allocations.values()):
            raise ValueError(f"{self.id}: all allocation weights must be positive")
        total = _exact_sum(list(self.allocations.values()))
        if total != Decimal("100.0"):
            raise ValueError(f"{self.id}: weights must sum strictly to 100.0%, got {total}%")
        return self


class CanonicalBasketsContract(_StrictBase):
    schema_version: Literal["sikka.baskets.canonical.v1"]
    methodology_version: str
    as_of: date
    weight_unit: Literal["percent_of_basket"]
    instruments: list[CanonicalInstrument] = Field(min_length=13, max_length=13)
    baskets: list[CanonicalBasket] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_cross_references(self) -> CanonicalBasketsContract:
        inst_ids = [inst.id for inst in self.instruments]
        if len(set(inst_ids)) != 13:
            raise ValueError("Exactly 13 unique instruments are required")
        inst_set = set(inst_ids)

        basket_ids = [b.id for b in self.baskets]
        if set(basket_ids) != {"aggressive", "balanced", "conservative"}:
            raise ValueError("Baskets must be aggressive, balanced, conservative")

        for basket in self.baskets:
            unknown = set(basket.allocations) - inst_set
            if unknown:
                raise ValueError(f"{basket.id}: references unknown instruments {sorted(unknown)}")
        return self

    def instrument_map(self) -> dict[str, CanonicalInstrument]:
        return {inst.id: inst for inst in self.instruments}

    def get_basket(self, basket_id: str) -> CanonicalBasket:
        for basket in self.baskets:
            if basket.id == basket_id:
                return basket
        raise ValueError(f"Unknown canonical basket: {basket_id}")
