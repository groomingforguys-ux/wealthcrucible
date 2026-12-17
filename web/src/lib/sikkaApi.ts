export type PublicBasketId = "SHIELD" | "CORE" | "EDGE";
export type BillingCycle = "QUARTERLY" | "ANNUAL";
export type RebalanceGoal = "MAINTAIN" | "PROTECT" | "CASH_FLOW" | "TAX_AWARE" | "GROWTH";

export interface CyclePayableQuote {
  billing_cycle: BillingCycle;
  base_amount_inr: number;
  gst_rate_pct: number;
  gst_amount_inr: number;
  total_payable_inr: number;
  sebi_cap_compliant: boolean;
}

export interface ClientExactPricingQuote {
  capital_inr: number;
  plan_type: string;
  currency: string;
  quarterly: CyclePayableQuote;
  annual: CyclePayableQuote;
  regulatory_note: string;
}

export interface PublicBasketWindow {
  start_date: string | null;
  end_date: string | null;
  cagr_pct: number | null;
  total_return_pct: number | null;
  benchmark_cagr_pct: number | null;
  benchmark_total_return_pct: number | null;
  alpha_vs_nifty50_pct: number | null;
  rebalance_alpha_pct: number | null;
  sharpe_ratio: number | null;
  sortino_ratio: number | null;
  max_drawdown_pct: number | null;
  rebalance_count: number | null;
  chart: {
    dates: string[];
    basket: number[];
    nifty50: number[];
  };
}

export interface PublicBasketSpec {
  basket: PublicBasketId;
  name: string;
  tagline: string;
  risk_profile: string;
  min_investment_inr: number;
  benchmark: string;
  metrics: Record<string, number>;
  sector_allocation: Array<{ sector: string; weight_pct: number }>;
  security_count: number;
  hints: string[];
  rebalance_rules: {
    cadence: string;
    trigger: string;
    basis: string;
  };
  methodology: string;
  backtest_windows: Record<string, PublicBasketWindow>;
  pricing: ClientExactPricingQuote;
  ip_redacted: boolean;
}

export interface PersonalizedPreviewResponse {
  blueprint_id: string;
  ip_redacted: true;
  offering: string;
  operating_framework: string;
  suitability: {
    risk_profile: string;
    capacity_score: number;
    tolerance_score: number;
    gates_applied: string[];
    review_due_on: string;
  };
  policy: {
    policy_id: string;
    goal: string;
    rebalance_method: string;
    optimizer: string;
    drift_corridor_pct: number;
    rebalance_interval_days: number;
    rationale: string;
  };
  allocation: {
    equity_pct: number;
    debt_pct: number;
    gold_pct: number;
    equity_inr: number;
    debt_inr: number;
    gold_inr: number;
  };
  sector_breakdown: Array<{ sector: string; weight_pct: number }>;
  security_count: number;
  backtest: {
    status: string;
    windows?: Record<
      string,
      {
        cagr_pct?: number;
        total_return_pct?: number;
        benchmark_cagr_pct?: number;
        sharpe_ratio?: number;
        sortino_ratio?: number;
        max_drawdown_pct?: number;
        rebalance_events?: number;
        equity_curve?: Array<{ date: string; portfolio: number; benchmark?: number }>;
      }
    >;
  } | null;
  pricing: ClientExactPricingQuote;
  disclaimers: string[];
}

export interface UnlockedBlueprintResponse {
  blueprint_id: string;
  client_id: string;
  plan_type: string;
  capital_inr: number;
  is_unlocked: boolean;
  target_weights: Record<string, number>;
  proposal: {
    proposal_id: string;
    drift_pct: number;
    proposed_trades: Array<{
      ticker: string;
      side: "BUY" | "SELL";
      shares: number;
      price: number;
      trade_value: number;
      reason: string;
    }>;
  };
  policy: PersonalizedPreviewResponse["policy"];
  sector_breakdown: Array<{ sector: string; weight_pct: number }>;
}

export interface UnlockedBasketResponse {
  basket: PublicBasketId;
  client_id: string;
  capital_inr: number;
  is_unlocked: boolean;
  price_source: string;
  holdings: Array<{
    ticker: string;
    name: string;
    sector: string;
    weight_pct: number;
    cmp_inr: number;
    suggested_shares: number;
    allocated_inr: number;
  }>;
}

/**
 * Base URL of the FastAPI backend.
 *
 * Local development falls back to http://localhost:8000. On AWS set
 * NEXT_PUBLIC_API_BASE_URL (e.g. https://sikkawealth.com) at build time.
 */
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

/** Join an API path with an optional backend origin (defaults to same-origin relative path). */
export function apiUrl(path: string, baseUrl?: string): string {
  const base = (baseUrl ?? "").replace(/\/+$/, "");
  return `${base}${path}`;
}

async function apiJson<T>(url: string, init?: RequestInit): Promise<T> {
  const target =
    url.startsWith("/") && process.env.NEXT_PUBLIC_API_BASE_URL
      ? apiUrl(url, process.env.NEXT_PUBLIC_API_BASE_URL)
      : url;
  const res = await fetch(target, {
    credentials: "include",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}

export function formatINR(amount: number): string {
  return `₹${Math.round(amount).toLocaleString("en-IN")}`;
}

export async function fetchPublicBaskets(capitalInr = 1_500_000): Promise<{
  capital_inr: number;
  baskets: PublicBasketSpec[];
  disclaimers: string[];
}> {
  return apiJson(`/api/v1/crucible/public-baskets?capital_inr=${Math.round(capitalInr)}`);
}

export async function fetchPublicBasketDetail(
  basket: PublicBasketId,
  capitalInr = 1_500_000
): Promise<PublicBasketSpec> {
  return apiJson(`/api/v1/crucible/public-baskets/${basket}?capital_inr=${Math.round(capitalInr)}`);
}

export async function previewPersonalizedPortfolio(payload: {
  age: string;
  income: string;
  buffer: string;
  horizon: string;
  reflex: string;
  objective: string;
  knowledge: string;
  dependents: string;
  capital: number;
  broker: string;
  excluded_sectors: string[];
  excluded_tickers: string[];
  goal: RebalanceGoal;
  horizon_years: number;
  prefer_tax_harvest: boolean;
}): Promise<PersonalizedPreviewResponse> {
  return apiJson("/api/v1/crucible/custom-portfolio/preview", {
    method: "POST",
    body: JSON.stringify({
      ...payload,
      client_consent: true,
      run_backtest: true,
    }),
  });
}

export async function requestClientOtp(phone: string): Promise<{
  status: string;
  phone: string;
  message: string;
}> {
  return apiJson("/api/v1/pipeline/auth/request-otp", {
    method: "POST",
    body: JSON.stringify({ phone }),
  });
}

export async function verifyClientOtp(phone: string, otp: string): Promise<{
  status: string;
  client_id: string;
  session_token: string;
  phone_masked: string;
}> {
  return apiJson("/api/v1/pipeline/auth/verify-otp", {
    method: "POST",
    body: JSON.stringify({ phone, otp }),
  });
}

export async function fetchCurrentClient(): Promise<{
  client_id: string;
  phone_masked: string;
  pipeline_phase: string;
  subscription: {
    subscription_id: string;
    plan_type: string;
    billing_cycle: BillingCycle;
    status: string;
    active_blueprint_id: string | null;
  } | null;
} | null> {
  try {
    return await apiJson("/api/v1/pipeline/me");
  } catch {
    return null;
  }
}

export async function createPaymentOrder(
  payload: {
    plan_type: "SHIELD" | "CORE" | "EDGE" | "PERSONALIZED";
    billing_cycle: BillingCycle;
    capital_inr: number;
    blueprint_id?: string | null;
  },
  token?: string
): Promise<{
  order_id: string;
  gateway_provider: string;
  gateway_order_id: string;
  base_amount_inr: number;
  gst_amount_inr: number;
  total_amount_inr: number;
  status: string;
  checkout: Record<string, unknown>;
}> {
  return apiJson("/api/v1/billing/orders", {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    body: JSON.stringify(payload),
  });
}

export async function verifyPaymentOrder(
  payload: {
    gateway_order_id: string;
    gateway_payment_id: string;
    gateway_signature: string;
  },
  token?: string
): Promise<{
  status: string;
  order_id: string;
  subscription_id: string | null;
  invoice_number: string | null;
  blueprint_id: string | null;
}> {
  return apiJson("/api/v1/billing/verify", {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    body: JSON.stringify(payload),
  });
}

export async function fetchUnlockedBlueprint(
  blueprintId: string,
  token?: string
): Promise<UnlockedBlueprintResponse> {
  return apiJson(`/api/v1/crucible/blueprint/${blueprintId}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
}

export async function fetchUnlockedBasket(
  basket: PublicBasketId,
  capitalInr: number,
  token?: string
): Promise<UnlockedBasketResponse> {
  return apiJson(`/api/v1/crucible/baskets/${basket}/unlocked?capital_inr=${Math.round(capitalInr)}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
}

// ─── Portfolio Builder & Rebalancer ────────────────────────────────────────────

export interface PortfolioBuildRequest {
  goal: string;
  horizon_years: number;
  risk_appetite: "conservative" | "moderate" | "aggressive";
  lump_sum: number;
  monthly_sip: number;
  mf_only?: boolean;
}

export interface SleeveAllocation {
  sleeve: string;
  target_weight_pct: number;
  lump_sum_inr: number;
  monthly_sip_inr: number;
  execution_rail?: string;
}

export interface PortfolioBuildResponse {
  base_basket: "CONSERVATIVE" | "BALANCED" | "AGGRESSIVE";
  horizon_adjustment: string;
  equity_pct: number;
  look_through_equity_pct?: number;
  debt_pct: number;
  gold_pct: number;
  total_capital_inr: number;
  total_monthly_sip_inr: number;
  sleeves: SleeveAllocation[];
  rail_adjustments?: string[];
  disclaimer: string;
}

export async function buildPortfolio(
  payload: PortfolioBuildRequest,
  baseUrl?: string
): Promise<PortfolioBuildResponse> {
  return apiJson(apiUrl("/api/v1/portfolio/build", baseUrl), {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface HoldingInput {
  symbol: string;
  units: number;
  avg_cost: number;
  current_price: number;
}

export interface RebalanceRequest {
  target_weights: Record<string, number>;
  current_holdings: HoldingInput[];
  drift_band_pct: number;
  incoming_sip: number;
}

export interface RebalanceOrder {
  symbol: string;
  action: "BUY" | "SELL";
  amount_inr: number;
  units: number;
  current_weight_pct: number;
  target_weight_pct: number;
  tax_lock_deferred?: boolean;
  days_to_ltcg?: number;
}

export interface RebalanceResponse {
  needs_rebalance: boolean;
  orders: RebalanceOrder[];
  post_rebalance_weights: Record<string, number>;
  total_portfolio_value: number;
  cash_deployed_inr: number;
  cash_remaining_inr: number;
  estimated_turnover_pct: number;
  estimated_cost_bps: number;
  drift_details: Record<string, {
    current_weight_pct: number;
    target_weight_pct: number;
    drift_pct: number;
    within_band: boolean;
  }>;
}

export async function computeRebalance(
  payload: RebalanceRequest,
  baseUrl?: string
): Promise<RebalanceResponse> {
  return apiJson(apiUrl("/api/v1/portfolio/rebalance", baseUrl), {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
