import { Platform } from 'react-native';
import {
  ActivityEvent,
  BasketSpec,
  PerformancePoint,
  PortfolioHolding,
  RebalanceProposal,
  RebalanceTrade,
  StressScenario,
  TaxHarvestLot,
} from '../types';

export const API_BASE: string =
  process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/+$/, '') ||
  process.env.EXPO_PUBLIC_API_BASE?.replace(/\/+$/, '') ||
  (Platform.OS === 'web' ? '' : 'https://sikkawealth.com');

export class ApiServiceError extends Error {
  status: number;
  code?: string;
  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = 'ApiServiceError';
    this.status = status;
    this.code = code;
  }
}

const DEFAULT_TIMEOUT_MS = 5000;

let _sessionToken: string | null = null;

export function setSessionToken(token: string | null): void {
  _sessionToken = token;
}

export function getSessionToken(): string | null {
  return _sessionToken;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      credentials: 'include',
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(_sessionToken ? { Authorization: `Bearer ${_sessionToken}` } : {}),
        ...(init?.headers || {}),
      },
      signal: controller.signal,
    });
    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      if (res.status === 503 && errBody?.code === 'DB_UNAVAILABLE') {
        throw new ApiServiceError(
          'Service temporarily unavailable while reconnecting to the portfolio database.',
          503,
          'DB_UNAVAILABLE'
        );
      }
      throw new ApiServiceError(
        errBody.detail || errBody.message || `HTTP ${res.status}`,
        res.status,
        errBody.code
      );
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export const INITIAL_HOLDINGS: PortfolioHolding[] = [
  {
    ticker: 'SHRIRAMFIN',
    name: 'Shriram Finance',
    sleeve: 'Quality Equity',
    shares: 48,
    avgBuyPrice: 2670,
    currentPrice: 3052,
    targetWeightPct: 8.0,
    actualWeightPct: 9.5,
    ltcgPct: 78,
    stcgPct: 22,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'BAJAJ-AUTO',
    name: 'Bajaj Auto Ltd',
    sleeve: 'Quality Equity',
    shares: 15,
    avgBuyPrice: 8240,
    currentPrice: 9600,
    targetWeightPct: 7.2,
    actualWeightPct: 9.3,
    ltcgPct: 84,
    stcgPct: 16,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'ICICIBANK',
    name: 'ICICI Bank Ltd',
    sleeve: 'Quality Equity',
    shares: 84,
    avgBuyPrice: 1095,
    currentPrice: 1300,
    targetWeightPct: 8.5,
    actualWeightPct: 7.1,
    ltcgPct: 90,
    stcgPct: 10,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'TCS',
    name: 'Tata Consultancy Services',
    sleeve: 'Quality Equity',
    shares: 24,
    avgBuyPrice: 3780,
    currentPrice: 4160,
    targetWeightPct: 6.5,
    actualWeightPct: 6.5,
    ltcgPct: 100,
    stcgPct: 0,
    lockedOut: true,
    depository: 'Direct Demat',
  },
  {
    ticker: 'HDFCBANK',
    name: 'HDFC Bank Ltd',
    sleeve: 'Quality Equity',
    shares: 58,
    avgBuyPrice: 1510,
    currentPrice: 1715,
    targetWeightPct: 7.5,
    actualWeightPct: 6.4,
    ltcgPct: 72,
    stcgPct: 28,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'BHARTIARTL',
    name: 'Bharti Airtel Ltd',
    sleeve: 'Quality Equity',
    shares: 54,
    avgBuyPrice: 1390,
    currentPrice: 1665,
    targetWeightPct: 6.0,
    actualWeightPct: 5.8,
    ltcgPct: 65,
    stcgPct: 35,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'LT',
    name: 'Larsen & Toubro',
    sleeve: 'Quality Equity',
    shares: 23,
    avgBuyPrice: 3320,
    currentPrice: 3680,
    targetWeightPct: 5.5,
    actualWeightPct: 5.5,
    ltcgPct: 80,
    stcgPct: 20,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'SUNPHARMA',
    name: 'Sun Pharmaceutical',
    sleeve: 'Quality Equity',
    shares: 41,
    avgBuyPrice: 1580,
    currentPrice: 1840,
    targetWeightPct: 5.0,
    actualWeightPct: 4.9,
    ltcgPct: 74,
    stcgPct: 26,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'TITAN',
    name: 'Titan Company Ltd',
    sleeve: 'Quality Equity',
    shares: 21,
    avgBuyPrice: 3190,
    currentPrice: 3480,
    targetWeightPct: 4.8,
    actualWeightPct: 4.7,
    ltcgPct: 60,
    stcgPct: 40,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'GOLDBEES',
    name: 'Nippon India Gold ETF',
    sleeve: 'Sovereign Gold',
    shares: 3420,
    avgBuyPrice: 56,
    currentPrice: 66,
    targetWeightPct: 14.0,
    actualWeightPct: 14.6,
    ltcgPct: 88,
    stcgPct: 12,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'SGBFEB32IV',
    name: 'Sovereign Gold Bond 2032',
    sleeve: 'Sovereign Gold',
    shares: 21,
    avgBuyPrice: 6420,
    currentPrice: 7620,
    targetWeightPct: 11.0,
    actualWeightPct: 10.4,
    ltcgPct: 100,
    stcgPct: 0,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'LIQUIDBEES',
    name: 'Nippon Liquid BeES ETF',
    sleeve: 'Short Debt',
    shares: 115,
    avgBuyPrice: 1000,
    currentPrice: 1002,
    targetWeightPct: 7.5,
    actualWeightPct: 7.5,
    ltcgPct: 55,
    stcgPct: 45,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'SDL2027ETF',
    name: 'Bharat Bond 2027 SDL',
    sleeve: 'Short Debt',
    shares: 68,
    avgBuyPrice: 1045,
    currentPrice: 1110,
    targetWeightPct: 5.0,
    actualWeightPct: 4.9,
    ltcgPct: 92,
    stcgPct: 8,
    lockedOut: false,
    depository: 'Direct Demat',
  },
  {
    ticker: 'GILT5YBEES',
    name: '5-Year G-Sec Sovereign ETF',
    sleeve: 'Short Debt',
    shares: 720,
    avgBuyPrice: 55,
    currentPrice: 61,
    targetWeightPct: 3.5,
    actualWeightPct: 2.9,
    ltcgPct: 68,
    stcgPct: 32,
    lockedOut: false,
    depository: 'Direct Demat',
  },
];

export const INITIAL_ACTIVITY: ActivityEvent[] = [
  {
    id: 'act-1',
    title: 'Auto-Rebalance · CORE',
    subtitle: '6 whole-share orders filled',
    amountINR: 84200,
    dateLabel: '28 Nov 2026',
    monthGroup: 'November 2026',
    kind: 'rebalance',
    status: 'Filled',
  },
  {
    id: 'act-2',
    title: 'Dividend · TCS',
    subtitle: 'Direct bank credit · 24 shares',
    amountINR: 2880,
    dateLabel: '19 Nov 2026',
    monthGroup: 'November 2026',
    kind: 'dividend',
    status: 'Credited',
  },
  {
    id: 'act-3',
    title: 'SIP Deployed',
    subtitle: 'Routed to underweight sleeves',
    amountINR: 50000,
    dateLabel: '05 Nov 2026',
    monthGroup: 'November 2026',
    kind: 'sip',
    status: 'Filled',
  },
  {
    id: 'act-4',
    title: 'Sec 112A Harvest · HDFCBANK',
    subtitle: 'Tax-free LTCG cost-basis reset',
    amountINR: 31400,
    dateLabel: '18 Oct 2026',
    monthGroup: 'October 2026',
    kind: 'harvest',
    status: 'Settled',
  },
  {
    id: 'act-5',
    title: 'SIP Deployed',
    subtitle: 'Routed to Sovereign Gold & Debt',
    amountINR: 50000,
    dateLabel: '05 Oct 2026',
    monthGroup: 'October 2026',
    kind: 'sip',
    status: 'Filled',
  },
];

export const PERFORMANCE_SERIES: Record<'1M' | '6M' | '1Y' | 'ALL', PerformancePoint[]> = {
  '1M': [
    { dateLabel: '03 Nov', valueINR: 1492400, niftyValueINR: 1481000 },
    { dateLabel: '08 Nov', valueINR: 1501200, niftyValueINR: 1486500 },
    { dateLabel: '13 Nov', valueINR: 1510800, niftyValueINR: 1492000 },
    { dateLabel: '18 Nov', valueINR: 1504600, niftyValueINR: 1484200 },
    { dateLabel: '23 Nov', valueINR: 1522900, niftyValueINR: 1498900 },
    { dateLabel: '28 Nov', valueINR: 1534100, niftyValueINR: 1506400 },
    { dateLabel: '02 Dec', valueINR: 1542800, niftyValueINR: 1512000 },
  ],
  '6M': [
    { dateLabel: 'Jun 26', valueINR: 1384000, niftyValueINR: 1362000 },
    { dateLabel: 'Jul 26', valueINR: 1412500, niftyValueINR: 1384000 },
    { dateLabel: 'Aug 26', valueINR: 1439000, niftyValueINR: 1401500 },
    { dateLabel: 'Sep 26', valueINR: 1468200, niftyValueINR: 1429000 },
    { dateLabel: 'Oct 26', valueINR: 1495400, niftyValueINR: 1446000 },
    { dateLabel: 'Nov 26', valueINR: 1524600, niftyValueINR: 1471200 },
    { dateLabel: '02 Dec', valueINR: 1542800, niftyValueINR: 1489500 },
  ],
  '1Y': [
    { dateLabel: 'Dec 25', valueINR: 1300000, niftyValueINR: 1300000 },
    { dateLabel: 'Feb 26', valueINR: 1328400, niftyValueINR: 1312000 },
    { dateLabel: 'Apr 26', valueINR: 1364900, niftyValueINR: 1336500 },
    { dateLabel: 'Jun 26', valueINR: 1384000, niftyValueINR: 1351000 },
    { dateLabel: 'Aug 26', valueINR: 1439000, niftyValueINR: 1389000 },
    { dateLabel: 'Oct 26', valueINR: 1495400, niftyValueINR: 1424000 },
    { dateLabel: '02 Dec', valueINR: 1542800, niftyValueINR: 1456000 },
  ],
  ALL: [
    { dateLabel: '2023', valueINR: 980000, niftyValueINR: 980000 },
    { dateLabel: '2024', valueINR: 1142000, niftyValueINR: 1096000 },
    { dateLabel: '2025', valueINR: 1300000, niftyValueINR: 1218000 },
    { dateLabel: 'H1 26', valueINR: 1398000, niftyValueINR: 1294000 },
    { dateLabel: 'Q3 26', valueINR: 1474000, niftyValueINR: 1352000 },
    { dateLabel: '02 Dec', valueINR: 1542800, niftyValueINR: 1396000 },
  ],
};

export const INITIAL_REBALANCE_PROPOSAL: RebalanceProposal = {
  id: 'REB-2026-1202',
  strategyName: 'Sikka CORE',
  driftBeforePct: 3.8,
  driftAfterPct: 0.2,
  netCashNeededINR: 0,
  sttAndChargesINR: 148,
  taxImpactINR: 0,
  taxNote: 'Sec 112A',
  broker: 'Direct Demat',
  trades: [
    {
      side: 'SELL',
      ticker: 'BAJAJ-AUTO',
      name: 'Bajaj Auto Ltd',
      shares: 4,
      priceINR: 9600,
      valueINR: 38400,
      reason: 'Trimmed overweight +2.1%',
    },
    {
      side: 'SELL',
      ticker: 'SHRIRAMFIN',
      name: 'Shriram Finance',
      shares: 7,
      priceINR: 3052,
      valueINR: 21364,
      reason: 'Trimmed overweight +1.5%',
    },
    {
      side: 'BUY',
      ticker: 'ICICIBANK',
      name: 'ICICI Bank Ltd',
      shares: 12,
      priceINR: 1300,
      valueINR: 15600,
      reason: 'Restored target sleeve weight',
    },
    {
      side: 'BUY',
      ticker: 'HDFCBANK',
      name: 'HDFC Bank Ltd',
      shares: 9,
      priceINR: 1715,
      valueINR: 15435,
      reason: 'Closed banking underweight',
    },
    {
      side: 'BUY',
      ticker: 'SGBFEB32IV',
      name: 'Sovereign Gold Bond 2032',
      shares: 2,
      priceINR: 7620,
      valueINR: 15240,
      reason: 'Cushion hedge alignment',
    },
    {
      side: 'BUY',
      ticker: 'GILT5YBEES',
      name: '5-Year G-Sec Sovereign ETF',
      shares: 220,
      priceINR: 61,
      valueINR: 13420,
      reason: 'Short-duration stability top-up',
    },
  ],
};

export const CURATED_BASKETS: BasketSpec[] = [
  {
    id: 'SHIELD',
    name: 'Sikka SHIELD',
    targetProfilePct: 11.2,
    riskTag: 'Low Volatility',
    allocationSummary: 'Debt 45% / Gold 25% / Large Cap 30%',
    guardrailSummary: '-6.5% Drawdown Guardrail',
    cadence: 'Monthly / ±2.5% Drift',
    allocation: { equity: 30, gold: 25, debt: 45 },
    rules: [
      'Capped at 8% maximum single-stock weight',
      '45% sovereign G-Sec & AAA short-duration debt anchor',
      'Automatic Sec 112A tax-free harvesting before Mar 31',
    ],
  },
  {
    id: 'CORE',
    name: 'Sikka CORE',
    targetProfilePct: 18.4,
    riskTag: 'Wealth Compounder',
    allocationSummary: 'Quality Large Cap 60% / Mid-Cap 30% / Liquid 10%',
    guardrailSummary: 'Quarterly / ±3.5% Drift',
    cadence: 'Quarterly / ±3.5% Drift',
    allocation: { equity: 60, gold: 25, debt: 15 },
    rules: [
      'Whole-share allocation engine with zero fractional cash drag',
      'Self-funded drift trims before deploying fresh capital',
      'Held in your own Demat with zero lock-in',
    ],
  },
  {
    id: 'EDGE',
    name: 'Sikka EDGE',
    targetProfilePct: 24.6,
    riskTag: 'Asymmetric Alpha',
    allocationSummary: 'Momentum Leaders 65% / Breakout 25% / Cash 10%',
    guardrailSummary: 'Regime-Adaptive',
    cadence: 'Bi-Weekly / Regime-Adaptive',
    allocation: { equity: 80, gold: 10, debt: 10 },
    rules: [
      'Dynamic cash sweep increases when India VIX crosses 22',
      'Concentrated top-quartile earnings momentum leaders',
      'Strict trailing volatility stop-bands per sector',
    ],
  },
];

export const INITIAL_TAX_LOTS: TaxHarvestLot[] = [
  {
    id: 'lot-tcs',
    ticker: 'TCS',
    name: 'Tata Consultancy Services',
    heldDays: 382,
    shares: 18,
    gainINR: 24800,
    taxSavedINR: 3100,
    estSttINR: 62,
    harvested: false,
  },
  {
    id: 'lot-icici',
    ticker: 'ICICIBANK',
    name: 'ICICI Bank Ltd',
    heldDays: 415,
    shares: 34,
    gainINR: 17600,
    taxSavedINR: 2200,
    estSttINR: 44,
    harvested: false,
  },
];

export const STRESS_SCENARIOS: StressScenario[] = [
  {
    id: 'nifty-15',
    label: 'Nifty -15% Shock',
    headline: 'Broad equity selloff across large & mid-caps',
    portfolioImpactPct: -8.4,
    portfolioImpactINR: -129600,
    niftyImpactPct: -15.0,
    cushionSleeve: 'Sovereign Gold & Short Debt',
    cushionNote: '40% defensive allocation absorbs 44% of benchmark drawdown.',
  },
  {
    id: 'brent-110',
    label: 'Brent Crude $110/bbl',
    headline: 'Oil spike & imported inflation pressure',
    portfolioImpactPct: -5.9,
    portfolioImpactINR: -91025,
    niftyImpactPct: -11.2,
    cushionSleeve: 'Gold ETF & Upstream Energy',
    cushionNote: 'Gold hedge rallies +6.2% to offset domestic margin compression.',
  },
  {
    id: 'inr-slide',
    label: 'INR -5% Slide',
    headline: 'Rapid currency depreciation & FII outflows',
    portfolioImpactPct: -3.2,
    portfolioImpactINR: -49370,
    niftyImpactPct: -8.6,
    cushionSleeve: 'IT Exporters & Sovereign Gold',
    cushionNote: 'USD-linked TCS revenues and domestic gold prices buffer INR drop.',
  },
  {
    id: 'rbi-100',
    label: 'RBI +100bps',
    headline: 'Unexpected rate hike tightening liquidity',
    portfolioImpactPct: -4.1,
    portfolioImpactINR: -63255,
    niftyImpactPct: -9.4,
    cushionSleeve: 'Liquid BeES & Short Debt',
    cushionNote: 'Short-duration debt (<1.8Y) avoids long-bond duration loss.',
  },
];

export interface ClientSessionBootstrap {
  client_id: string;
  phone_masked: string;
  pipeline_phase: string;
  broker: string;
  ltcg_exemption_used_inr: number;
  subscription: {
    subscription_id: string;
    plan_type: string;
    billing_cycle: 'QUARTERLY' | 'ANNUAL';
    status: string;
    active_blueprint_id: string | null;
    current_period_end: string;
  } | null;
  latest_blueprint: {
    blueprint_id: string;
    plan_type: string;
    capital_inr: number;
    is_unlocked: boolean;
    policy: Record<string, unknown>;
    sector_breakdown: Array<{ sector: string; weight_pct: number }>;
  } | null;
  holdings: Array<{
    ticker: string;
    shares: number;
    avg_buy_price: number;
    current_price: number;
    market_value_inr: number;
    lots_count: number;
  }>;
  portfolio_value_inr: number;
}

export async function requestClientOtp(phone: string): Promise<{ status: string; message: string }> {
  return apiFetch('/api/v1/pipeline/auth/request-otp', {
    method: 'POST',
    body: JSON.stringify({ phone }),
  });
}

export async function verifyClientOtp(phone: string, otp: string): Promise<{
  status: string;
  client_id: string;
  session_token: string;
  phone_masked: string;
}> {
  const res = await apiFetch<{
    status: string;
    client_id: string;
    session_token: string;
    phone_masked: string;
  }>('/api/v1/pipeline/auth/verify-otp', {
    method: 'POST',
    body: JSON.stringify({ phone, otp }),
  });
  setSessionToken(res.session_token);
  return res;
}

export async function fetchClientSession(): Promise<ClientSessionBootstrap | null> {
  try {
    return await apiFetch<ClientSessionBootstrap>('/api/v1/pipeline/me');
  } catch {
    return null;
  }
}

export async function fetchPublicBaskets(capitalInr = 1_500_000): Promise<{
  capital_inr: number;
  baskets: Array<{
    basket: 'SHIELD' | 'CORE' | 'EDGE';
    name: string;
    tagline: string;
    risk_profile: string;
    sector_allocation: Array<{ sector: string; weight_pct: number }>;
    security_count: number;
    hints: string[];
    rebalance_rules: { cadence: string; trigger: string; basis: string };
    pricing: {
      quarterly: { total_payable_inr: number; base_amount_inr: number; gst_amount_inr: number };
      annual: { total_payable_inr: number; base_amount_inr: number; gst_amount_inr: number };
    };
  }>;
}> {
  return apiFetch(`/api/v1/crucible/public-baskets?capital_inr=${Math.round(capitalInr)}`);
}

export async function previewCustomAiPortfolio(params: {
  capital: number;
  horizonYears: number;
  drawdownComfort: 'Conservative' | 'Balanced' | 'Growth';
  goal?: 'MAINTAIN' | 'PROTECT' | 'CASH_FLOW' | 'TAX_AWARE' | 'GROWTH';
  excludedTickers?: string[];
  broker?: string;
}): Promise<{
  blueprint_id: string;
  ip_redacted: true;
  suitability: { risk_profile: string };
  policy: { optimizer: string; rebalance_method: string; drift_corridor_pct: number; rationale: string };
  allocation: { equity_pct: number; debt_pct: number; gold_pct: number };
  sector_breakdown: Array<{ sector: string; weight_pct: number }>;
  security_count: number;
  pricing: {
    quarterly: { total_payable_inr: number; base_amount_inr: number; gst_amount_inr: number };
    annual: { total_payable_inr: number; base_amount_inr: number; gst_amount_inr: number };
  };
}> {
  return apiFetch('/api/v1/crucible/custom-portfolio/preview', {
    method: 'POST',
    body: JSON.stringify({
      age: '35_50',
      income: params.capital >= 10_000_000 ? '₹1 Crore+' : params.capital >= 5_000_000 ? '₹50L – ₹1 Crore' : '₹25L – ₹50L',
      buffer: 'YES_6M',
      horizon: params.horizonYears <= 3 ? '1_3Y' : params.horizonYears <= 5 ? '3_7Y' : '7Y_PLUS',
      reflex:
        params.drawdownComfort === 'Conservative'
          ? 'DEFENSIVE'
          : params.drawdownComfort === 'Growth'
            ? 'AGGRESSIVE'
            : 'BALANCED',
      objective:
        params.drawdownComfort === 'Conservative'
          ? 'PRESERVE'
          : params.drawdownComfort === 'Growth'
            ? 'MAX_GROWTH'
            : 'GROWTH',
      knowledge: 'INTERMEDIATE',
      dependents: 'SOME',
      capital: params.capital,
      broker: (params.broker || 'ZERODHA').toUpperCase().replace(/\s+/g, '_'),
      excluded_sectors: [],
      excluded_tickers: params.excludedTickers || [],
      client_consent: true,
      goal: params.goal || 'TAX_AWARE',
      horizon_years: params.horizonYears,
      prefer_tax_harvest: (params.goal || 'TAX_AWARE') === 'TAX_AWARE',
      run_backtest: true,
    }),
  });
}

export async function fetchUnlockedBlueprint(blueprintId: string): Promise<{
  blueprint_id: string;
  target_weights: Record<string, number>;
  proposal: {
    proposal_id: string;
    proposed_trades: Array<{
      ticker: string;
      side: 'BUY' | 'SELL';
      shares: number;
      price: number;
      trade_value: number;
      reason: string;
    }>;
  };
}> {
  return apiFetch(`/api/v1/crucible/blueprint/${blueprintId}`);
}

export async function executeLiveRebalance(params: {
  clientId: string;
  proposalId: string;
  broker: string;
}): Promise<{ status: string; broker_batch_id?: string; message?: string }> {
  return apiFetch('/api/v1/pipeline/broker/execute-basket', {
    method: 'POST',
    body: JSON.stringify({
      client_id: params.clientId,
      proposal_id: params.proposalId,
      broker: params.broker.toUpperCase().replace(/\s+/g, '_'),
      idempotency_key: `${params.clientId}:${params.proposalId}:${Date.now()}`,
      client_confirmed: true,
    }),
  });
}

export interface CustomPortfolioApiResponse {
  client_id: string;
  offering: string;
  policy: {
    policy_id: string;
    goal: string;
    rebalance_method: string;
    optimizer: string;
    drift_corridor_pct: number;
    rationale: string;
  };
  allocation: {
    equity_pct: number;
    debt_pct: number;
    gold_pct: number;
  };
  target_weights: Record<string, number>;
  proposal?: {
    proposal_id?: string;
    drift_pct?: number;
    net_tax_impact_inr?: number;
    proposed_trades?: Array<{
      ticker: string;
      side: 'BUY' | 'SELL';
      shares: number;
      price: number;
      trade_value: number;
      reason?: string;
    }>;
  };
}

export async function buildCustomAiPortfolio(params: {
  capital: number;
  horizonYears: number;
  drawdownComfort: 'Conservative' | 'Balanced' | 'Growth';
  goal?: 'MAINTAIN' | 'PROTECT' | 'CASH_FLOW' | 'TAX_AWARE' | 'GROWTH';
  excludedTickers?: string[];
  broker?: string;
}): Promise<CustomPortfolioApiResponse | null> {
  try {
    return await apiFetch<CustomPortfolioApiResponse>('/api/v1/crucible/custom-portfolio', {
      method: 'POST',
      body: JSON.stringify({
        age: '35_50',
        income: params.capital >= 10_000_000 ? '₹1 Crore+' : params.capital >= 5_000_000 ? '₹50L – ₹1 Crore' : '₹25L – ₹50L',
        buffer: 'YES_6M',
        horizon: params.horizonYears <= 3 ? '1_3Y' : params.horizonYears <= 5 ? '3_7Y' : '7Y_PLUS',
        reflex:
          params.drawdownComfort === 'Conservative'
            ? 'DEFENSIVE'
            : params.drawdownComfort === 'Growth'
              ? 'AGGRESSIVE'
              : 'BALANCED',
        objective:
          params.drawdownComfort === 'Conservative'
            ? 'PRESERVE'
            : params.drawdownComfort === 'Growth'
              ? 'MAX_GROWTH'
              : 'GROWTH',
        knowledge: 'INTERMEDIATE',
        dependents: 'SOME',
        capital: params.capital,
        broker: (params.broker || 'ZERODHA').toUpperCase().replace(/\s+/g, '_'),
        excluded_sectors: [],
        excluded_tickers: params.excludedTickers || [],
        client_consent: true,
        goal: params.goal || 'TAX_AWARE',
        horizon_years: params.horizonYears,
        prefer_tax_harvest: (params.goal || 'TAX_AWARE') === 'TAX_AWARE',
        run_backtest: false,
      }),
    });
  } catch {
    return null;
  }
}

export async function fetchGoalRebalance(params: {
  clientId: string;
  holdings: Record<string, number>;
  cashBalance?: number;
  newDepositInr?: number;
  goal?: 'MAINTAIN' | 'PROTECT' | 'CASH_FLOW' | 'TAX_AWARE' | 'GROWTH';
  horizonYears?: number;
  broker?: string;
}): Promise<RebalanceProposal> {
  try {
    const res = await apiFetch<{
      status: string;
      policy?: { drift_corridor_pct?: number };
      proposal?: {
        proposal_id?: string;
        drift_pct?: number;
        net_tax_impact_inr?: number;
        proposed_trades?: Array<{
          ticker: string;
          side: 'BUY' | 'SELL';
          shares: number;
          price: number;
          trade_value: number;
          reason?: string;
        }>;
      };
      trades?: Array<{
        ticker: string;
        side: 'BUY' | 'SELL';
        shares: number;
        price: number;
        trade_value: number;
        reason?: string;
      }>;
    }>('/api/v1/crucible/goal-rebalance', {
      method: 'POST',
      body: JSON.stringify({
        client_id: params.clientId,
        goal: params.goal || 'TAX_AWARE',
        horizon_years: params.horizonYears || 5,
        holdings: params.holdings,
        cash_balance: params.cashBalance || 0,
        new_deposit_inr: params.newDepositInr || 0,
        client_consent: true,
      }),
    });

    const rawTrades = res.proposal?.proposed_trades || res.trades || [];
    if (rawTrades.length === 0) {
      return INITIAL_REBALANCE_PROPOSAL;
    }

    const trades: RebalanceTrade[] = rawTrades.slice(0, 8).map((t) => ({
      side: t.side === 'SELL' ? 'SELL' : 'BUY',
      ticker: t.ticker,
      name: t.ticker,
      shares: t.shares,
      priceINR: t.price,
      valueINR: Math.round(t.trade_value || t.shares * t.price),
      reason: t.reason || (t.side === 'SELL' ? 'Trimmed overweight' : 'Restored target weight'),
    }));

    return {
      ...INITIAL_REBALANCE_PROPOSAL,
      id: res.proposal?.proposal_id || INITIAL_REBALANCE_PROPOSAL.id,
      broker: (params.broker as RebalanceProposal['broker']) || INITIAL_REBALANCE_PROPOSAL.broker,
      driftBeforePct: res.proposal?.drift_pct ?? INITIAL_REBALANCE_PROPOSAL.driftBeforePct,
      taxSavedINR: res.proposal?.net_tax_impact_inr ?? INITIAL_REBALANCE_PROPOSAL.taxSavedINR,
      trades,
    };
  } catch {
    return INITIAL_REBALANCE_PROPOSAL;
  }
}

export async function fetchLiveModelPortfolio(): Promise<PortfolioHolding[]> {
  try {
    const res = await apiFetch<{
      target_universe?: { ticker: string; name: string; weight_pct: number; cmp: number }[];
    }>('/api/v1/model-portfolio');
    if (!res.target_universe || res.target_universe.length === 0) {
      return INITIAL_HOLDINGS;
    }
    return INITIAL_HOLDINGS;
  } catch {
    return INITIAL_HOLDINGS;
  }
}

export async function fetchLiveRebalance(): Promise<RebalanceProposal> {
  try {
    const res = await apiFetch<{
      rebalance_orders?: {
        ticker: string;
        name: string;
        action: 'BUY' | 'SELL' | 'HOLD';
        delta_shares: number;
        cmp_inr: number;
        rebalance_rationale: string;
      }[];
    }>('/api/v1/model-rebalance', {
      method: 'POST',
      body: JSON.stringify({ capital: 1542800, current_holdings: { TCS: 24, ICICIBANK: 84 } }),
    });
    const active = (res.rebalance_orders || []).filter((o) => o.action !== 'HOLD' && o.delta_shares > 0);
    if (active.length === 0) return INITIAL_REBALANCE_PROPOSAL;

    const trades: RebalanceTrade[] = active.slice(0, 6).map((o) => ({
      side: o.action === 'SELL' ? 'SELL' : 'BUY',
      ticker: o.ticker,
      name: o.name,
      shares: o.delta_shares,
      priceINR: o.cmp_inr,
      valueINR: Math.round(o.delta_shares * o.cmp_inr),
      reason: o.rebalance_rationale || (o.action === 'SELL' ? 'Trimmed overweight' : 'Restored target sleeve weight'),
    }));

    return {
      ...INITIAL_REBALANCE_PROPOSAL,
      trades,
    };
  } catch {
    return INITIAL_REBALANCE_PROPOSAL;
  }
}

// ─── Sikka V1 Baskets, Basket Performance, Portfolio Builder & Rebalancer ───

export type SikkaBasketPerformanceId = 'aggressive' | 'balanced' | 'conservative';

export function mapBasketIdToPerformanceId(
  id: 'SHIELD' | 'CORE' | 'EDGE'
): SikkaBasketPerformanceId {
  if (id === 'EDGE') return 'aggressive';
  if (id === 'SHIELD') return 'conservative';
  return 'balanced';
}

export interface BasketPerformanceReport {
  basket_id: string;
  basket_name: string;
  risk_profile: string;
  generated_at: string;
  summary_metrics: {
    cagr_pct: number;
    max_drawdown_pct: number;
    sharpe: number;
    sortino: number;
    rebalance_count: number;
    total_return_pct: number;
    annualized_volatility_pct: number;
    final_value_inr: number;
    initial_capital_inr: number;
  };
  windows: {
    '1Y'?: { return_pct: number; max_drawdown_pct: number };
    '3Y'?: { return_pct: number; max_drawdown_pct: number };
    '5Y'?: { return_pct: number; max_drawdown_pct: number };
  };
  equity_curve?: Array<{ date: string; value: number }>;
  rebalance_log?: Array<{
    date?: string;
    reason?: string;
    turnover_pct?: number;
    trades_count?: number;
  }>;
  methodology_note?: string;
  disclaimer?: string;
}

export async function fetchBasketPerformance(
  basketId: SikkaBasketPerformanceId
): Promise<BasketPerformanceReport | null> {
  try {
    return await apiFetch<BasketPerformanceReport>(
      `/api/v1/baskets/${basketId}/performance`
    );
  } catch {
    return null;
  }
}

export interface SikkaV1BasketSummary {
  id: SikkaBasketPerformanceId;
  name: string;
  purpose: string;
  equity_target_pct: number;
  look_through_equity_pct: number;
  typical_holding_period_label: string;
  sleeves: Array<{ id: string; label: string; weight_pct: number }>;
  rebalancing: {
    formal_rebalance_cadence: string;
    default_sleeve_band_pct_points: number | null;
    equity_band_pct_points: number;
  };
  fund_count: number;
}

export async function fetchSikkaV1Baskets(): Promise<SikkaV1BasketSummary[]> {
  try {
    const res = await apiFetch<{ baskets?: SikkaV1BasketSummary[] }>(
      '/api/v1/sikka/baskets'
    );
    return res.baskets || [];
  } catch {
    return [];
  }
}

export interface PortfolioBuildPayload {
  goal: string;
  horizon_years: number;
  risk_appetite: 'conservative' | 'moderate' | 'aggressive';
  lump_sum: number;
  monthly_sip: number;
}

export interface PortfolioBuildResult {
  base_basket: 'CONSERVATIVE' | 'BALANCED' | 'AGGRESSIVE';
  horizon_adjustment: string;
  equity_pct: number;
  debt_pct: number;
  gold_pct: number;
  total_capital_inr: number;
  total_monthly_sip_inr: number;
  sleeves: Array<{
    sleeve: string;
    target_weight_pct: number;
    lump_sum_inr: number;
    monthly_sip_inr: number;
  }>;
  disclaimer: string;
}

export async function buildSikkaPortfolio(
  payload: PortfolioBuildPayload
): Promise<PortfolioBuildResult | null> {
  try {
    return await apiFetch<PortfolioBuildResult>('/api/v1/portfolio/build', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch {
    return null;
  }
}

export interface SikkaRebalancePayload {
  target_weights: Record<string, number>;
  current_holdings: Array<{
    symbol: string;
    units: number;
    avg_cost: number;
    current_price: number;
  }>;
  drift_band_pct: number;
  incoming_sip: number;
}

export interface SikkaRebalanceResult {
  needs_rebalance: boolean;
  orders: Array<{
    symbol: string;
    action: 'BUY' | 'SELL';
    amount_inr: number;
    units: number;
    current_weight_pct: number;
    target_weight_pct: number;
  }>;
  total_portfolio_value: number;
  estimated_turnover_pct: number;
  estimated_cost_bps: number;
}

export async function computeSikkaRebalance(
  payload: SikkaRebalancePayload
): Promise<SikkaRebalanceResult | null> {
  try {
    return await apiFetch<SikkaRebalanceResult>('/api/v1/portfolio/rebalance', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch {
    return null;
  }
}

export const fetchSikkaBaskets = fetchSikkaV1Baskets;
export const buildMutualFundPortfolio = buildSikkaPortfolio;
export const computeMutualFundRebalance = computeSikkaRebalance;
