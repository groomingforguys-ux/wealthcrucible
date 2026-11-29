export type TabType = 'home' | 'mandate' | 'tax' | 'account';
export type StackView = 'none' | 'holdings' | 'committee';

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
