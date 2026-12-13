export type TabType = 'home' | 'portfolio' | 'build' | 'tax';
export type PortfolioSubTab = 'holdings' | 'activity' | 'orders';
export type BuildMode = 'curated' | 'personalized' | 'path';
export type SleeveType = 'Quality Equity' | 'Sovereign Gold' | 'Short Debt';
export type BrokerId = 'Direct Demat' | 'Existing Demat (Read-Only)';
export type HorizonOption = '3–5 Yrs' | '5–10 Yrs' | '10+ Yrs';
export type DrawdownOption = 'Conservative' | 'Balanced' | 'Growth';
export type DriftBandOption = 2.5 | 3.5 | 5.0;
export type TaxSlabOption = '20%' | '30%' | '30% + Surcharge';

export interface PerformancePoint {
  dateLabel: string;
  valueINR: number;
  niftyValueINR: number;
}

export interface PortfolioHolding {
  ticker: string;
  name: string;
  sleeve: SleeveType;
  shares: number;
  avgBuyPrice: number;
  currentPrice: number;
  targetWeightPct: number;
  actualWeightPct: number;
  ltcgPct: number;
  stcgPct: number;
  lockedOut: boolean;
  depository: 'Direct Demat';
}

export interface ActivityEvent {
  id: string;
  title: string;
  subtitle: string;
  amountINR?: number;
  dateLabel: string;
  monthGroup: string;
  kind: 'rebalance' | 'dividend' | 'sip' | 'harvest';
  status: 'Filled' | 'Credited' | 'Settled';
}

export interface BatchOrderRecord {
  id: string;
  title: string;
  broker: BrokerId;
  dateLabel: string;
  legsCount: number;
  filledCount: number;
  totalValueINR: number;
  status: 'Filled' | 'Processing';
  steps: { label: string; done: boolean }[];
}

export interface RebalanceTrade {
  side: 'SELL' | 'BUY';
  ticker: string;
  name: string;
  shares: number;
  priceINR: number;
  valueINR: number;
  reason: string;
}

export interface RebalanceProposal {
  id: string;
  strategyName: string;
  driftBeforePct: number;
  driftAfterPct: number;
  netCashNeededINR: number;
  sttAndChargesINR: number;
  taxImpactINR: number;
  taxSavedINR?: number;
  taxNote: string;
  broker: BrokerId;
  trades: RebalanceTrade[];
  needsRebalance?: boolean;
  estimatedTurnoverPct?: number;
  estimatedCostBps?: number;
  productKind?: 'equity' | 'mutual_funds';
}

export interface BasketSpec {
  id: 'SHIELD' | 'CORE' | 'EDGE';
  name: string;
  targetProfilePct: number;
  riskTag: string;
  allocationSummary: string;
  guardrailSummary: string;
  cadence: string;
  allocation: {
    equity: number;
    gold: number;
    debt: number;
  };
  rules: string[];
}

export interface PersonalizedMandate {
  corpusINR: number;
  horizon: HorizonOption;
  drawdownComfort: DrawdownOption;
  driftBandPct: DriftBandOption;
  taxSlab: TaxSlabOption;
  excludedTickers: string[];
  equityPct: number;
  goldPct: number;
  debtPct: number;
  stockCount: number;
  estimatedDriftBandPct: number;
}

export interface TaxHarvestLot {
  id: string;
  ticker: string;
  name: string;
  heldDays: number;
  shares: number;
  gainINR: number;
  taxSavedINR: number;
  estSttINR: number;
  harvested: boolean;
}

export interface StressScenario {
  id: string;
  label: string;
  headline: string;
  portfolioImpactPct: number;
  portfolioImpactINR: number;
  niftyImpactPct: number;
  cushionSleeve: string;
  cushionNote: string;
}

export type DematRoute = 'sikka_direct' | 'readonly_cdsl_nsdl';

export interface KycProgressState {
  phone: string;
  step: 0 | 1 | 2 | 3 | 4;
  panCompleted: boolean;
  ekycCompleted: boolean;
  bankCompleted: boolean;
  nomineeCompleted: boolean;
  advisorySigned: boolean;
  riskDisclosureSigned: boolean;
  autopaySigned: boolean;
  dematRoute: DematRoute;
}

export interface RiskProfileResult {
  tier: 'Conservative' | 'Balanced' | 'Aggressive';
  score: number;
  recommendedBasket: 'SHIELD' | 'CORE' | 'EDGE';
  rationale: string;
  healthVerdict: string;
  answers: number[];
}

export interface OutsideAssetRow {
  id: string;
  assetClass: 'Mutual Funds' | 'Direct Stocks' | 'Fixed Deposits' | 'NPS';
  label: string;
  source: string;
  syncedLabel: string;
  valueINR: number;
  countLabel: string;
}

export interface SipPlanRecord {
  id: string;
  basketId: 'SHIELD' | 'CORE' | 'EDGE';
  sipType: 'Regular' | 'Step-Up' | 'Flexible';
  amountINR: number;
  nextDate: string;
  status: 'Active' | 'Paused' | 'Failed';
  failedReason?: string;
}

export interface NotificationPrefs {
  tradeDone: boolean;
  sipAlert: boolean;
  rebalanceReady: boolean;
  taxDeadline: boolean;
  quietHours: boolean;
}
