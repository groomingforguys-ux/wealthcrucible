/**
 * Base URL of the FastAPI backend.
 *
 * Local development falls back to http://localhost:8000. On AWS set
 * NEXT_PUBLIC_API_BASE_URL (e.g. https://sikkawealth.com) at build time.
 */
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "";

/** Join an API path with the configured backend origin. */
export function apiUrl(path: string): string {
  return `${API_BASE_URL.replace(/\/+$/, "")}${path}`;
}

export interface BasketPerformanceResponse {
  basket_id: string;
  basket_name: string;
  risk_profile: string;
  generated_at: string;
  pre_inception_mode: string;
  methodology_note: string;
  inception_transitions: Array<{
    fund_id: string;
    fund_name: string;
    inception_date: string;
    transition_date: string;
    sleeve: string;
    target_weight_pct: number;
  }>;
  equity_curve: Array<{
    date: string;
    value: number;
  }>;
  drawdown_series: Array<{
    date: string;
    drawdown_pct: number;
  }>;
  rebalance_log: Array<{
    date: string;
    trigger: string;
    pre_weights_pct: Record<string, number>;
    post_weights_pct: Record<string, number>;
    turnover_pct: number;
    traded_value_inr: number;
    transaction_cost_inr: number;
    exit_load_inr: number;
    total_cost_inr: number;
    max_sleeve_drift_pp: number;
  }>;
  summary_metrics: {
    basket_id: string;
    basket_name: string;
    risk_profile: string;
    start_date: string;
    end_date: string;
    initial_capital_inr: number;
    final_value_inr: number;
    total_return_pct: number;
    cagr_pct: number;
    annualized_volatility_pct: number;
    max_drawdown_pct: number;
    sharpe: number;
    sortino: number;
    rolling_1y_cagr_pct: number;
    rolling_3y_cagr_pct: number;
    rebalance_count: number;
    total_cost_inr: number;
    data_start: string;
  };
  windows: {
    "1Y"?: {
      window: string;
      start_date: string;
      end_date: string;
      return_pct: number;
      max_drawdown_pct: number;
    };
    "3Y"?: {
      window: string;
      start_date: string;
      end_date: string;
      return_pct: number;
      max_drawdown_pct: number;
    };
    "5Y"?: {
      window: string;
      start_date: string;
      end_date: string;
      return_pct: number;
      max_drawdown_pct: number;
    };
  };
}

async function apiJson<T>(url: string): Promise<T> {
  const response = await fetch(url, {
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Basket performance request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export function fetchBasketPerformance(basketId: string): Promise<BasketPerformanceResponse> {
  // Map user-friendly names to internal API basket IDs
  const BASKET_MAP: Record<string, string> = {
    aggressive: "aggressive",
    balanced: "balanced",
    conservative: "conservative",
  };
  
  const mappedId = BASKET_MAP[basketId.toLowerCase()] || basketId.toLowerCase();
  return apiJson(apiUrl(`/api/v1/baskets/${mappedId}/performance`));
}

export function formatINR(amount: number): string {
  return `₹${Math.round(amount).toLocaleString("en-IN")}`;
}

export function formatPct(value: number, decimals = 2): string {
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(decimals)}%`;
}