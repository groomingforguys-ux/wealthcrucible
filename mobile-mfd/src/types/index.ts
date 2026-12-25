export type BasketId = 'conservative' | 'moderate' | 'aggressive';

export type AssetClass = 'Equity' | 'Debt' | 'Hybrid' | 'Arbitrage';

export type OnboardingStage =
  | 'welcome'
  | 'quiz'
  | 'crafting'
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
  isCognitoAuthed?: boolean;
  isOnboardedClient?: boolean;
}

export type TransactionIntent = 'SIP' | 'Lumpsum' | 'Both' | 'Rebalance';

export type SipDay = 5 | 10 | 15 | 25;

export interface PendingOrderRecord {
  basketId: BasketId;
  basketName: string;
  intent: TransactionIntent;
  sipAmountInr?: number;
  lumpsumAmountInr?: number;
  sipDayOfMonth?: SipDay;
  leadId: string;
  submittedAt: string;
}

export interface RequestSheetPrefill {
  intent?: TransactionIntent;
  amountInr?: number;
  sipAmountInr?: number;
  lumpsumAmountInr?: number;
  sipDayOfMonth?: SipDay;
  note?: string;
}

export type ConsentType =
  | 'terms_privacy_suitability'
  | 'account_signup'
  | 'cas_parse'
  | 'marketing_optional';

export interface ConsentRecord {
  type: ConsentType;
  granted: boolean;
  grantedAt: string;
  policyVersion: string;
}
