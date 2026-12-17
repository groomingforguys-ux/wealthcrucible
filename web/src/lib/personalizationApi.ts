import { apiUrl } from "@/lib/basketPerformanceApi";
import type {
  ClientRegulatoryMode,
  ExternalHoldingLot,
  HouseholdContext,
  RiskProfileResponse,
  SolveTargetResponse,
  TaxHarvestResponse,
  TransitionPlanResponse,
  XRayResponse,
} from "@/types/personalization";
import type { RiskProfile, SimulationLeg } from "@/types/threeBaskets";

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), {
    credentials: "include",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const SAMPLE_REGULAR_MF_PORTFOLIO: ExternalHoldingLot[] = [
  {
    isin: "INF879O01019",
    symbol: "PPFCF-REG",
    name: "Parag Parikh Flexi Cap Fund - Regular Growth",
    asset_class: "MF",
    plan_type: "REGULAR",
    folio_or_dp: "12345678",
    purchase_date: "2024-03-10",
    units: 10000,
    cost_basis_per_unit: 62.0,
    current_price: 82.0,
    current_value: 820000,
    ter_bps: 133,
    exit_load_days: 365,
    exit_load_bps: 200,
  },
  {
    isin: "INF204K01HY3",
    symbol: "NIPSC-REG",
    name: "Nippon India Small Cap Fund - Regular Growth",
    asset_class: "MF",
    plan_type: "REGULAR",
    folio_or_dp: "87654321",
    purchase_date: "2026-06-15",
    units: 3000,
    cost_basis_per_unit: 155.0,
    current_price: 170.0,
    current_value: 510000,
    ter_bps: 141,
    exit_load_days: 365,
    exit_load_bps: 100,
  },
  {
    isin: "INF109KA1TX4",
    symbol: "LEGACY-BLUECHIP-REG",
    name: "HDFC Top 100 Large Cap Fund - Regular Growth",
    asset_class: "MF",
    plan_type: "REGULAR",
    folio_or_dp: "55443322",
    purchase_date: "2024-01-15",
    units: 4700,
    cost_basis_per_unit: 82.0,
    current_price: 100.0,
    current_value: 470000,
    ter_bps: 165,
    exit_load_days: 365,
    exit_load_bps: 100,
  },
];

export const SAMPLE_CONCENTRATED_IT_DEMAT: ExternalHoldingLot[] = [
  {
    isin: "INE009A01021",
    symbol: "INFY",
    name: "Infosys Ltd (Employer ESOP)",
    asset_class: "EQUITY",
    plan_type: "NA",
    sector: "IT",
    folio_or_dp: "DP-12081600",
    purchase_date: "2023-05-10",
    units: 600,
    cost_basis_per_unit: 1420.0,
    current_price: 1880.0,
    current_value: 1128000,
    ter_bps: 0,
    exit_load_days: 0,
    exit_load_bps: 0,
  },
  {
    isin: "INE467B01029",
    symbol: "TCS",
    name: "Tata Consultancy Services Ltd",
    asset_class: "EQUITY",
    plan_type: "NA",
    sector: "IT",
    folio_or_dp: "DP-12081600",
    purchase_date: "2026-07-01",
    units: 200,
    cost_basis_per_unit: 3900.0,
    current_price: 4120.0,
    current_value: 824000,
    ter_bps: 0,
    exit_load_days: 0,
    exit_load_bps: 0,
  },
  {
    isin: "INE040A01034",
    symbol: "HDFCBANK",
    name: "HDFC Bank Ltd",
    asset_class: "EQUITY",
    plan_type: "NA",
    sector: "FINANCIALS",
    folio_or_dp: "DP-12081600",
    purchase_date: "2024-02-12",
    units: 310,
    cost_basis_per_unit: 1520.0,
    current_price: 1768.0,
    current_value: 548080,
    ter_bps: 0,
    exit_load_days: 0,
    exit_load_bps: 0,
  },
];

export async function uploadCasPdf(
  file: File,
  password: string,
  targetBasketSlug?: string
): Promise<{
  lot_count: number;
  lots: ExternalHoldingLot[];
  xray: XRayResponse;
}> {
  const form = new FormData();
  form.append("file", file);
  form.append("password", password);
  if (targetBasketSlug) form.append("target_basket_slug", targetBasketSlug);
  const res = await fetch(apiUrl("/api/v1/personalization/xray/upload-cas"), {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `CAS upload failed (${res.status})`);
  }
  return res.json();
}

export interface MarketSyncRun {
  id: string;
  trigger_type: "SCHEDULED_NSE" | "SCHEDULED_AMFI" | "MANUAL_OPS" | string;
  scope: "ALL" | "NSE" | "AMFI" | string;
  status: "SUCCESS" | "PARTIAL" | "FAILED" | "SKIPPED_HOLIDAY" | string;
  triggered_by: string;
  as_of_date: string | null;
  instruments_total: number;
  instruments_updated: number;
  bars_written: number;
  duration_ms: number;
  source_breakdown: Record<string, number>;
  errors: string[];
  started_at: string | null;
  finished_at: string | null;
}

export interface OpsMarketSyncStatus {
  scheduler: {
    running: boolean;
    timezone: string;
    started_at: string | null;
    last_error: string | null;
    jobs: Array<{
      id: string;
      name: string;
      schedule_ist: string;
      next_run_at: string | null;
    }>;
  };
  freshness: {
    as_of_ist: string;
    rails: Record<
      string,
      { total: number; live_synced: number; stale: number; latest_date: string | null }
    >;
    instruments: Array<{
      instrument_id: string;
      symbol: string;
      name: string;
      isin: string;
      asset_class: string;
      execution_rail: string;
      latest_price: number | null;
      latest_date: string | null;
      source: string;
      stale: boolean;
    }>;
  };
  recent_runs: MarketSyncRun[];
}

export async function fetchOpsMarketSyncStatus(opsKey?: string): Promise<OpsMarketSyncStatus> {
  return jsonFetch<OpsMarketSyncStatus>("/api/v1/three-baskets/ops/market-sync-status", {
    method: "GET",
    headers: opsKey ? { "X-Sikka-Ops-Key": opsKey } : undefined,
  });
}

export async function syncOpsMarketData(
  opsKey?: string,
  scope: "ALL" | "NSE" | "AMFI" = "ALL"
): Promise<MarketSyncRun> {
  return jsonFetch<MarketSyncRun>("/api/v1/three-baskets/ops/sync-market-data", {
    method: "POST",
    headers: opsKey ? { "X-Sikka-Ops-Key": opsKey } : undefined,
    body: JSON.stringify({ scope }),
  });
}

export async function runPortfolioXRay(payload: {
  lots: ExternalHoldingLot[];
  csv_text?: string;
  household: HouseholdContext;
}): Promise<XRayResponse> {
  return jsonFetch<XRayResponse>("/api/v1/personalization/xray", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function submitRiskProfile(
  payload: {
    external_user_id: string;
    full_name: string;
    pan: string;
    regulatory_mode: ClientRegulatoryMode;
    household: HouseholdContext;
    answers: {
      horizon_years: number;
      max_drawdown_tolerance_pct: number;
      liquidity_need_12m_pct: number;
      income_stability: "HIGH" | "MEDIUM" | "LOW";
      leverage_or_emi_pct: number;
      equity_experience_years: number;
    };
  },
  bearerToken?: string
): Promise<RiskProfileResponse> {
  return jsonFetch<RiskProfileResponse>("/api/v1/personalization/risk-profile", {
    method: "POST",
    headers: bearerToken ? { Authorization: `Bearer ${bearerToken}` } : undefined,
    body: JSON.stringify(payload),
  });
}

export async function solvePersonalizedTarget(payload: {
  client_id?: string;
  basket_slug: string;
  regulatory_mode: ClientRegulatoryMode;
  risk_score: number;
  risk_tier: RiskProfile;
  household: HouseholdContext;
  constraints: {
    capital_inr: number;
    monthly_sip_inr: number;
    excluded_isins: string[];
    excluded_sectors: string[];
    do_not_sell_isins: string[];
    max_single_weight_bps: number;
    annual_ltcg_tax_budget_inr: number;
    glide_path_target_date?: string | null;
    allow_suitability_override?: boolean;
    override_acknowledgement?: Record<string, unknown> | null;
  };
}): Promise<SolveTargetResponse> {
  return jsonFetch<SolveTargetResponse>("/api/v1/personalization/solve-target", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function computeDynamicSip(payload: {
  basket_slug: string;
  monthly_sip_inr: number;
  current_holdings_inr: Record<string, number>;
}): Promise<{ basket_slug: string; monthly_sip_inr: number; legs: SimulationLeg[] }> {
  return jsonFetch("/api/v1/personalization/dynamic-sip", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function generateTransitionPlan(payload: {
  client_id: string;
  target_allocation_id: string;
  legacy_lots: ExternalHoldingLot[];
  target_weights: SolveTargetResponse["target_weights"];
  do_not_sell_isins: string[];
  annual_ltcg_tax_budget_inr: number;
}): Promise<TransitionPlanResponse> {
  return jsonFetch<TransitionPlanResponse>("/api/v1/personalization/transition-plan", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function previewTaxHarvest(payload: {
  lots: ExternalHoldingLot[];
  ltcg_used_ytd_inr: number;
}): Promise<TaxHarvestResponse> {
  return jsonFetch<TaxHarvestResponse>("/api/v1/personalization/tax-harvest-preview", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function proposeWithConsent(
  payload: {
    client_id: string;
    basket_slug: string;
    regulatory_mode: ClientRegulatoryMode;
    kyc_verified: boolean;
    mitc_accepted: boolean;
    agreement_signed: boolean;
    legs: SimulationLeg[];
    target_weights: Record<string, number>;
  },
  bearerToken?: string
): Promise<{
  proposal_id: string;
  portfolio_id: string;
  dry_run: boolean;
  order_count: number;
}> {
  return jsonFetch("/api/v1/personalization/propose-with-consent", {
    method: "POST",
    headers: bearerToken ? { Authorization: `Bearer ${bearerToken}` } : undefined,
    body: JSON.stringify(payload),
  });
}

export async function fetchPersonalizationOpsQueue(opsKey?: string): Promise<{
  suitability_overrides: Array<{
    id: string;
    client_id: string;
    suitability_status: string;
    tracking_error_bps: number;
    solver_notes: Record<string, unknown>;
    created_at: string;
  }>;
  ips_snapshots: Array<{
    id: string;
    client_id: string;
    risk_score: number;
    risk_tier: string;
    ips_json: Record<string, unknown>;
    expires_at: string;
  }>;
  upcoming_staged_unlocks: Array<{
    id: string;
    plan_id: string;
    isin: string;
    scheduled_date: string;
    units_or_amount: number;
    estimated_gain_inr: number;
    reason: string;
    status: string;
  }>;
  webhook_events?: Array<{
    id: string;
    provider: string;
    event_id: string;
    event_type: string;
    external_order_id: string | null;
    signature_verified: boolean;
    processed_at: string;
  }>;
}> {
  return jsonFetch("/api/v1/personalization/ops/queue", {
    method: "GET",
    headers: opsKey ? { "X-Sikka-Ops-Key": opsKey } : undefined,
  });
}
