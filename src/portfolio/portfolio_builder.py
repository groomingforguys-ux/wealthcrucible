"""
Portfolio Builder Module (Canonical Sikka V1)
=============================================
Deterministic Mutual Fund portfolio construction driven by
`specs/sikka_v1/baskets_v1.json` (the 13-fund, 6-sleeve methodology).

Maps risk appetite + horizon to base basket (CONSERVATIVE / BALANCED / AGGRESSIVE),
enforces single-rail BSE StAR MF execution (`mf_only=True` redistributes
`demat_exchange` lines such as Raajmarg InvIT into `ballast`), and outputs
exact sleeve weights, rupee amounts, and SIP splits.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from src.sikka_v1.canonical import load_baskets_v1


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic Request / Response Models
# ──────────────────────────────────────────────────────────────────────────────

class PortfolioBuildRequest(BaseModel):
    """User profile input for portfolio construction."""

    goal: str = Field(..., description="Investment goal label (e.g., 'retirement', 'wealth_creation')")
    horizon_years: int = Field(..., ge=1, le=40, description="Investment horizon in years")
    risk_appetite: Literal["conservative", "moderate", "aggressive"] = Field(
        ..., description="Risk appetite category"
    )
    lump_sum: float = Field(..., ge=0, description="One-time lump sum capital in INR")
    monthly_sip: float = Field(..., ge=0, description="Monthly SIP amount in INR")
    mf_only: bool = Field(
        default=True,
        description="Exclude demat_exchange instruments (e.g. InvIT) and redistribute into ballast.",
    )

    @field_validator("goal")
    @classmethod
    def _goal_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("goal cannot be empty")
        return v.strip().lower()


class SleeveAllocation(BaseModel):
    """Individual sleeve allocation."""

    sleeve: str
    target_weight_pct: float
    lump_sum_inr: float
    monthly_sip_inr: float
    execution_rail: str = "bse_star_mf"


class PortfolioBuildResponse(BaseModel):
    """Complete portfolio build output."""

    base_basket: Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]
    horizon_adjustment: str
    equity_pct: float
    look_through_equity_pct: float | None = None
    debt_pct: float
    gold_pct: float
    total_capital_inr: float
    total_monthly_sip_inr: float
    sleeves: list[SleeveAllocation]
    rail_adjustments: list[str] = Field(default_factory=list)
    disclaimer: str


# ──────────────────────────────────────────────────────────────────────────────
# Canonical Data Loaders (Single Source of Truth: specs/sikka_v1/baskets_v1.json)
# ──────────────────────────────────────────────────────────────────────────────

def _load_canonical_baskets() -> dict[str, dict[str, Any]]:
    """Derive asset-class & sleeve structure directly from `baskets_v1.json`."""
    contract = load_baskets_v1()
    fund_by_id = {f.id: f for f in contract.funds}
    out: dict[str, dict[str, Any]] = {}

    for basket in contract.baskets:
        key = basket.id.upper()
        sleeves = {
            "core_equity": float(basket.sleeve_mix_pct.core_equity),
            "small_cap_satellite": float(basket.sleeve_mix_pct.small_cap_satellite),
            "ballast": float(basket.sleeve_mix_pct.ballast),
            "real_assets": float(basket.sleeve_mix_pct.real_assets),
            "diversifier": float(basket.sleeve_mix_pct.diversifier),
            "yield": float(basket.sleeve_mix_pct.yield_),
        }
        equity = round(
            sleeves["core_equity"] + sleeves["small_cap_satellite"] + 0.4 * sleeves["real_assets"],
            2,
        )
        gold = round(sleeves["diversifier"], 2)
        debt = round(max(0.0, 100.0 - equity - gold), 2)

        # Map each sleeve to its active funds and execution rails
        sleeve_rails: dict[str, str] = {}
        for fid, wt in basket.fund_weights.items():
            if wt <= 0:
                continue
            f = fund_by_id.get(fid)
            if f:
                # If any fund in sleeve requires demat_exchange, mark sleeve accordingly
                if f.execution_rail == "demat_exchange":
                    sleeve_rails[f.sleeve] = "demat_exchange"
                else:
                    sleeve_rails.setdefault(f.sleeve, "bse_star_mf")

        out[key] = {
            "equity_target_pct": float(basket.equity_target_pct),
            "look_through_equity_pct": float(basket.look_through_equity_pct),
            "equity": equity,
            "debt": debt,
            "gold": gold,
            "sleeves": sleeves,
            "sleeve_rails": sleeve_rails,
            "fund_weights": {k: float(v) for k, v in basket.fund_weights.items()},
        }
    return out


CANONICAL_BASKETS: dict[str, dict[str, Any]] = _load_canonical_baskets()

BASE_BASKETS: dict[str, dict[str, float]] = {
    k: {"equity": v["equity"], "debt": v["debt"], "gold": v["gold"]}
    for k, v in CANONICAL_BASKETS.items()
}


def map_risk_to_base_basket(risk_appetite: str) -> Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]:
    """Map risk appetite string to base basket."""
    mapping: dict[str, Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]] = {
        "conservative": "CONSERVATIVE",
        "moderate": "BALANCED",
        "aggressive": "AGGRESSIVE",
    }
    return mapping[risk_appetite.lower()]


def apply_horizon_adjustment(
    base_basket: Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"],
    horizon_years: int,
) -> tuple[dict[str, float], str]:
    """
    Adjust equity/debt tilt based on investment horizon.
    Returns (adjusted_weights, adjustment_description).
    """
    weights = BASE_BASKETS[base_basket].copy()
    adjustment_notes: list[str] = []

    if horizon_years <= 3:
        equity_reduction = min(15.0, weights["equity"] * 0.3)
        weights["equity"] -= equity_reduction
        weights["debt"] += equity_reduction
        adjustment_notes.append(f"Short horizon ({horizon_years}Y): equity reduced by {equity_reduction:.0f}%")
    elif horizon_years <= 7:
        if base_basket in ("BALANCED", "AGGRESSIVE"):
            equity_boost = min(5.0, weights["debt"] * 0.1)
            weights["equity"] += equity_boost
            weights["debt"] -= equity_boost
            adjustment_notes.append(f"Medium horizon ({horizon_years}Y): equity boosted by {equity_boost:.0f}%")
    else:
        if base_basket == "CONSERVATIVE":
            equity_boost = min(10.0, weights["debt"] * 0.15)
            weights["equity"] += equity_boost
            weights["debt"] -= equity_boost
            adjustment_notes.append(f"Long horizon ({horizon_years}Y): conservative equity boosted by {equity_boost:.0f}%")

    total = weights["equity"] + weights["debt"] + weights["gold"]
    weights = {k: round(v / total * 100, 2) for k, v in weights.items()}

    desc = "; ".join(adjustment_notes) if adjustment_notes else "No horizon adjustment applied"
    return weights, desc


def compute_sleeve_weights(
    equity_pct: float,
    debt_pct: float,
    gold_pct: float,
    *,
    base_basket: Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"] = "BALANCED",
    mf_only: bool = True,
) -> tuple[dict[str, float], list[str], dict[str, str]]:
    """
    Compute canonical 6-sleeve weights from `baskets_v1.json` scaled to the
    horizon-adjusted asset-class targets, enforcing single-rail MF execution
    when `mf_only=True`.
    """
    spec = CANONICAL_BASKETS[base_basket]
    raw_sleeves: dict[str, float] = dict(spec["sleeves"])
    sleeve_rails: dict[str, str] = dict(spec["sleeve_rails"])
    rail_adjustments: list[str] = []

    if mf_only:
        redistributed = 0.0
        for s_name, s_wt in list(raw_sleeves.items()):
            if s_wt > 0 and sleeve_rails.get(s_name) == "demat_exchange":
                redistributed += s_wt
                raw_sleeves[s_name] = 0.0
                rail_adjustments.append(
                    f"Excluded '{s_name}' ({s_wt:.1f}%, rail=demat_exchange) under mf_only=True; "
                    f"redistributed +{s_wt:.1f}% into 'ballast'."
                )
        if redistributed > 0:
            raw_sleeves["ballast"] = round(raw_sleeves.get("ballast", 0.0) + redistributed, 4)
            sleeve_rails["ballast"] = "bse_star_mf"

    # Scale equity sleeves vs non-equity sleeves to match adjusted equity/debt/gold
    base_eq_sleeves = raw_sleeves["core_equity"] + raw_sleeves["small_cap_satellite"]
    base_non_eq = (
        raw_sleeves["ballast"] + raw_sleeves["real_assets"] + raw_sleeves["yield"]
    )
    # Real assets contribute ~40% look-through equity; scale core + small_cap to target equity_pct
    target_direct_eq = max(0.0, equity_pct - 0.4 * raw_sleeves["real_assets"])
    target_non_eq = max(0.0, 100.0 - target_direct_eq - gold_pct)

    out: dict[str, float] = {}
    if base_eq_sleeves > 0:
        out["core_equity"] = round(target_direct_eq * (raw_sleeves["core_equity"] / base_eq_sleeves), 2)
        out["small_cap_satellite"] = round(
            target_direct_eq * (raw_sleeves["small_cap_satellite"] / base_eq_sleeves), 2
        )
    else:
        out["core_equity"] = 0.0
        out["small_cap_satellite"] = 0.0

    if base_non_eq > 0:
        out["ballast"] = round(target_non_eq * (raw_sleeves["ballast"] / base_non_eq), 2)
        out["real_assets"] = round(target_non_eq * (raw_sleeves["real_assets"] / base_non_eq), 2)
        out["yield"] = round(target_non_eq * (raw_sleeves["yield"] / base_non_eq), 2)
    else:
        out["ballast"] = round(target_non_eq, 2)
        out["real_assets"] = 0.0
        out["yield"] = 0.0

    out["diversifier"] = round(gold_pct, 2)

    # Filter zero sleeves and normalize to 100.00%
    active = {k: v for k, v in out.items() if v > 0}
    total = sum(active.values())
    if total > 0:
        active = {k: round(v / total * 100.0, 2) for k, v in active.items()}
        # Fix rounding residual on largest sleeve
        residual = round(100.0 - sum(active.values()), 2)
        if residual != 0 and active:
            top_k = max(active, key=lambda k: active[k])
            active[top_k] = round(active[top_k] + residual, 2)

    return active, rail_adjustments, sleeve_rails


def build_portfolio(request: PortfolioBuildRequest) -> PortfolioBuildResponse:
    """
    Main entry point: build canonical Mutual Fund portfolio from user profile.
    Deterministic, driven by `specs/sikka_v1/baskets_v1.json`.
    """
    base_basket = map_risk_to_base_basket(request.risk_appetite)
    adjusted_weights, horizon_adj_desc = apply_horizon_adjustment(base_basket, request.horizon_years)

    equity_pct = adjusted_weights["equity"]
    debt_pct = adjusted_weights["debt"]
    gold_pct = adjusted_weights["gold"]

    sleeve_weights, rail_adjustments, sleeve_rails = compute_sleeve_weights(
        equity_pct,
        debt_pct,
        gold_pct,
        base_basket=base_basket,
        mf_only=request.mf_only,
    )

    look_through_eq = round(
        sleeve_weights.get("core_equity", 0.0)
        + sleeve_weights.get("small_cap_satellite", 0.0)
        + 0.4 * sleeve_weights.get("real_assets", 0.0),
        2,
    )

    total_capital = request.lump_sum
    total_sip = request.monthly_sip

    sleeves: list[SleeveAllocation] = []
    for sleeve_name, weight_pct in sorted(sleeve_weights.items(), key=lambda x: -x[1]):
        lump_sum_inr = round(total_capital * weight_pct / 100.0, 2)
        sip_inr = round(total_sip * weight_pct / 100.0, 2)
        sleeves.append(
            SleeveAllocation(
                sleeve=sleeve_name,
                target_weight_pct=weight_pct,
                lump_sum_inr=lump_sum_inr,
                monthly_sip_inr=sip_inr,
                execution_rail=sleeve_rails.get(sleeve_name, "bse_star_mf"),
            )
        )

    return PortfolioBuildResponse(
        base_basket=base_basket,
        horizon_adjustment=horizon_adj_desc,
        equity_pct=equity_pct,
        look_through_equity_pct=look_through_eq,
        debt_pct=debt_pct,
        gold_pct=gold_pct,
        total_capital_inr=total_capital,
        total_monthly_sip_inr=total_sip,
        sleeves=sleeves,
        rail_adjustments=rail_adjustments,
        disclaimer=(
            "This is a model portfolio for research and advisory planning under SEBI RIA framework. "
            "Execution is non-discretionary and performed directly by the client on BSE StAR MF / Demat. "
            "Past performance may or may not be sustained in future."
        ),
    )


def create_portfolio_build_router() -> "APIRouter":
    """Create FastAPI router with POST /api/v1/portfolio/build endpoint."""
    from fastapi import APIRouter, HTTPException

    router = APIRouter(prefix="/api/v1", tags=["portfolio-builder"])

    @router.post("/portfolio/build", response_model=PortfolioBuildResponse)
    def build_portfolio_endpoint(request: PortfolioBuildRequest) -> PortfolioBuildResponse:
        try:
            return build_portfolio(request)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Portfolio build failed: {exc}") from exc

    return router
