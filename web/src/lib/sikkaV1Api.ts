export type SikkaV1BasketId = "aggressive" | "balanced" | "conservative";

export type SikkaV1SleeveId =
  | "core_equity"
  | "small_cap_satellite"
  | "ballast"
  | "real_assets"
  | "diversifier"
  | "yield";

export interface SikkaV1Sleeve {
  id: SikkaV1SleeveId;
  label: string;
  weight_pct: number;
}

export interface SikkaV1Factor {
  id: "value" | "growth" | "quality" | "momentum" | "low_volatility";
  label: string;
  weight_pct: number;
}

export interface SikkaV1Basket {
  id: SikkaV1BasketId;
  name: string;
  purpose: string;
  equity_target_pct: number;
  equity_target_is_approximate: boolean;
  look_through_equity_pct: number;
  look_through_equity_is_approximate: boolean;
  typical_holding_period_years_min: number;
  typical_holding_period_label: string;
  drawdown_expectation: {
    severity: string;
    description: string;
    numeric_pct: null;
  };
  sleeves: SikkaV1Sleeve[];
  factors: SikkaV1Factor[];
  rebalancing: {
    formal_rebalance_cadence: string;
    full_review_cadence: string;
    check_cadence: string;
    cash_flow_cadence: string;
    default_sleeve_band_pct_points: number | null;
    equity_band_pct_points: number;
    equity_band_is_hard: boolean;
    sleeve_band_overrides_pct_points: Partial<Record<SikkaV1SleeveId, number>>;
    special_rules: string[];
  };
  concentration_caps: {
    single_sector_pct: number;
    supersector_pct: number;
    max_pair_overlap_pct: number;
  };
  fund_count: number;
}

export interface SikkaV1BasketsResponse {
  schema_version: string;
  methodology_version: string;
  document_date: string;
  weights_as_of: string;
  baskets: SikkaV1Basket[];
  disclosure_note: string;
  language_note: string;
}

export interface SikkaV1FunnelResponse {
  counts: number[];
  labels: string[];
  approximate_stages: number[];
  note: string;
  display_counts: string[];
}

export interface SikkaV1Gate {
  gate: number;
  id: string;
  label: string;
  question: string;
  count_display: string;
  failure_mode_caught: string;
  status: string;
  approximate: boolean;
}

export interface SikkaV1GatesResponse {
  gates: SikkaV1Gate[];
}

async function apiJson<T>(url: string): Promise<T> {
  const response = await fetch(url, {
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Sikka V1 request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export function fetchSikkaV1Baskets(): Promise<SikkaV1BasketsResponse> {
  return apiJson("/api/v1/sikka/baskets");
}

export function fetchSikkaV1Funnel(): Promise<SikkaV1FunnelResponse> {
  return apiJson("/api/v1/sikka/funnel");
}

export function fetchSikkaV1Gates(): Promise<SikkaV1GatesResponse> {
  return apiJson("/api/v1/sikka/gates");
}
