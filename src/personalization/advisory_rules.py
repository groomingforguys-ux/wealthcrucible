"""FY-versioned statutory rules. The only source of tax law for the planner."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


class UnknownAssessmentYearError(ValueError):
    pass


@dataclass(frozen=True)
class Slab:
    lower_inr: float
    upper_inr: float | None
    rate: float


@dataclass(frozen=True)
class StatutoryRules:
    fy: str
    assessment_year: str
    effective_from: date
    effective_to: date
    source: str
    new_regime_slabs: tuple[Slab, ...]
    old_regime_slabs: tuple[Slab, ...]
    standard_deduction_new_inr: float
    standard_deduction_old_inr: float
    rebate_87a_new_income_limit_inr: float
    rebate_87a_new_max_inr: float
    rebate_87a_old_income_limit_inr: float
    rebate_87a_old_max_inr: float
    deduction_80c_inr: float
    deduction_80d_self_inr: float
    deduction_80d_senior_inr: float
    deduction_80ccd_1b_inr: float
    section_24b_self_occupied_inr: float
    ltcg_rate: float
    ltcg_exemption_inr: float
    stcg_rate: float
    cess_rate: float
    section_54_cap_inr: float
    real_estate_indexation_cutoff: date
    advance_tax_threshold_inr: float
    advance_tax_instalment_pcts: tuple[int, int, int, int]
    hra_salary_offset_pct: float
    hra_metro_pct: float
    hra_non_metro_pct: float


def current_fy(as_of: date | None = None) -> str:
    today = as_of or date.today()
    if today.month >= 4:
        return f"FY{today.year}-{str(today.year + 1)[-2:]}"
    return f"FY{today.year - 1}-{str(today.year)[-2:]}"


def _fy2024_25() -> StatutoryRules:
    return StatutoryRules(
        fy="FY2024-25",
        assessment_year="AY2025-26",
        effective_from=date(2024, 4, 1),
        effective_to=date(2025, 3, 31),
        source="Finance (No. 2) Act 2024",
        new_regime_slabs=(
            Slab(0, 300_000, 0.0),
            Slab(300_000, 700_000, 0.05),
            Slab(700_000, 1_000_000, 0.10),
            Slab(1_000_000, 1_200_000, 0.15),
            Slab(1_200_000, 1_500_000, 0.20),
            Slab(1_500_000, None, 0.30),
        ),
        old_regime_slabs=(
            Slab(0, 250_000, 0.0),
            Slab(250_000, 500_000, 0.05),
            Slab(500_000, 1_000_000, 0.20),
            Slab(1_000_000, None, 0.30),
        ),
        standard_deduction_new_inr=75_000.0,
        standard_deduction_old_inr=50_000.0,
        rebate_87a_new_income_limit_inr=700_000.0,
        rebate_87a_new_max_inr=25_000.0,
        rebate_87a_old_income_limit_inr=500_000.0,
        rebate_87a_old_max_inr=12_500.0,
        deduction_80c_inr=150_000.0,
        deduction_80d_self_inr=25_000.0,
        deduction_80d_senior_inr=50_000.0,
        deduction_80ccd_1b_inr=50_000.0,
        section_24b_self_occupied_inr=200_000.0,
        ltcg_rate=0.125,
        ltcg_exemption_inr=125_000.0,
        stcg_rate=0.20,
        cess_rate=0.04,
        section_54_cap_inr=100_000_000.0,
        real_estate_indexation_cutoff=date(2024, 7, 23),
        advance_tax_threshold_inr=10_000.0,
        advance_tax_instalment_pcts=(15, 45, 75, 100),
        hra_salary_offset_pct=10.0,
        hra_metro_pct=50.0,
        hra_non_metro_pct=40.0,
    )


def _fy2025_26() -> StatutoryRules:
    return StatutoryRules(
        fy="FY2025-26",
        assessment_year="AY2026-27",
        effective_from=date(2025, 4, 1),
        effective_to=date(2026, 3, 31),
        source="Finance Act 2025",
        new_regime_slabs=(
            Slab(0, 400_000, 0.0),
            Slab(400_000, 800_000, 0.05),
            Slab(800_000, 1_200_000, 0.10),
            Slab(1_200_000, 1_600_000, 0.15),
            Slab(1_600_000, 2_000_000, 0.20),
            Slab(2_000_000, 2_400_000, 0.25),
            Slab(2_400_000, None, 0.30),
        ),
        old_regime_slabs=(
            Slab(0, 250_000, 0.0),
            Slab(250_000, 500_000, 0.05),
            Slab(500_000, 1_000_000, 0.20),
            Slab(1_000_000, None, 0.30),
        ),
        standard_deduction_new_inr=75_000.0,
        standard_deduction_old_inr=50_000.0,
        rebate_87a_new_income_limit_inr=1_200_000.0,
        rebate_87a_new_max_inr=60_000.0,
        rebate_87a_old_income_limit_inr=500_000.0,
        rebate_87a_old_max_inr=12_500.0,
        deduction_80c_inr=150_000.0,
        deduction_80d_self_inr=25_000.0,
        deduction_80d_senior_inr=50_000.0,
        deduction_80ccd_1b_inr=50_000.0,
        section_24b_self_occupied_inr=200_000.0,
        ltcg_rate=0.125,
        ltcg_exemption_inr=125_000.0,
        stcg_rate=0.20,
        cess_rate=0.04,
        section_54_cap_inr=100_000_000.0,
        real_estate_indexation_cutoff=date(2024, 7, 23),
        advance_tax_threshold_inr=10_000.0,
        advance_tax_instalment_pcts=(15, 45, 75, 100),
        hra_salary_offset_pct=10.0,
        hra_metro_pct=50.0,
        hra_non_metro_pct=40.0,
    )


def _fy2026_27() -> StatutoryRules:
    prior = _fy2025_26()
    return StatutoryRules(
        fy="FY2026-27",
        assessment_year="AY2027-28",
        effective_from=date(2026, 4, 1),
        effective_to=date(2027, 3, 31),
        source=(
            "Finance Act 2026 (slabs unchanged from Finance Act 2025 "
            "pending a new notification)"
        ),
        new_regime_slabs=prior.new_regime_slabs,
        old_regime_slabs=prior.old_regime_slabs,
        standard_deduction_new_inr=prior.standard_deduction_new_inr,
        standard_deduction_old_inr=prior.standard_deduction_old_inr,
        rebate_87a_new_income_limit_inr=prior.rebate_87a_new_income_limit_inr,
        rebate_87a_new_max_inr=prior.rebate_87a_new_max_inr,
        rebate_87a_old_income_limit_inr=prior.rebate_87a_old_income_limit_inr,
        rebate_87a_old_max_inr=prior.rebate_87a_old_max_inr,
        deduction_80c_inr=prior.deduction_80c_inr,
        deduction_80d_self_inr=prior.deduction_80d_self_inr,
        deduction_80d_senior_inr=prior.deduction_80d_senior_inr,
        deduction_80ccd_1b_inr=prior.deduction_80ccd_1b_inr,
        section_24b_self_occupied_inr=prior.section_24b_self_occupied_inr,
        ltcg_rate=prior.ltcg_rate,
        ltcg_exemption_inr=prior.ltcg_exemption_inr,
        stcg_rate=prior.stcg_rate,
        cess_rate=prior.cess_rate,
        section_54_cap_inr=prior.section_54_cap_inr,
        real_estate_indexation_cutoff=prior.real_estate_indexation_cutoff,
        advance_tax_threshold_inr=prior.advance_tax_threshold_inr,
        advance_tax_instalment_pcts=prior.advance_tax_instalment_pcts,
        hra_salary_offset_pct=prior.hra_salary_offset_pct,
        hra_metro_pct=prior.hra_metro_pct,
        hra_non_metro_pct=prior.hra_non_metro_pct,
    )


RULES_BY_FY: dict[str, StatutoryRules] = {
    "FY2024-25": _fy2024_25(),
    "FY2025-26": _fy2025_26(),
    "FY2026-27": _fy2026_27(),
}


def rules_for(fy: str | None = None, as_of: date | None = None) -> StatutoryRules:
    key = fy or current_fy(as_of)
    rules = RULES_BY_FY.get(key)
    if rules is None:
        known = ", ".join(sorted(RULES_BY_FY))
        raise UnknownAssessmentYearError(
            f"No statutory rules registered for {key}. Known years: {known}."
        )
    return rules


def rules_current(as_of: date | None = None) -> StatutoryRules:
    return rules_for(as_of=as_of)


def statutory_named_keys(rules: StatutoryRules) -> dict[str, float | str | int]:
    return {
        "fy": rules.fy,
        "assessment_year": rules.assessment_year,
        "source": rules.source,
        "standard_deduction_new_inr": rules.standard_deduction_new_inr,
        "standard_deduction_old_inr": rules.standard_deduction_old_inr,
        "rebate_87a_new_income_limit_inr": rules.rebate_87a_new_income_limit_inr,
        "rebate_87a_new_max_inr": rules.rebate_87a_new_max_inr,
        "deduction_80c_inr": rules.deduction_80c_inr,
        "deduction_80d_self_inr": rules.deduction_80d_self_inr,
        "deduction_80d_senior_inr": rules.deduction_80d_senior_inr,
        "deduction_80ccd_1b_inr": rules.deduction_80ccd_1b_inr,
        "section_24b_self_occupied_inr": rules.section_24b_self_occupied_inr,
        "ltcg_rate_pct": round(rules.ltcg_rate * 100.0, 1),
        "ltcg_exemption_inr": rules.ltcg_exemption_inr,
        "stcg_rate_pct": round(rules.stcg_rate * 100.0, 1),
        "cess_rate_pct": round(rules.cess_rate * 100.0, 1),
        "section_54_cap_inr": rules.section_54_cap_inr,
        "advance_tax_threshold_inr": rules.advance_tax_threshold_inr,
        "advance_tax_q1_pct": rules.advance_tax_instalment_pcts[0],
        "advance_tax_q2_pct": rules.advance_tax_instalment_pcts[1],
        "advance_tax_q3_pct": rules.advance_tax_instalment_pcts[2],
        "advance_tax_q4_pct": rules.advance_tax_instalment_pcts[3],
        "hra_salary_offset_pct": rules.hra_salary_offset_pct,
        "hra_metro_pct": rules.hra_metro_pct,
        "hra_non_metro_pct": rules.hra_non_metro_pct,
        "real_estate_indexed_rate_pct": 20.0,
        "equity_ltcg_holding_months": 12,
    }
