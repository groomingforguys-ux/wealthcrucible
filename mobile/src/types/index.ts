export type AppTab = 'home' | 'portfolio' | 'build' | 'tax';
export type TabType = AppTab;

export type AssetClass = 'EQUITY' | 'ETF' | 'REIT' | 'INVIT' | 'MF';
export type ExecutionRail = 'DEMAT_EXCHANGE' | 'RTA_MF';
export type PlanType = 'REGULAR' | 'DIRECT' | 'NA';
export type BasketCategory = 'EQUITY' | 'MULTI_ASSET' | 'MF';
export type RegulatoryMode = 'MFD_REGULAR' | 'RIA_DIRECT' | 'RA_MODEL';
export type ClientRegulatoryMode = 'DISTRIBUTOR' | 'ADVISORY';
export type RiskProfile = 'CONSERVATIVE' | 'BALANCED' | 'AGGRESSIVE';
export type SuitabilityStatus = 'SUITABLE' | 'OVERRIDE_LOGGED' | 'BLOCKED';
export type TransitionAction = 'KEEP_AND_MAP' | 'SELL_NOW' | 'STAGED_EXIT' | 'BUY_NOW' | 'STAGED_BUY';

export interface ThreeBasketConstituent {
  instrument_id: string;
  isin: string;
  symbol: string;
  amfi_code: number | null;
  name: string;
  asset_class: AssetClass;
  execution_rail: ExecutionRail;
  plan_type: PlanType;
  sleeve: string;
  target_weight_bps: number;
  min_weight_bps: number;
  max_weight_bps: number;
  latest_price: number;
}

export interface ThreeBasketVersion {
  id: string;
  basket_id: string;
  version_number: number;
  status: 'DRAFT' | 'PUBLISHED';
  rationale: string;
  effective_from: string;
  published_at: string | null;
  constituents: ThreeBasketConstituent[];
}

export interface ThreeBasketSummary {
  id: string;
  slug: string;
  name: string;
  category: BasketCategory;
  execution_rail: ExecutionRail;
  regulatory_mode: RegulatoryMode;
  rebalance_drift_bps: number;
  rebalance_cadence: 'QUARTERLY' | 'SEMI_ANNUAL' | 'DRIFT_ONLY';
  risk_profile: RiskProfile;
  status: string;
  description: string;
  min_investment_inr: number;
  preset_weights: Record<string, Record<string, number>> | null;
  active_version: ThreeBasketVersion;
}

export interface BacktestCurvePoint {
  date: string;
  tri_value: number;
  raw_value: number;
}

export interface BacktestMetricsResponse {
  basket_slug: string;
  version_number: number;
  start_date: string;
  end_date: string;
  cagr_pct: number;
  max_drawdown_pct: number;
  volatility_pct: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  rolling_1y_pct: number | null;
  rolling_3y_pct: number | null;
  curve: BacktestCurvePoint[];
}

export interface SimulationLeg {
  instrument_id: string;
  symbol: string;
  name: string;
  side: 'BUY' | 'SELL' | 'REDEEM' | 'SWITCH';
  execution_rail: ExecutionRail;
  quantity_or_amount: number;
  estimated_value_inr: number;
  limit_price: number | null;
  sequence_order: number;
  exit_load_inr: number;
  tax_warning: string | null;
  reason: string;
}

export interface InvestmentSimulationResponse {
  basket_slug: string;
  execution_rail: ExecutionRail;
  requested_amount_inr: number;
  deployed_amount_inr: number;
  cash_buffer_inr: number;
  max_weight_error_pct: number;
  min_recommended_ticket_inr: number;
  legs: SimulationLeg[];
}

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
  asset_class: 'EQUITY' | 'ETF' | 'REIT' | 'INVIT' | 'MF' | 'DEBT' | 'GOLD';
  plan_type: 'REGULAR' | 'DIRECT' | 'NA';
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
  name?: string;
  action: TransitionAction;
  scheduled_date: string;
  units_or_amount: number;
  estimated_value_inr?: number;
  reason: string;
  estimated_gain_inr: number;
  estimated_exit_load_inr?: number;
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
    gain_type: 'LTCG' | 'STCL' | 'LTCL';
    units_to_harvest: number;
    estimated_gain_or_loss_inr: number;
    action: string;
  }>;
}

export interface RailAccountSummary {
  id: string;
  rail_type: 'BSE_STAR_MF' | 'MFAPIS' | 'ASSETPLUS' | 'DHAN' | 'ZERODHA';
  external_account_ref: string;
  masked_ref: string;
  mandate_id: string | null;
  mandate_status: string;
  kyc_status: string;
  has_token: boolean;
  token_masked: string | null;
  updated_at: string;
}

export interface MeSummaryResponse {
  has_profile: boolean;
  client_profile: {
    id: string;
    external_user_id: string;
    full_name: string;
    regulatory_mode: ClientRegulatoryMode;
    kyc_verified: boolean;
    mitc_accepted_at: string | null;
    household_context: HouseholdContext;
  } | null;
  risk_assessment: {
    id: string;
    risk_score: number;
    risk_tier: RiskProfile;
    goal_horizon_years: number;
    ips_json: Record<string, unknown>;
    expires_at: string;
  } | null;
  holdings: ExternalHoldingLot[];
  total_value_inr: number;
  target_allocation: {
    id: string;
    basket_version_id: string;
    suitability_status: SuitabilityStatus;
    tracking_error_bps: number;
    target_weights: PersonalizedTargetWeight[];
    solver_notes: Record<string, unknown>;
  } | null;
  transition_plan: {
    id: string;
    estimated_exit_load_inr: number;
    estimated_stcg_inr: number;
    estimated_ltcg_inr: number;
    tax_saved_vs_immediate_inr: number;
    status: string;
  } | null;
  scheduled_transition_legs: ScheduledTransitionLeg[];
  rail_accounts: RailAccountSummary[];
  proposals: Array<{
    id: string;
    portfolio_id: string;
    status: string;
    created_at: string;
    leg_count: number;
  }>;
  execution_orders: Array<{
    id: string;
    proposal_id: string;
    instrument_id: string;
    side: string;
    quantity_or_amount: number;
    execution_rail: ExecutionRail;
    status: string;
    external_order_id: string | null;
  }>;
}
