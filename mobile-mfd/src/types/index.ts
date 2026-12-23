export type BasketId = 'conservative' | 'moderate' | 'aggressive';

export type AssetClass = 'Equity' | 'Debt' | 'Hybrid' | 'Arbitrage';

export interface HoldingItem {
  id: string;
  isin: string;
  name: string;
  amc: string;
  folio: string;
  category: string;
  assetClass: AssetClass;
  units: number;
  currentValueInr: number;
  planType: 'Regular Growth' | 'Growth';
  weightPct: number;
}

export interface AlertItem {
  id: string;
  title: string;
  detail: string;
  severity: 'info' | 'warning';
}

export interface PortfolioSnapshot {
  source: 'demo' | 'cas';
  fileName?: string;
  asOfLabel: string;
  totalValueInr: number;
  schemeCount: number;
  holdings: HoldingItem[];
  assetClassPct: Record<AssetClass, number>;
  concentrationAlerts: AlertItem[];
  duplicateFolioAlerts: AlertItem[];
}

export interface RiskProfileRecord {
  basketId: BasketId;
  score: number;
  horizonLabel: string;
  drawdownComfortLabel: string;
  completedAt: string;
  answers: Record<string, number>;
}

export interface BasketScheme {
  name: string;
  category: string;
  assetClass: AssetClass;
  weightPct: number;
  role: string;
}

export interface MfdBasketSpec {
  id: BasketId;
  name: string;
  planLabel: string;
  riskProfile: string;
  horizon: string;
  description: string;
  rebalanceCadence: string;
  allocation: Array<{ label: string; assetClass: AssetClass; pct: number }>;
  schemes: BasketScheme[];
}

export interface AuthSession {
  accessToken: string;
  email: string;
  isGuest?: boolean;
}

export type TransactionIntent = 'SIP' | 'Lumpsum' | 'Rebalance';
