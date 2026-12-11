import type {
  SikkaV1Basket,
  SikkaV1BasketsResponse,
  SikkaV1FunnelResponse,
  SikkaV1GatesResponse,
} from "@/lib/sikkaV1Api";

export const SIKKA_V1_FALLBACK_BASKETS: SikkaV1BasketsResponse = {
  schema_version: "sikka.baskets.v1",
  methodology_version: "1.0",
  document_date: "2026-12-10",
  weights_as_of: "2026-11-26",
  disclosure_note:
    "Current fund lineups, line-level weights, and research workpapers are internal-only and are not published by this endpoint.",
  language_note:
    "Basket descriptions are mandates, not return promises. Past performance does not indicate future results.",
  baskets: [
    {
      id: "aggressive",
      name: "Aggressive",
      purpose: "Maximum long-run compounding, accepting deep drawdowns.",
      equity_target_pct: 80,
      equity_target_is_approximate: true,
      look_through_equity_pct: 80,
      look_through_equity_is_approximate: true,
      typical_holding_period_years_min: 10,
      typical_holding_period_label: "10 years and longer",
      drawdown_expectation: {
        severity: "severe",
        description: "Severe drawdowns should be expected rather than managed away.",
        numeric_pct: null,
      },
      sleeves: [
        { id: "core_equity", label: "Core equity", weight_pct: 47.5 },
        { id: "small_cap_satellite", label: "Small-cap satellite", weight_pct: 27.5 },
        { id: "real_assets", label: "Real assets", weight_pct: 15 },
        { id: "diversifier", label: "Diversifier", weight_pct: 10 },
      ],
      factors: [
        { id: "value", label: "Value", weight_pct: 20 },
        { id: "growth", label: "Growth", weight_pct: 30 },
        { id: "quality", label: "Quality", weight_pct: 30 },
        { id: "momentum", label: "Momentum", weight_pct: 10 },
        { id: "low_volatility", label: "Low volatility", weight_pct: 10 },
      ],
      rebalancing: {
        formal_rebalance_cadence: "annual",
        full_review_cadence: "quarterly",
        check_cadence: "annual",
        cash_flow_cadence: "on_each_cash_flow",
        default_sleeve_band_pct_points: null,
        equity_band_pct_points: 5,
        equity_band_is_hard: false,
        sleeve_band_overrides_pct_points: { diversifier: 3 },
        special_rules: [
          "Small-cap satellite may run within its band and is not trimmed for good performance alone.",
          "Gold and silver has the tightest band at 3 percentage points.",
        ],
      },
      concentration_caps: {
        single_sector_pct: 30,
        supersector_pct: 45,
        max_pair_overlap_pct: 40,
      },
      fund_count: 9,
    },
    {
      id: "balanced",
      name: "Balanced",
      purpose: "Compounding with a smoother path and a real ballast.",
      equity_target_pct: 55,
      equity_target_is_approximate: true,
      look_through_equity_pct: 61,
      look_through_equity_is_approximate: true,
      typical_holding_period_years_min: 7,
      typical_holding_period_label: "7 years and longer",
      drawdown_expectation: {
        severity: "moderate",
        description: "Moderate drawdowns, cushioned by ballast and gold.",
        numeric_pct: null,
      },
      sleeves: [
        { id: "core_equity", label: "Core equity", weight_pct: 42.5 },
        { id: "small_cap_satellite", label: "Small-cap satellite", weight_pct: 12.5 },
        { id: "ballast", label: "Ballast", weight_pct: 20 },
        { id: "real_assets", label: "Real assets", weight_pct: 15 },
        { id: "diversifier", label: "Diversifier", weight_pct: 10 },
      ],
      factors: [
        { id: "value", label: "Value", weight_pct: 25 },
        { id: "growth", label: "Growth", weight_pct: 25 },
        { id: "quality", label: "Quality", weight_pct: 30 },
        { id: "momentum", label: "Momentum", weight_pct: 10 },
        { id: "low_volatility", label: "Low volatility", weight_pct: 10 },
      ],
      rebalancing: {
        formal_rebalance_cadence: "annual",
        full_review_cadence: "quarterly",
        check_cadence: "quarterly",
        cash_flow_cadence: "on_each_cash_flow",
        default_sleeve_band_pct_points: 3,
        equity_band_pct_points: 3,
        equity_band_is_hard: false,
        sleeve_band_overrides_pct_points: {},
        special_rules: [
          "Each sleeve has a 3 percentage-point band.",
          "Arbitrage ballast is the shock absorber: when equity falls, trim ballast into equity rather than selling equity.",
        ],
      },
      concentration_caps: {
        single_sector_pct: 25,
        supersector_pct: 40,
        max_pair_overlap_pct: 40,
      },
      fund_count: 9,
    },
    {
      id: "conservative",
      name: "Conservative",
      purpose: "Capital preservation with a positive real return.",
      equity_target_pct: 35,
      equity_target_is_approximate: true,
      look_through_equity_pct: 37,
      look_through_equity_is_approximate: true,
      typical_holding_period_years_min: 5,
      typical_holding_period_label: "5 years and longer",
      drawdown_expectation: {
        severity: "shallow_relative_to_equity",
        description: "Shallow relative to equity, but not immune in a rate shock.",
        numeric_pct: null,
      },
      sleeves: [
        { id: "core_equity", label: "Core equity", weight_pct: 30 },
        { id: "ballast", label: "Ballast", weight_pct: 32.5 },
        { id: "real_assets", label: "Real assets", weight_pct: 15 },
        { id: "diversifier", label: "Diversifier", weight_pct: 15 },
        { id: "yield", label: "Yield", weight_pct: 7.5 },
      ],
      factors: [
        { id: "value", label: "Value", weight_pct: 30 },
        { id: "growth", label: "Growth", weight_pct: 15 },
        { id: "quality", label: "Quality", weight_pct: 35 },
        { id: "momentum", label: "Momentum", weight_pct: 5 },
        { id: "low_volatility", label: "Low volatility", weight_pct: 15 },
      ],
      rebalancing: {
        formal_rebalance_cadence: "annual",
        full_review_cadence: "quarterly",
        check_cadence: "monthly_cash_flow",
        cash_flow_cadence: "monthly",
        default_sleeve_band_pct_points: null,
        equity_band_pct_points: 5,
        equity_band_is_hard: true,
        sleeve_band_overrides_pct_points: { ballast: 2, real_assets: 2 },
        special_rules: [
          "Monthly cash-flow rebalancing is the default.",
          "Realty and InvIT sleeves are reviewed half-yearly on distribution cover and discount to net asset value, not on price.",
        ],
      },
      concentration_caps: {
        single_sector_pct: 20,
        supersector_pct: 35,
        max_pair_overlap_pct: 40,
      },
      fund_count: 9,
    },
  ],
};

export const SIKKA_V1_FALLBACK_FUNNEL: SikkaV1FunnelResponse = {
  counts: [1800, 650, 190, 20, 13, 3],
  labels: [
    "direct plans",
    "eligible",
    "factor profile",
    "model shortlist",
    "current deep-review lineup",
    "baskets",
  ],
  approximate_stages: [1, 2, 3],
  display_counts: ["~1,800", "~650", "~190", "20", "13", "3"],
  note: "Gate 5 rule permits 12–14; 13 is the current lineup. Gate 7 approves the three baskets after testing.",
};

export const SIKKA_V1_FALLBACK_GATES: SikkaV1GatesResponse = {
  gates: [
    { gate: 1, id: "universe", label: "Universe", question: "What exists?", count_display: "~1,800", failure_mode_caught: "Starting from a shortlist someone already chose.", status: "completed", approximate: true },
    { gate: 2, id: "eligibility", label: "Eligibility", question: "Can this fund be judged on evidence?", count_display: "~650", failure_mode_caught: "Judging a fund on three years of data or on a manager who has left.", status: "completed", approximate: true },
    { gate: 3, id: "factor_screen", label: "Factor screen", question: "What does it own, what is it worth, and how has that changed?", count_display: "~190", failure_mode_caught: "Ranking funds on return instead of on exposure.", status: "completed", approximate: true },
    { gate: 4, id: "modelling", label: "Modelling", question: "Which of these are most likely to keep doing it?", count_display: "20", failure_mode_caught: "Overfitting a ranking to noise.", status: "completed", approximate: false },
    { gate: 5, id: "deep_review", label: "Deep review", question: "Is the process real and repeatable?", count_display: "13 current (12–14 rule)", failure_mode_caught: "Buying a good portfolio with no repeatable process behind it.", status: "completed", approximate: false },
    { gate: 6, id: "recommendation", label: "Recommendation", question: "What role does it play, at what weight?", count_display: "3", failure_mode_caught: "Duplicating the same exposure three ways.", status: "completed", approximate: false },
    { gate: 7, id: "testing", label: "Testing", question: "What happens when the world changes?", count_display: "3 after approval", failure_mode_caught: "A portfolio that only works in the weather it was built in.", status: "approved_only_after_all_tests", approximate: false },
  ],
};

export function getFallbackBasket(id: string): SikkaV1Basket | undefined {
  return SIKKA_V1_FALLBACK_BASKETS.baskets.find((basket) => basket.id === id);
}
