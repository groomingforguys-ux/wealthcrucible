export type AssetClass = "EQUITY" | "ETF" | "REIT" | "INVIT" | "MF";
export type ExecutionRail = "DEMAT_EXCHANGE" | "RTA_MF";
export type PlanType = "REGULAR" | "DIRECT" | "NA";
export type BasketCategory = "EQUITY" | "MULTI_ASSET" | "MF";
export type RegulatoryMode = "MFD_REGULAR" | "RIA_DIRECT" | "RA_MODEL";
export type RebalanceCadence = "QUARTERLY" | "SEMI_ANNUAL" | "DRIFT_ONLY";
export type RiskProfile = "CONSERVATIVE" | "BALANCED" | "AGGRESSIVE";
export type VersionStatus = "DRAFT" | "PUBLISHED";

export interface InstrumentMetadata {
  min_initial_amt: number;
  min_additional_amt: number;
  investment_multiples: number;
  exit_load_days: number;
  exit_load_bps: number;
  lot_size: number;
  ter_bps: number;
  is_growth_nav: boolean;
}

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
  metadata: InstrumentMetadata;
}

export interface ThreeBasketVersionSummary {
  id: string;
  basket_id: string;
  version_number: number;
  status: VersionStatus;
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
  rebalance_cadence: RebalanceCadence;
  risk_profile: RiskProfile;
  status: string;
  description: string;
  min_investment_inr: number;
  preset_weights: Record<string, Record<string, number>> | null;
  active_version: ThreeBasketVersionSummary;
}

export interface SimulationLeg {
  instrument_id: string;
  symbol: string;
  name: string;
  side: "BUY" | "SELL" | "REDEEM" | "SWITCH";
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

export interface RebalanceSimulationResponse {
  basket_slug: string;
  drift_breached: boolean;
  max_drift_bps: number;
  sleeve_drifts: Array<{
    sleeve: string;
    current_bps: number;
    target_bps: number;
    drift_bps: number;
    breached: boolean;
  }>;
  estimated_exit_load_inr: number;
  tax_warnings: string[];
  legs: SimulationLeg[];
}
