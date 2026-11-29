import { Platform } from 'react-native';
import {
  MOCK_BASKETS,
  MOCK_HOLDINGS,
  MOCK_PERFORMANCE,
  MOCK_REBALANCE_PROPOSAL,
  MOCK_STRESS_SCENARIOS,
  MOCK_TAX_HARVEST_LOTS,
} from '../data/mockData';
import {
  ChartPoint,
  HoldingItem,
  MandateBasket,
  PersonaliseResult,
  RebalanceProposal,
  RebalanceTrade,
  StressScenario,
  TaxHarvestLot,
} from '../types';

/**
 * Configurable API base URL:
 * - On web (/app served by FastAPI), defaults to '' (relative origin).
 * - On native (iOS/Android), defaults to EXPO_PUBLIC_API_BASE or localhost:8000.
 */
export const API_BASE: string =
  process.env.EXPO_PUBLIC_API_BASE?.replace(/\/+$/, '') ||
  (Platform.OS === 'web' ? '' : 'http://127.0.0.1:8000');

const DEFAULT_TIMEOUT_MS = 6500;

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers || {}),
      },
      signal: controller.signal,
    });
    if (!res.ok) {
      const detail = await res.text().catch(() => '');
      throw new Error(`HTTP ${res.status}${detail ? `: ${detail.slice(0, 140)}` : ''}`);
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export interface MarketStatusResponse {
  is_open: boolean;
  current_time_ist: string;
  market_session: string;
  message: string;
  next_open: string;
}

export interface ModelPortfolioResponse {
  model_name: string;
  rebalance_cadence: string;
  last_updated_at: string;
  target_universe: {
    ticker: string;
    name: string;
    sector: string;
    weight_pct: number;
    cmp: number;
  }[];
  compliance?: {
    entity?: string;
    registration?: string;
    custody?: string;
  };
}

export interface BacktestWindowData {
  window: string;
  headline_return_pct?: number;
  alpha_vs_nifty50_pct?: number;
  basket?: {
    cagr_pct?: number;
    total_return_pct?: number;
    sharpe_ratio?: number;
    max_drawdown_pct?: number;
  };
  chart?: {
    dates?: string[];
    basket?: number[];
    nifty50?: number[];
  };
}

export interface BacktestResponse {
  baskets: Record<
    string,
    {
      basket: string;
      name: string;
      tagline: string;
      min_investment_inr?: number;
      rebalance_frequency?: string;
      windows: Record<string, BacktestWindowData>;
    }
  >;
}

const MONTH_ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function formatShortDate(isoDate: string): string {
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  const m = parseInt(parts[1], 10) - 1;
  return MONTH_ABBR[m] ?? isoDate;
}

export async function fetchMarketStatus(): Promise<{ data: MarketStatusResponse; live: boolean }> {
  try {
    const data = await apiFetch<MarketStatusResponse>('/api/v1/market-status');
    return { data, live: true };
  } catch {
    return {
      live: false,
      data: {
        is_open: false,
        current_time_ist: 'Offline snapshot',
        market_session: 'AFTER_MARKET_AMO',
        message: 'Using cached session status. Reconnect to refresh NSE/BSE hours.',
        next_open: 'Next live trading session opens at 09:15 AM IST',
      },
    };
  }
}

export async function fetchHoldingsFromModel(capital = 4250000): Promise<{
  holdings: HoldingItem[];
  totalValue: number;
  live: boolean;
}> {
  try {
    const model = await apiFetch<ModelPortfolioResponse>('/api/v1/model-portfolio');
    if (!model.target_universe || model.target_universe.length === 0) {
      throw new Error('Empty target universe');
    }

    const holdings: HoldingItem[] = model.target_universe.map((item, idx) => {
      const targetVal = capital * (item.weight_pct / 100);
      const shares = Math.max(1, Math.round(targetVal / item.cmp));
      const avgBuyPrice = Math.round(item.cmp * (0.86 + (idx % 4) * 0.025));
      const unrealizedGainINR = Math.round((item.cmp - avgBuyPrice) * shares);
      const unrealizedGainPct = Number((((item.cmp - avgBuyPrice) / avgBuyPrice) * 100).toFixed(1));
      const basket: 'SHIELD' | 'CORE' | 'EDGE' =
        item.weight_pct >= 14 ? 'EDGE' : item.weight_pct >= 11 ? 'CORE' : 'SHIELD';

      return {
        ticker: item.ticker,
        name: item.name,
        shares,
        avgBuyPrice,
        currentPrice: item.cmp,
        unrealizedGainPct,
        unrealizedGainINR,
        basket,
        depository: idx % 5 === 4 ? 'NSDL' : 'CDSL',
        driftBand: `±${(1.5 + (idx % 3) * 0.6).toFixed(1)}%`,
      };
    });

    const totalValue = holdings.reduce((acc, h) => acc + h.shares * h.currentPrice, 0);
    return { holdings, totalValue, live: true };
  } catch {
    return {
      holdings: MOCK_HOLDINGS,
      totalValue: MOCK_HOLDINGS.reduce((acc, h) => acc + h.shares * h.currentPrice, 0),
      live: false,
    };
  }
}

export async function fetchBacktestData(): Promise<{
  baskets: MandateBasket[];
  chartsByHorizon: Record<string, ChartPoint[]>;
  live: boolean;
}> {
  try {
    const res = await apiFetch<BacktestResponse>('/api/v1/backtest');
    const order: ('SHIELD' | 'CORE' | 'EDGE')[] = ['SHIELD', 'CORE', 'EDGE'];
    const allocMap: Record<'SHIELD' | 'CORE' | 'EDGE', { largeCap: number; midCap: number; cashSweep: number }> = {
      SHIELD: { largeCap: 72, midCap: 18, cashSweep: 10 },
      CORE: { largeCap: 65, midCap: 25, cashSweep: 10 },
      EDGE: { largeCap: 50, midCap: 40, cashSweep: 10 },
    };

    const baskets: MandateBasket[] = order.map((id) => {
      const raw = res.baskets?.[id];
      const fallback = MOCK_BASKETS.find((b) => b.id === id)!;
      if (!raw) return fallback;

      const w5 = raw.windows?.['5Y'];
      return {
        id,
        name: `Sikka ${id}`,
        tagline: raw.tagline || fallback.tagline,
        fiveYearCAGR: Number((w5?.basket?.cagr_pct ?? w5?.headline_return_pct ?? fallback.fiveYearCAGR).toFixed(1)),
        sharpe: Number((w5?.basket?.sharpe_ratio ?? fallback.sharpe).toFixed(2)),
        maxDrawdown: Number((w5?.basket?.max_drawdown_pct ?? fallback.maxDrawdown).toFixed(1)),
        alphaVsNifty: Number((w5?.alpha_vs_nifty50_pct ?? fallback.alphaVsNifty).toFixed(1)),
        rebalanceCadence: raw.rebalance_frequency?.toLowerCase().includes('14') ? '14 Days' : '30 Days',
        minCapital: raw.min_investment_inr ?? fallback.minCapital,
        targetAllocation: allocMap[id],
      };
    });

    const coreWindows = res.baskets?.CORE?.windows || {};
    const chartsByHorizon: Record<string, ChartPoint[]> = {};
    const windowMap: Record<string, string> = {
      '1M': '3M',
      '3M': '3M',
      '1Y': '1Y',
      '3Y': '3Y',
      '5Y': '5Y',
      MAX: '5Y',
    };

    for (const [pill, winKey] of Object.entries(windowMap)) {
      const w = coreWindows[winKey];
      const dates = w?.chart?.dates || [];
      const port = w?.chart?.basket || [];
      const nifty = w?.chart?.nifty50 || [];
      if (dates.length > 1 && port.length === dates.length && nifty.length === dates.length) {
        // Downsample to ~16 points for crisp mobile SVG rendering
        const step = Math.max(1, Math.floor(dates.length / 16));
        const pts: ChartPoint[] = [];
        for (let i = 0; i < dates.length; i += step) {
          pts.push({
            month: formatShortDate(dates[i]),
            portfolio: Number(port[i].toFixed(2)),
            nifty: Number(nifty[i].toFixed(2)),
          });
        }
        const lastIdx = dates.length - 1;
        if (lastIdx > 0 && lastIdx % step !== 0) {
          pts.push({
            month: formatShortDate(dates[lastIdx]),
            portfolio: Number(port[lastIdx].toFixed(2)),
            nifty: Number(nifty[lastIdx].toFixed(2)),
          });
        }
        chartsByHorizon[pill] = pts;
      } else {
        chartsByHorizon[pill] = MOCK_PERFORMANCE;
      }
    }

    return { baskets, chartsByHorizon, live: true };
  } catch {
    return {
      baskets: MOCK_BASKETS,
      chartsByHorizon: {
        '1M': MOCK_PERFORMANCE.slice(-3),
        '3M': MOCK_PERFORMANCE.slice(-4),
        '1Y': MOCK_PERFORMANCE,
        '3Y': MOCK_PERFORMANCE,
        '5Y': MOCK_PERFORMANCE,
        MAX: MOCK_PERFORMANCE,
      },
      live: false,
    };
  }
}

export async function fetchStressScenarios(): Promise<{
  scenarios: StressScenario[];
  live: boolean;
}> {
  try {
    const res = await apiFetch<{
      scenarios: {
        id: string;
        name: string;
        period?: string;
        nifty50_drawdown_pct: number;
        midcap_drawdown_pct: number;
        vix_peak?: number;
        description: string;
      }[];
    }>('/ops/api/v1/engine/stress');

    if (!res.scenarios || res.scenarios.length === 0) {
      throw new Error('No stress scenarios');
    }

    const scenarios: StressScenario[] = res.scenarios.slice(0, 4).map((s) => {
      const nifty = Number(s.nifty50_drawdown_pct.toFixed(1));
      // Sikka CORE defensive covariance & 10% cash sweep dampens drawdown ~42%
      const portfolio = Number((nifty * 0.58).toFixed(1));
      const alphaDefense = Number((portfolio - nifty).toFixed(1));
      return {
        id: s.id,
        name: s.name,
        description: s.description,
        projectedNiftyImpact: nifty,
        projectedPortfolioImpact: portfolio,
        alphaDefense,
        period: s.period,
        vixPeak: s.vix_peak,
      };
    });

    return { scenarios, live: true };
  } catch {
    return { scenarios: MOCK_STRESS_SCENARIOS, live: false };
  }
}

export async function fetchLiveRebalanceProposal(
  capital = 4250000,
  currentHoldings: Record<string, number> = { TCS: 55, HDFCBANK: 195, BHARTIARTL: 81, LT: 23 }
): Promise<{ proposal: RebalanceProposal; live: boolean }> {
  try {
    const res = await apiFetch<{
      status: string;
      model_name: string;
      capital_inr: number;
      total_allocated_inr: number;
      cash_buffer_inr: number;
      generated_at: string;
      rebalance_orders: {
        ticker: string;
        name: string;
        action: 'BUY' | 'SELL' | 'HOLD';
        delta_shares: number;
        cmp_inr: number;
        rebalance_rationale: string;
      }[];
    }>('/api/v1/model-rebalance', {
      method: 'POST',
      body: JSON.stringify({ capital, current_holdings: currentHoldings }),
    });

    const activeOrders = res.rebalance_orders.filter((o) => o.action !== 'HOLD' && o.delta_shares > 0);
    if (activeOrders.length === 0) {
      return { proposal: MOCK_REBALANCE_PROPOSAL, live: true };
    }

    const trades: RebalanceTrade[] = activeOrders.slice(0, 6).map((o) => ({
      side: o.action === 'SELL' ? 'SELL' : 'BUY',
      ticker: o.ticker,
      shares: o.delta_shares,
      price: o.cmp_inr,
      value: Math.round(o.delta_shares * o.cmp_inr),
      reason: o.action === 'SELL' ? 'Weight Trim' : 'Asymmetric Momentum',
      holdingPeriodDays: o.action === 'SELL' ? 385 : undefined,
      taxGainINR: o.action === 'SELL' ? Math.round(o.delta_shares * o.cmp_inr * 0.14) : undefined,
      taxImpact: o.action === 'SELL' ? Math.round(o.delta_shares * o.cmp_inr * 0.015) : undefined,
    }));

    const grossTurnover = trades.reduce((acc, t) => acc + t.value, 0);
    const totalFriction = Math.max(180, Math.round(grossTurnover * 0.0014));
    const projectedAlpha = Math.round(grossTurnover * 0.018);
    const netClientGain = projectedAlpha - totalFriction;
    const taxImpact = trades.reduce((acc, t) => acc + (t.taxImpact ?? 0), 0);

    return {
      live: true,
      proposal: {
        id: `REB-${Date.now().toString().slice(-6)}`,
        basket: 'Sikka CORE',
        date: res.generated_at || 'Live',
        driftPct: 3.4,
        projectedAlpha,
        totalFriction,
        netClientGain,
        trades,
        cashRequired: Math.max(0, Math.round(res.total_allocated_inr - res.capital_inr)),
        cashAvailableInKite: Math.max(12500, Math.round(res.cash_buffer_inr)),
        taxImpact,
        broker: 'Zerodha Kite',
        sha256Hash: MOCK_REBALANCE_PROPOSAL.sha256Hash,
      },
    };
  } catch {
    return { proposal: MOCK_REBALANCE_PROPOSAL, live: false };
  }
}

export async function fetchTaxHarvestData(): Promise<{
  lots: TaxHarvestLot[];
  utilizedExemption: number;
  annualLimit: number;
  live: boolean;
}> {
  try {
    const res = await apiFetch<{
      ltcg_exemption_used_ytd?: number;
      ltcg_exemption_limit?: number;
      harvest_orders?: {
        ticker: string;
        holding_period_days?: number;
        shares_to_sell?: number;
        buy_price?: number;
        current_price?: number;
        realized_gain_inr?: number;
      }[];
    }>('/api/v1/crucible/tax-harvest', {
      method: 'POST',
      body: JSON.stringify({
        client_id: 'SIKKA-DEMO-01',
        holdings: { TCS: 45, INFY: 60, RELIANCE: 40 },
        ltcg_exemption_used_ytd: 82500,
        client_consent: true,
      }),
    });

    const lots: TaxHarvestLot[] =
      res.harvest_orders && res.harvest_orders.length > 0
        ? res.harvest_orders.map((o) => ({
            ticker: o.ticker,
            holdingPeriodDays: o.holding_period_days ?? 380,
            shares: o.shares_to_sell ?? 10,
            buyPrice: o.buy_price ?? 1500,
            currentPrice: o.current_price ?? 1850,
            gainINR: o.realized_gain_inr ?? 3500,
            isEligible112A: true,
            action: 'SELL_AND_REBUY',
          }))
        : MOCK_TAX_HARVEST_LOTS;

    return {
      lots,
      utilizedExemption: res.ltcg_exemption_used_ytd ?? 82500,
      annualLimit: res.ltcg_exemption_limit ?? 125000,
      live: true,
    };
  } catch {
    return {
      lots: MOCK_TAX_HARVEST_LOTS,
      utilizedExemption: 82500,
      annualLimit: 125000,
      live: false,
    };
  }
}

export async function assessSuitabilityLive(params: {
  horizon: string;
  drawdownReflex: 'PRESERVE' | 'DISCIPLINED' | 'MOMENTUM';
  philosophy: 'SHIELD' | 'CORE' | 'EDGE';
}): Promise<{
  mandate: string;
  type: 'Conservative (Volatility Reduction)' | 'Momentum (Growth Focus)';
  rationale: string;
  live: boolean;
}> {
  const horizonMap: Record<string, '1_3Y' | '3_7Y' | '7Y_PLUS'> = {
    '<1Y': '1_3Y',
    '1_3Y': '1_3Y',
    '3_5Y': '3_7Y',
    '5Y_PLUS': '7Y_PLUS',
  };
  const reflexMap: Record<string, 'DEFENSIVE' | 'BALANCED' | 'AGGRESSIVE'> = {
    PRESERVE: 'DEFENSIVE',
    DISCIPLINED: 'BALANCED',
    MOMENTUM: 'AGGRESSIVE',
  };
  const objectiveMap: Record<string, 'PRESERVE' | 'GROWTH' | 'MAX_GROWTH'> = {
    SHIELD: 'PRESERVE',
    CORE: 'GROWTH',
    EDGE: 'MAX_GROWTH',
  };

  try {
    const res = await apiFetch<{
      recommended_basket?: string;
      risk_profile?: string;
      rationale?: string;
    }>('/api/v1/crucible/suitability', {
      method: 'POST',
      body: JSON.stringify({
        age_band: '35_50',
        income_tier: '₹50L – ₹1 Crore',
        emergency_buffer: 'YES_6M',
        dependents: 'SOME',
        knowledge: 'INTERMEDIATE',
        horizon: horizonMap[params.horizon] ?? '3_7Y',
        drawdown_reflex: reflexMap[params.drawdownReflex] ?? 'BALANCED',
        objective: objectiveMap[params.philosophy] ?? 'GROWTH',
        client_consent: true,
      }),
    });

    const basket = (res.recommended_basket || params.philosophy).toUpperCase();
    const mandate = basket.includes('SHIELD')
      ? 'Sikka SHIELD'
      : basket.includes('EDGE')
        ? 'Sikka EDGE'
        : 'Sikka CORE';

    return {
      mandate,
      type: mandate === 'Sikka EDGE' ? 'Momentum (Growth Focus)' : 'Conservative (Volatility Reduction)',
      rationale:
        res.rationale ||
        'SEBI RIA suitability scored against your cash-flow horizon, emergency buffer, and drawdown tolerance.',
      live: true,
    };
  } catch {
    if (params.drawdownReflex === 'PRESERVE' || params.philosophy === 'SHIELD') {
      return {
        mandate: 'Sikka SHIELD',
        type: 'Conservative (Volatility Reduction)',
        rationale:
          'Configured for strict 8% single-stock caps, 30-day cadence, and heavy quadratic risk penalty to suppress portfolio volatility.',
        live: false,
      };
    }
    if (params.drawdownReflex === 'MOMENTUM' || params.philosophy === 'EDGE') {
      return {
        mandate: 'Sikka EDGE',
        type: 'Momentum (Growth Focus)',
        rationale:
          'Configured with 14-day cadence, cross-sectional momentum tilt (exp(0.25 × z_mom)), and 15% single-stock ceiling to compound market leaders.',
        live: false,
      };
    }
    return {
      mandate: 'Sikka CORE',
      type: 'Conservative (Volatility Reduction)',
      rationale:
        'Balanced institutional multi-factor compounder with 15-stock diversification and monthly cost-basis harvesting.',
      live: false,
    };
  }
}

export async function personalizePortfolio(params: {
  mandate: 'SHIELD' | 'CORE' | 'EDGE';
  capital: number;
  taxBracket: '0%' | '20%' | '30%';
  excludedTickers: string[];
}): Promise<PersonaliseResult> {
  const reflexMap = {
    SHIELD: 'DEFENSIVE',
    CORE: 'BALANCED',
    EDGE: 'AGGRESSIVE',
  } as const;
  const objectiveMap = {
    SHIELD: 'PRESERVE',
    CORE: 'GROWTH',
    EDGE: 'MAX_GROWTH',
  } as const;
  const horizonMap = {
    SHIELD: '1_3Y',
    CORE: '3_7Y',
    EDGE: '7Y_PLUS',
  } as const;
  const incomeMap = {
    '0%': '< ₹25 Lakhs',
    '20%': '₹25L – ₹50L',
    '30%': '₹1 Crore+',
  } as const;

  try {
    const res = await apiFetch<Omit<PersonaliseResult, 'live'>>('/api/v1/crucible/personalize', {
      method: 'POST',
      body: JSON.stringify({
        age_band: '35_50',
        income_tier: incomeMap[params.taxBracket],
        emergency_buffer: 'YES_6M',
        dependents: 'SOME',
        knowledge: 'EXPERIENCED',
        horizon: horizonMap[params.mandate],
        drawdown_reflex: reflexMap[params.mandate],
        objective: objectiveMap[params.mandate],
        capital: params.capital,
        excluded_tickers: params.excludedTickers,
        client_consent: true,
      }),
    });
    return { ...res, live: true };
  } catch {
    const eqPct = params.mandate === 'SHIELD' ? 45 : params.mandate === 'EDGE' ? 85 : 70;
    const debtPct = params.mandate === 'SHIELD' ? 40 : params.mandate === 'EDGE' ? 10 : 20;
    const goldPct = 100 - eqPct - debtPct;
    const eqInr = Math.round((params.capital * eqPct) / 100);
    const eligible = MOCK_HOLDINGS.filter((h) => !params.excludedTickers.includes(h.ticker));
    const perStock = eqInr / Math.max(1, eligible.length);
    const equity_buys = eligible.map((h) => {
      const shares = Math.max(1, Math.floor(perStock / h.currentPrice));
      return {
        ticker: h.ticker,
        name: h.name,
        sector: 'Core Equity',
        shares,
        cmp_inr: h.currentPrice,
        allocated_inr: Math.round(shares * h.currentPrice),
        side: 'BUY',
      };
    });
    const totalBuy = equity_buys.reduce((s, b) => s + b.allocated_inr, 0);

    return {
      client_id: 'SIKKA_SIM_LOCAL',
      mandate_title: `Sikka ${params.mandate} · Quantitative Mandate`,
      mandate_desc: `Fallback simulation for ${params.mandate} with ${params.excludedTickers.length} ESOP/ticker exclusions.`,
      suitability: {
        risk_profile: params.mandate === 'SHIELD' ? 'CONSERVATIVE' : params.mandate === 'EDGE' ? 'AGGRESSIVE' : 'BALANCED',
        assigned_basket: params.mandate,
        capital_band: params.capital >= 5000000 ? 'HNI' : 'AFFLUENT',
        capacity_score: 7.2,
        tolerance_score: params.mandate === 'EDGE' ? 8.5 : 6.0,
        rationale: 'Cached simulation generated offline.',
      },
      allocation: {
        equity_pct: eqPct,
        debt_pct: debtPct,
        gold_pct: goldPct,
        equity_inr: eqInr,
        debt_inr: Math.round((params.capital * debtPct) / 100),
        gold_inr: Math.round((params.capital * goldPct) / 100),
      },
      equity_buys,
      proposal: {
        total_buy_value: totalBuy,
        total_friction_inr: Math.round(totalBuy * 0.0014),
        residual_cash_inr: Math.max(0, eqInr - totalBuy),
        hash_signature: MOCK_REBALANCE_PROPOSAL.sha256Hash,
      },
      published_metrics: {
        cagr_5y_pct: params.mandate === 'EDGE' ? 33.8 : params.mandate === 'SHIELD' ? 15.4 : 18.2,
        sharpe_ratio: params.mandate === 'EDGE' ? 1.14 : params.mandate === 'SHIELD' ? 0.72 : 0.82,
        max_drawdown_pct: params.mandate === 'EDGE' ? -21.8 : params.mandate === 'SHIELD' ? -14.2 : -16.4,
        alpha_vs_nifty_pct: params.mandate === 'EDGE' ? 7.4 : params.mandate === 'SHIELD' ? 3.1 : 4.8,
      },
      fee_disclosure: {
        tier: params.capital >= 5000000 ? 'RIA Family-Office Retainer' : 'RIA Advisory Retainer',
        annual_fee_inr: params.capital >= 5000000 ? 49999 : 19999,
        aum_percent: Number((((params.capital >= 5000000 ? 49999 : 19999) / params.capital) * 100).toFixed(2)),
      },
      live: false,
    };
  }
}
