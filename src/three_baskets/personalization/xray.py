"""Portfolio X-Ray Engine (Dezerv-style diagnostic for CAS / Demat holdings)."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime

from src.three_baskets.personalization.models import ExternalHoldingLot, HouseholdContext

_HYBRID_KEYWORDS: tuple[str, ...] = (
    "HYBRID",
    "BALANCED",
    "MULTI ASSET",
    "MULTI-ASSET",
    "EQUITY SAVINGS",
    "CONSERVATIVE HYBRID",
    "DYNAMIC ASSET",
)
_DEBT_KEYWORDS: tuple[str, ...] = (
    "BOND",
    "DEBT",
    "DURATION",
    "CREDIT",
    "OVERNIGHT",
    "MONEY MARKET",
    "TREASURY",
    "BANKING & PSU",
    "PSU",
    "FLOATER",
    "CORPORATE",
    "SAVINGS",
    "INCOME",
    "ARBITRAGE",
    "LIQUID",
    "GILT",
)


@dataclass(frozen=True)
class ConcentrationAlert:
    isin: str
    name: str
    weight_pct: float
    reason: str


@dataclass(frozen=True)
class XRayResult:
    total_value_inr: float
    regular_mf_value_inr: float
    annual_commission_drag_inr: float
    five_year_compounded_drag_inr: float
    concentration_alerts: list[ConcentrationAlert]
    overlap_alerts: list[str]
    asset_class_skew_pct: dict[str, float]
    recommended_skew_pct: dict[str, float]
    tri_benchmark_gap_pct: float
    duplicate_folio_alerts: list[str] = field(default_factory=list)


def _normalize_scheme_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip()).lower()


def parse_holdings_csv(csv_text: str) -> list[ExternalHoldingLot]:
    """Parse lightweight CAMS/KFintech/Broker CSV into ExternalHoldingLot records."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    lots: list[ExternalHoldingLot] = []
    for row in reader:
        isin = (row.get("isin") or "").strip()
        if not isin:
            continue
        units = float(row.get("units") or 1.0)
        price = float(row.get("current_price") or row.get("nav") or 100.0)
        val = float(row.get("current_value") or (units * price))
        p_date_raw = (row.get("purchase_date") or "2024-01-01").strip()
        p_date = datetime.strptime(p_date_raw, "%Y-%m-%d").date()
        lots.append(
            ExternalHoldingLot(
                isin=isin,
                symbol=(row.get("symbol") or "").strip() or None,
                name=(row.get("name") or isin).strip(),
                asset_class=(row.get("asset_class") or "MF").strip().upper(),  # type: ignore[arg-type]
                plan_type=(row.get("plan_type") or "NA").strip().upper(),  # type: ignore[arg-type]
                sector=(row.get("sector") or "").strip() or None,
                folio_or_dp=(row.get("folio_or_dp") or "DEFAULT").strip(),
                purchase_date=p_date,
                units=units,
                cost_basis_per_unit=float(row.get("cost_basis_per_unit") or price),
                current_price=price,
                current_value=val,
                ter_bps=int(row.get("ter_bps") or 0),
            )
        )
    return lots


def run_portfolio_xray(
    lots: list[ExternalHoldingLot],
    *,
    household: HouseholdContext | None = None,
    recommended_skew_pct: dict[str, float] | None = None,
    benchmark_cagr_pct: float = 12.5,
    expected_growth_rate: float = 0.12,
) -> XRayResult:
    """Compute Regular-plan TER drag, concentration/overlap alerts, and asset-class skew."""
    total_val = sum(l.current_value for l in lots)
    rec_skew = recommended_skew_pct or {
        "EQUITY": 45.0,
        "GOLD": 15.0,
        "REIT_INVIT": 15.0,
        "DEBT": 25.0,
    }

    if total_val <= 0:
        return XRayResult(
            total_value_inr=0.0,
            regular_mf_value_inr=0.0,
            annual_commission_drag_inr=0.0,
            five_year_compounded_drag_inr=0.0,
            concentration_alerts=[],
            overlap_alerts=[],
            asset_class_skew_pct={},
            recommended_skew_pct=rec_skew,
            tri_benchmark_gap_pct=0.0,
        )

    regular_mf_val = 0.0
    annual_drag = 0.0
    by_isin_val: dict[str, float] = {}
    by_isin_meta: dict[str, ExternalHoldingLot] = {}
    mf_names: list[str] = []
    mf_folios_by_scheme: dict[str, set[str]] = {}
    mf_display_by_scheme: dict[str, str] = {}
    bucket_vals: dict[str, float] = {
        "EQUITY": 0.0,
        "HYBRID": 0.0,
        "GOLD": 0.0,
        "REIT_INVIT": 0.0,
        "DEBT": 0.0,
    }

    for lot in lots:
        by_isin_val[lot.isin] = by_isin_val.get(lot.isin, 0.0) + lot.current_value
        by_isin_meta[lot.isin] = lot

        if lot.asset_class == "MF" and lot.plan_type == "REGULAR":
            regular_mf_val += lot.current_value
            # Assume ~85 bps typical Regular vs Direct distributor trail spread if ter_bps not specified
            spread_bps = max(50, lot.ter_bps - 60) if lot.ter_bps > 70 else 85
            annual_drag += lot.current_value * (spread_bps / 10000.0)

        if lot.asset_class == "MF":
            mf_names.append(lot.name.lower())
            if lot.units > 0 and lot.current_value > 0:
                norm_name = _normalize_scheme_name(lot.name)
                folio_key = (lot.folio_or_dp or "").strip()
                if norm_name and folio_key:
                    mf_folios_by_scheme.setdefault(norm_name, set()).add(folio_key)
                    mf_display_by_scheme.setdefault(norm_name, re.sub(r"\s+", " ", lot.name.strip()))

        upper_name = lot.name.upper()
        if lot.asset_class in ("REIT", "INVIT"):
            bucket_vals["REIT_INVIT"] += lot.current_value
        elif lot.asset_class == "GOLD" or "GOLD" in upper_name or "SILVER" in upper_name:
            bucket_vals["GOLD"] += lot.current_value
        elif any(kw in upper_name for kw in _HYBRID_KEYWORDS):
            bucket_vals["HYBRID"] += lot.current_value
        elif lot.asset_class == "DEBT" or any(kw in upper_name for kw in _DEBT_KEYWORDS):
            bucket_vals["DEBT"] += lot.current_value
        else:
            bucket_vals["EQUITY"] += lot.current_value

    # 5-year compounded rupee drag: FV(r) - FV(r - drag_rate)
    avg_drag_rate = annual_drag / total_val
    fv_gross = total_val * ((1.0 + expected_growth_rate) ** 5)
    fv_net = total_val * ((1.0 + max(0.01, expected_growth_rate - avg_drag_rate)) ** 5)
    five_year_drag = max(0.0, fv_gross - fv_net)

    employer_set = {t.upper() for t in (household.employer_tickers if household else [])}
    conc_alerts: list[ConcentrationAlert] = []
    for isin, val in by_isin_val.items():
        w_pct = (val / total_val) * 100.0
        meta = by_isin_meta[isin]
        is_employer = bool(meta.symbol and meta.symbol.upper() in employer_set)
        if w_pct > 5.0 and meta.asset_class == "EQUITY":
            conc_alerts.append(
                ConcentrationAlert(
                    isin=isin,
                    name=meta.name,
                    weight_pct=round(w_pct, 2),
                    reason="Employer stock concentration (>5%)" if is_employer else "Single-stock concentration >5%",
                )
            )
        elif w_pct > 25.0:
            conc_alerts.append(
                ConcentrationAlert(
                    isin=isin,
                    name=meta.name,
                    weight_pct=round(w_pct, 2),
                    reason="Single holding exceeds 25% of portfolio",
                )
            )

    duplicate_folio_alerts: list[str] = []
    for norm_name in sorted(mf_folios_by_scheme):
        folios = sorted(mf_folios_by_scheme[norm_name])
        if len(folios) >= 2:
            display_name = mf_display_by_scheme[norm_name]
            alert_msg = (
                f"Duplicate folio holding: {display_name} appears across "
                f"{len(folios)} active folios ({', '.join(folios)})."
            )
            duplicate_folio_alerts.append(alert_msg)

    overlap_alerts: list[str] = []
    overlap_alerts.extend(duplicate_folio_alerts)
    flexi_count = sum(1 for n in mf_names if "flexi" in n or "multi" in n or "bluechip" in n or "large" in n)
    if flexi_count >= 2:
        overlap_alerts.append(
            f"Detected {flexi_count} overlapping core large/flexi-cap MF schemes (~55-70% Nifty 500 portfolio overlap)."
        )
    small_count = sum(1 for n in mf_names if "small" in n or "mid" in n)
    if small_count >= 2:
        overlap_alerts.append(
            f"Detected {small_count} overlapping mid/small-cap MF schemes diluting conviction and increasing TER."
        )
    if regular_mf_val > 0:
        overlap_alerts.append(
            f"₹{regular_mf_val:,.0f} held in Regular MF plans incurring ~₹{annual_drag:,.0f}/yr embedded distributor trail."
        )

    skew_pct = {k: round((v / total_val) * 100.0, 2) for k, v in bucket_vals.items()}
    # Estimate simple portfolio CAGR drag vs Sikka TRI benchmark
    est_portfolio_cagr = benchmark_cagr_pct - (avg_drag_rate * 100.0) - (0.6 if len(conc_alerts) > 1 else 0.0)
    tri_gap = round(benchmark_cagr_pct - est_portfolio_cagr, 2)

    return XRayResult(
        total_value_inr=round(total_val, 2),
        regular_mf_value_inr=round(regular_mf_val, 2),
        annual_commission_drag_inr=round(annual_drag, 2),
        five_year_compounded_drag_inr=round(five_year_drag, 2),
        concentration_alerts=conc_alerts,
        overlap_alerts=overlap_alerts,
        asset_class_skew_pct=skew_pct,
        recommended_skew_pct=rec_skew,
        tri_benchmark_gap_pct=tri_gap,
        duplicate_folio_alerts=duplicate_folio_alerts,
    )
