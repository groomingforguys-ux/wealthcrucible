export type BasketId = 'conservative' | 'moderate' | 'aggressive';

export type AssetClass = 'Equity' | 'Debt' | 'Hybrid' | 'Arbitrage';

export type OnboardingStage =
  | 'welcome'
  | 'quiz'
  | 'reveal'
  | 'auth'
  | 'notifications'
  | 'done';

export interface SuitabilityDraft {
  goals: string[];
  horizon?: 'lt3' | '3to5' | '5to7' | '7plus';
  sipInr: number;
  lumpsumInr: number;
  investmentMode: 'SIP' | 'Lumpsum' | 'Both';
  incomeStability?: 'variable' | 'steady' | 'high';
  emergencyReserve?: 'lt3' | '3to6' | '6plus';
  drawdownComfort?: 'exit' | 'pause' | 'hold' | 'add';
  experience?: 'beginner' | 'intermediate' | 'experienced';
}

export interface ActivationChecklistState {
  suitabilityDone: boolean;
  casUploaded: boolean;
  callBooked: boolean;
  basketReviewed: boolean;
  dismissed: boolean;
}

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
  goals?: string[];
  sipInr?: number;
  lumpsumInr?: number;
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
  cognitoAccessToken?: string;
  email: string;
  name?: string;
  phone?: string;
  isGuest?: boolean;
  isCognitoAuthed?: boolean;
}

export type TransactionIntent = 'SIP' | 'Lumpsum' | 'Rebalance';
