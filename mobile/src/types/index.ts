export type TabType = 'home' | 'portfolio' | 'personalise' | 'custody';
export type StackView = 'none' | 'committee';
export type PortfolioMode = 'setup' | 'simulation' | 'personalised';

export interface PersonaliseBuyItem {
  ticker: string;
  name: string;
  sector: string;
  shares: number;
  cmp_inr: number;
  allocated_inr: number;
  side: string;
}

export interface PersonaliseResult {
  client_id: string;
  mandate_title: string;
  mandate_desc: string;
  suitability: {
    risk_profile: string;
    assigned_basket: string;
    capital_band: string;
    capacity_score: number;
    tolerance_score: number;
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
  equity_buys: PersonaliseBuyItem[];
  proposal: {
    total_buy_value: number;
    total_friction_inr: number;
    residual_cash_inr: number;
    hash_signature: string;
  };
  published_metrics?: {
    cagr_5y_pct?: number;
    sharpe_ratio?: number;
    max_drawdown_pct?: number;
    alpha_vs_nifty_pct?: number;
    [key: string]: unknown;
  };
  fee_disclosure?: {
    tier: string;
    annual_fee_inr: number;
    aum_percent: number;
  };
  live: boolean;
}

export interface HoldingItem {
  ticker: string;
  name: string;
  shares: number;
  avgBuyPrice: number;
  currentPrice: number;
  unrealizedGainPct: number;
  unrealizedGainINR: number;
  basket: 'SHIELD' | 'CORE' | 'EDGE';
  depository: 'CDSL' | 'NSDL';
  driftBand?: string;
}

export interface RebalanceTrade {
  side: 'BUY' | 'SELL';
  ticker: string;
  shares: number;
  price: number;
  value: number;
  reason: 'Cost Basis Reset' | 'Weight Trim' | 'Asymmetric Momentum' | 'Factor Replacement';
  holdingPeriodDays?: number;
  taxGainINR?: number;
  taxImpact?: number;
}

export interface RebalanceProposal {
  id: string;
  basket: string;
  date: string;
  driftPct: number;
  projectedAlpha: number;
  totalFriction: number;
  netClientGain: number;
  trades: RebalanceTrade[];
  cashRequired: number;
  cashAvailableInKite: number;
  sha256Hash: string;
  taxImpact?: number;
  broker?: string;
}

export interface MandateBasket {
  id: 'SHIELD' | 'CORE' | 'EDGE';
  name: string;
  tagline: string;
  fiveYearCAGR: number;
  sharpe: number;
  maxDrawdown: number;
  alphaVsNifty: number;
  rebalanceCadence: '14 Days' | '30 Days';
  minCapital: number;
  targetAllocation: {
    largeCap: number;
    midCap: number;
    cashSweep: number;
  };
}

export interface TaxHarvestLot {
  ticker: string;
  holdingPeriodDays: number;
  shares: number;
  buyPrice: number;
  currentPrice: number;
  gainINR: number;
  isEligible112A: boolean;
  action: 'SELL_AND_REBUY';
}

export interface StressScenario {
  id: string;
  name: string;
  description: string;
  projectedNiftyImpact: number;
  projectedPortfolioImpact: number;
  alphaDefense: number;
  period?: string;
  vixPeak?: number;
}

export interface ChartPoint {
  month: string;
  portfolio: number;
  nifty: number;
}

export interface StatementItem {
  id: string;
  title: string;
  period: string;
  kind: 'Gains' | 'Notes' | 'Audit';
}

export interface NomineeInfo {
  name: string;
  relation: string;
}
