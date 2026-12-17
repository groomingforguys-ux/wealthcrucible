import type { ExecutionRail, RiskProfile, SimulationLeg } from "./threeBaskets";

export type ClientRegulatoryMode = "DISTRIBUTOR" | "ADVISORY";
export type SuitabilityStatus = "SUITABLE" | "OVERRIDE_LOGGED" | "BLOCKED";
export type TransitionAction = "KEEP_AND_MAP" | "SELL_NOW" | "STAGED_EXIT" | "BUY_NOW" | "STAGED_BUY";

export interface HouseholdContext {
  physical_real_estate_inr: number;
  employer_tickers: string[];
  employer_stock_inr: number;
  existing_sgb_gold_inr: number;
  liquid_cash_fd_inr: number;
}

export interface ExternalHoldingLot {
  isin: string;
  symbol?: string;
  name: string;
  asset_class: "EQUITY" | "ETF" | "REIT" | "INVIT" | "MF" | "DEBT" | "GOLD";
  plan_type: "REGULAR" | "DIRECT" | "NA";
  sector?: string;
  folio_or_dp: string;
  purchase_date: string;
  units: number;
  cost_basis_per_unit: number;
  current_price: number;
  current_value: number;
  ter_bps: number;
  exit_load_days: number;
  exit_load_bps: number;
}

export interface XRayResponse {
  total_value_inr: number;
  regular_mf_value_inr: number;
  annual_commission_drag_inr: number;
  five_year_compounded_drag_inr: number;
  concentration_alerts: Array<{
    isin: string;
    name: string;
    weight_pct: number;
    reason: string;
  }>;
  overlap_alerts: string[];
  asset_class_skew_pct: Record<string, number>;
  recommended_skew_pct: Record<string, number>;
  tri_benchmark_gap_pct: number;
}

export interface RiskProfileResponse {
  client_id: string;
  risk_score: number;
  risk_tier: RiskProfile;
  recommended_mf_basket?: string;
  recommended_equity_sleeves?: Record<string, number>;
  allowed_baskets: string[];
  ips_json: {
    client_name: string;
    regulatory_mode: ClientRegulatoryMode;
    risk_tier: RiskProfile;
    target_volatility_band_pct: string;
    max_drawdown_expectation_pct: string;
    rebalance_cadence: string;
    sebi_disclosure: string;
  };
  expires_at: string;
}

export interface PersonalizedTargetWeight {
  instrument_id: string;
  isin: string;
  symbol: string;
  name: string;
  sleeve: string;
  execution_rail: ExecutionRail;
  base_weight_bps: number;
  target_weight_bps: number;
  delta_bps: number;
  locked_do_not_sell: boolean;
}

export interface SolveTargetResponse {
  target_allocation_id: string;
  basket_slug: string;
  suitability_status: SuitabilityStatus;
  tracking_error_bps: number;
  solver_notes: Record<string, unknown>;
  target_weights: PersonalizedTargetWeight[];
  order_plan: {
    deployed_amount_inr: number;
    cash_buffer_inr: number;
    max_weight_error_pct: number;
    min_recommended_ticket_inr: number;
    legs: SimulationLeg[];
  };
}

export interface ScheduledTransitionLeg {
  id: string;
  isin: string;
  symbol?: string;
  name: string;
  action: TransitionAction;
  scheduled_date: string;
  units_or_amount: number;
  estimated_value_inr: number;
  reason: string;
  estimated_gain_inr: number;
  estimated_exit_load_inr: number;
  status: string;
}

export interface TransitionPlanResponse {
  plan_id: string;
  estimated_exit_load_inr: number;
  estimated_stcg_inr: number;
  estimated_ltcg_inr: number;
  tax_saved_vs_immediate_inr: number;
  exit_load_saved_inr: number;
  legs: ScheduledTransitionLeg[];
}

export interface TaxHarvestResponse {
  annual_ltcg_exemption_inr: number;
  remaining_ltcg_exemption_inr: number;
  harvestable_ltcg_gain_inr: number;
  estimated_tax_saved_inr: number;
  loss_offset_available_inr: number;
  candidates: Array<{
    isin: string;
    name: string;
    holding_days: number;
    gain_type: "LTCG" | "STCL" | "LTCL";
    units_to_harvest: number;
    estimated_gain_or_loss_inr: number;
    action: string;
  }>;
}
