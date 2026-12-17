import { apiUrl } from "@/lib/basketPerformanceApi";
import type {
  BacktestMetricsResponse,
  InvestmentSimulationResponse,
  RebalanceSimulationResponse,
  RiskProfile,
  ThreeBasketSummary,
  ThreeBasketVersionSummary,
} from "@/types/threeBaskets";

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

export async function fetchThreeBaskets(): Promise<ThreeBasketSummary[]> {
  const data = await jsonFetch<{ baskets: ThreeBasketSummary[] }>("/api/v1/three-baskets");
  return data.baskets;
}

export async function fetchThreeBasketDetail(
  slug: string,
  preset?: RiskProfile
): Promise<ThreeBasketSummary> {
  const qs = preset ? `?preset=${encodeURIComponent(preset)}` : "";
  return jsonFetch<ThreeBasketSummary>(`/api/v1/three-baskets/${encodeURIComponent(slug)}${qs}`);
}

export async function simulateThreeBasketInvestment(
  slug: string,
  amountInr: number,
  riskPreset?: RiskProfile
): Promise<InvestmentSimulationResponse> {
  return jsonFetch<InvestmentSimulationResponse>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/simulate-investment`,
    {
      method: "POST",
      body: JSON.stringify({ amount_inr: amountInr, risk_preset: riskPreset ?? null }),
    }
  );
}

export async function fetchThreeBasketBacktest(
  slug: string,
  preset?: RiskProfile,
  versionId?: string
): Promise<BacktestMetricsResponse> {
  const params = new URLSearchParams();
  if (preset) params.set("preset", preset);
  if (versionId) params.set("version_id", versionId);
  const qs = params.toString() ? `?${params.toString()}` : "";
  return jsonFetch<BacktestMetricsResponse>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/backtest${qs}`,
    { method: "POST" }
  );
}

export async function simulateThreeBasketRebalance(
  slug: string,
  payload: {
    holdings_inr: Record<string, number>;
    inflow_cash_inr?: number;
    risk_preset?: RiskProfile;
    suppress_exit_load_below_inr?: number;
    tax_lots?: Array<{
      id: string;
      instrument_id: string;
      purchase_date: string;
      units: number;
      cost_basis_per_unit: number;
      remaining_units: number;
    }>;
  }
): Promise<RebalanceSimulationResponse> {
  return jsonFetch<RebalanceSimulationResponse>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/simulate-rebalance`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function fetchThreeBasketVersions(
  slug: string
): Promise<ThreeBasketVersionSummary[]> {
  const data = await jsonFetch<{ versions: ThreeBasketVersionSummary[] }>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/versions`
  );
  return data.versions;
}

export async function verifyOpsAdminKey(opsKey?: string): Promise<boolean> {
  const headers: Record<string, string> = {};
  if (opsKey) headers["X-Sikka-Ops-Key"] = opsKey;
  const res = await fetch(apiUrl("/api/v1/three-baskets/ops/verify-auth"), {
    method: "GET",
    credentials: "include",
    headers,
  });
  return res.ok;
}

export async function createThreeBasketDraft(
  slug: string,
  payload: {
    rationale: string;
    constituents?: Array<{
      instrument_id: string;
      sleeve: string;
      target_weight_bps: number;
    }>;
    csv_text?: string;
  },
  opsKey?: string
): Promise<ThreeBasketVersionSummary> {
  const data = await jsonFetch<{ version: ThreeBasketVersionSummary }>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/drafts`,
    {
      method: "POST",
      headers: opsKey ? { "X-Sikka-Ops-Key": opsKey } : undefined,
      body: JSON.stringify(payload),
    }
  );
  return data.version;
}

export async function publishThreeBasketVersion(
  slug: string,
  versionId: string,
  opsKey?: string
): Promise<ThreeBasketVersionSummary> {
  const data = await jsonFetch<{ version: ThreeBasketVersionSummary }>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/versions/${encodeURIComponent(versionId)}/publish`,
    {
      method: "POST",
      headers: opsKey ? { "X-Sikka-Ops-Key": opsKey } : undefined,
    }
  );
  return data.version;
}
