import { apiUrl } from "@/lib/basketPerformanceApi";

export type CanonicalBasketId = "aggressive" | "balanced" | "conservative";

export type CanonicalSleeveId =
  | "core_equity"
  | "small_cap_satellite"
  | "ballast"
  | "real_assets"
  | "diversifier"
  | "yield";

export type ExecutionRail = "MF_AMFI" | "DEMAT_EXCHANGE";

export type TaxRegime =
  | "EQUITY_112A"
  | "NON_EQUITY_FOF_24M"
  | "SPECIFIED_DEBT_50AA"
  | "LISTED_INVIT_12M";

export interface CanonicalBasketInstrument {
  id: string;
  name: string;
  sleeve: CanonicalSleeveId;
  sleeve_label: string;
  weight_pct: number;
  amfi_code: number | null;
  nse_symbol: string | null;
  rail: ExecutionRail;
  tax_regime: TaxRegime;
  inception_date: string;
}

export interface CanonicalBasketSleeve {
  id: CanonicalSleeveId;
  label: string;
  weight_pct: number;
}

export interface CanonicalBasketSummary {
  id: CanonicalBasketId;
  name: string;
  purpose: string;
  equity_target_pct: number;
  typical_holding_period_years_min: number;
  rebalance_cadence: "annual" | "quarterly" | "monthly";
  drift_band_pct_points: number;
  total_weight_pct: number;
  sleeves: CanonicalBasketSleeve[];
  instruments: CanonicalBasketInstrument[];
}

export interface CanonicalBasketsResponse {
  schema_version: string;
  methodology_version: string;
  as_of: string;
  baskets: CanonicalBasketSummary[];
  tax_metadata: Record<string, Record<string, unknown>>;
  disclosure: string;
}

export interface StressTestWindow {
  id: string;
  label: string;
  start_date: string;
  end_date: string;
  available: boolean;
  return_pct: number | null;
  max_drawdown_pct: number | null;
  annualized_volatility_pct: number | null;
  effective_coverage_pct: number;
}

export interface ReweightedPeriod {
  start_date: string;
  end_date: string;
  effective_coverage_pct: number;
  active_instruments: string[];
  missing_instruments: string[];
}

export interface CanonicalBacktestResponse {
  schema_version: string;
  basket_id: CanonicalBasketId;
  basket_name: string;
  start_date: string;
  end_date: string;
  initial_capital_inr: number;
  final_value_inr: number;
  risk_free_rate_pct: number;
  risk_free_source: string;
  effective_coverage_pct: number;
  min_coverage_pct: number;
  latest_coverage_pct: number;
  reweighted_periods: ReweightedPeriod[];
  rebalance_count: number;
  total_cost_inr: number;
  metrics: {
    total_return_pct: number;
    cagr_pct: number;
    annualized_volatility_pct: number;
    max_drawdown_pct: number;
    sharpe: number;
    rolling_1y_return_pct: {
      latest_pct: number;
      mean_pct: number;
      min_pct: number;
      max_pct: number;
    } | null;
    rolling_3y_return_pct: {
      latest_pct: number;
      mean_pct: number;
      min_pct: number;
      max_pct: number;
    } | null;
  };
  stress_tests: StressTestWindow[];
  equity_curve: Array<{ date: string; value: number }>;
  drawdown_series: Array<{ date: string; drawdown_pct: number }>;
  disclosure: string;
}

export async function fetchCanonicalBaskets(): Promise<CanonicalBasketsResponse> {
  const response = await fetch(apiUrl("/api/baskets"), {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Failed to load baskets (${response.status})`);
  }
  return response.json() as Promise<CanonicalBasketsResponse>;
}

export async function fetchCanonicalBacktest(
  basketId: CanonicalBasketId,
  options?: { startDate?: string; endDate?: string; initialCapitalInr?: number }
): Promise<CanonicalBacktestResponse> {
  const response = await fetch(apiUrl("/api/baskets/backtest"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify({
      basket_id: basketId,
      start_date: options?.startDate ?? null,
      end_date: options?.endDate ?? null,
      initial_capital_inr: options?.initialCapitalInr ?? 1_000_000,
    }),
  });
  if (!response.ok) {
    throw new Error(`Failed to run backtest (${response.status})`);
  }
  return response.json() as Promise<CanonicalBacktestResponse>;
}
