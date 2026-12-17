import { Platform } from 'react-native';
import type {
  BacktestMetricsResponse,
  ClientRegulatoryMode,
  ExternalHoldingLot,
  HouseholdContext,
  InvestmentSimulationResponse,
  MeSummaryResponse,
  RailAccountSummary,
  RiskProfile,
  RiskProfileResponse,
  SimulationLeg,
  SolveTargetResponse,
  TaxHarvestResponse,
  ThreeBasketSummary,
  TransitionPlanResponse,
  XRayResponse,
} from '../types';

export const API_BASE: string =
  process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/+$/, '') ||
  process.env.EXPO_PUBLIC_API_BASE?.replace(/\/+$/, '') ||
  (Platform.OS === 'web' ? 'http://127.0.0.1:8000' : 'https://sikkawealth.com');

export class ApiServiceError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiServiceError';
    this.status = status;
  }
}

const DEFAULT_TIMEOUT_MS = 12000;

let _sessionToken: string | null = null;
let _onUnauthorized: (() => void) | null = null;

export function setSessionToken(token: string | null): void {
  _sessionToken = token;
}

export function getSessionToken(): string | null {
  return _sessionToken;
}

export function setUnauthorizedHandler(fn: (() => void) | null): void {
  _onUnauthorized = fn;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  try {
    const isFormData = typeof FormData !== 'undefined' && init?.body instanceof FormData;
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        ...(!isFormData ? { 'Content-Type': 'application/json' } : {}),
        ...(_sessionToken ? { Authorization: `Bearer ${_sessionToken}` } : {}),
        ...(init?.headers || {}),
      },
      signal: controller.signal,
    });
    if (!res.ok) {
      if (res.status === 401 && _onUnauthorized) {
        _onUnauthorized();
      }
      const errBody = await res.json().catch(() => ({}));
      throw new ApiServiceError(
        errBody.detail || errBody.message || `Request failed (${res.status})`,
        res.status
      );
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

// --- 3-Basket Engine Public Endpoints ---

export async function fetchThreeBaskets(): Promise<ThreeBasketSummary[]> {
  const data = await apiFetch<{ baskets: ThreeBasketSummary[] }>('/api/v1/three-baskets');
  return data.baskets;
}

export async function fetchThreeBasketDetail(
  slug: string,
  preset?: RiskProfile
): Promise<ThreeBasketSummary> {
  const qs = preset ? `?preset=${encodeURIComponent(preset)}` : '';
  return apiFetch<ThreeBasketSummary>(`/api/v1/three-baskets/${encodeURIComponent(slug)}${qs}`);
}

export async function fetchThreeBasketBacktest(
  slug: string,
  preset?: RiskProfile
): Promise<BacktestMetricsResponse> {
  const qs = preset ? `?preset=${encodeURIComponent(preset)}` : '';
  return apiFetch<BacktestMetricsResponse>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/backtest${qs}`,
    { method: 'POST' }
  );
}

export async function simulateBasketInvestment(
  slug: string,
  amountInr: number,
  riskPreset?: RiskProfile
): Promise<InvestmentSimulationResponse> {
  return apiFetch<InvestmentSimulationResponse>(
    `/api/v1/three-baskets/${encodeURIComponent(slug)}/simulate-investment`,
    {
      method: 'POST',
      body: JSON.stringify({ amount_inr: amountInr, risk_preset: riskPreset ?? null }),
    }
  );
}

// --- Personalization Pipeline Endpoints ---

export async function runPortfolioXRay(payload: {
  lots: ExternalHoldingLot[];
  csv_text?: string;
  household: HouseholdContext;
}): Promise<XRayResponse> {
  return apiFetch<XRayResponse>('/api/v1/personalization/xray', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function uploadCasPdf(
  fileUriOrFile: File | { uri: string; name: string; type?: string },
  password: string,
  targetBasketSlug?: string
): Promise<{ lot_count: number; lots: ExternalHoldingLot[]; xray: XRayResponse }> {
  const form = new FormData();
  if (typeof File !== 'undefined' && fileUriOrFile instanceof File) {
    form.append('file', fileUriOrFile);
  } else {
    const f = fileUriOrFile as { uri: string; name: string; type?: string };
    form.append('file', {
      uri: f.uri,
      name: f.name || 'cas.pdf',
      type: f.type || 'application/pdf',
    } as unknown as Blob);
  }
  form.append('password', password);
  if (targetBasketSlug) form.append('target_basket_slug', targetBasketSlug);

  return apiFetch('/api/v1/personalization/xray/upload-cas', {
    method: 'POST',
    body: form,
  });
}

export async function submitRiskProfile(payload: {
  external_user_id: string;
  full_name: string;
  pan: string;
  regulatory_mode: ClientRegulatoryMode;
  household: HouseholdContext;
  answers: {
    horizon_years: number;
    max_drawdown_tolerance_pct: number;
    liquidity_need_12m_pct: number;
    income_stability: 'HIGH' | 'MEDIUM' | 'LOW';
    leverage_or_emi_pct: number;
    equity_experience_years: number;
  };
}): Promise<RiskProfileResponse> {
  return apiFetch<RiskProfileResponse>('/api/v1/personalization/risk-profile', {
    method: 'POST',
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
  return apiFetch<SolveTargetResponse>('/api/v1/personalization/solve-target', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function computeDynamicSip(payload: {
  basket_slug: string;
  monthly_sip_inr: number;
  current_holdings_inr: Record<string, number>;
}): Promise<{ basket_slug: string; monthly_sip_inr: number; legs: SimulationLeg[] }> {
  return apiFetch('/api/v1/personalization/dynamic-sip', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function generateTransitionPlan(payload: {
  client_id: string;
  target_allocation_id: string;
  legacy_lots: ExternalHoldingLot[];
  target_weights: SolveTargetResponse['target_weights'];
  do_not_sell_isins: string[];
  annual_ltcg_tax_budget_inr: number;
}): Promise<TransitionPlanResponse> {
  return apiFetch<TransitionPlanResponse>('/api/v1/personalization/transition-plan', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function previewTaxHarvest(payload: {
  lots: ExternalHoldingLot[];
  ltcg_used_ytd_inr: number;
}): Promise<TaxHarvestResponse> {
  return apiFetch<TaxHarvestResponse>('/api/v1/personalization/tax-harvest-preview', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function proposeWithConsent(payload: {
  client_id: string;
  basket_slug: string;
  regulatory_mode: ClientRegulatoryMode;
  kyc_verified: boolean;
  mitc_accepted: boolean;
  agreement_signed: boolean;
  legs: SimulationLeg[];
  target_weights: Record<string, number>;
}): Promise<{
  proposal_id: string;
  portfolio_id: string;
  dry_run: boolean;
  order_count: number;
}> {
  return apiFetch('/api/v1/personalization/propose-with-consent', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function executeProposal(payload: {
  proposal_id: string;
  broker?: string;
}): Promise<{
  proposal_id: string;
  execution_mode: string;
  dry_run: boolean;
  orders: Array<{
    id: string;
    side: string;
    quantity_or_amount: number;
    execution_rail: string;
    status: string;
    external_order_id: string | null;
  }>;
}> {
  return apiFetch('/api/v1/personalization/execute-proposal', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

// --- Authenticated Client Summary & Rail Accounts ---

export async function fetchMeSummary(): Promise<MeSummaryResponse> {
  return apiFetch<MeSummaryResponse>('/api/v1/personalization/me/summary');
}

export async function fetchMyRailAccounts(): Promise<RailAccountSummary[]> {
  const data = await apiFetch<{ rail_accounts: RailAccountSummary[] }>(
    '/api/v1/personalization/me/rail-accounts'
  );
  return data.rail_accounts;
}

export async function upsertMyRailAccount(payload: {
  rail_type: 'BSE_STAR_MF' | 'MFAPIS' | 'ASSETPLUS' | 'DHAN' | 'ZERODHA';
  external_account_ref: string;
  mandate_id?: string | null;
  mandate_status?: 'PENDING' | 'ACTIVE' | 'REVOKED' | 'NONE';
  kyc_status?: 'PENDING' | 'VERIFIED' | 'REJECTED';
  access_token?: string | null;
}): Promise<RailAccountSummary> {
  const data = await apiFetch<{ rail_account: RailAccountSummary }>(
    '/api/v1/personalization/me/rail-accounts',
    {
      method: 'POST',
      body: JSON.stringify(payload),
    }
  );
  return data.rail_account;
}

export async function deleteMyAccount(): Promise<{
  status: string;
  sebi_audit_records_retained: boolean;
}> {
  return apiFetch('/api/v1/personalization/me/account', {
    method: 'DELETE',
  });
}

// --- Phase 2: SEBI IA 2026 Compliance ---

export interface PublicDisclosuresResponse {
  entity_name: string;
  sebi_reg_number: string;
  basl_membership_id: string;
  principal_officer_name: string;
  principal_officer_email: string;
  grievance_officer_name: string;
  grievance_officer_email: string;
  scores_url: string;
  smart_odr_url: string;
  investor_charter_md: string;
  last_audit_status: string;
  monthly_complaints: Array<{
    month: string;
    received: number;
    resolved: number;
    pending: number;
  }>;
}

export interface OnboardingGateStatus {
  client_id: string;
  onboarding_status: 'PENDING_KYC' | 'PENDING_ESIGN' | 'PENDING_IPS' | 'READY_FOR_ADVICE';
  kra_status: string;
  kra_agency: string | null;
  esign_status: string;
  esign_provider: string | null;
  ips_emailed_at: string | null;
}

export async function fetchPublicDisclosures(): Promise<PublicDisclosuresResponse> {
  return apiFetch<PublicDisclosuresResponse>('/api/v1/compliance/disclosures');
}

export async function fetchOnboardingStatus(): Promise<OnboardingGateStatus> {
  return apiFetch<OnboardingGateStatus>('/api/v1/compliance/onboarding-status');
}

export async function requestIpsEmail(recipientEmail?: string): Promise<{
  client_id: string;
  onboarding_status: string;
  ips_pdf_sha256: string;
  ses_message_id: string | null;
  ips_emailed_at: string | null;
}> {
  return apiFetch('/api/v1/compliance/ips/request', {
    method: 'POST',
    body: JSON.stringify({ recipient_email: recipientEmail || null }),
  });
}

export interface HouseholdMemberRecord {
  id: string;
  full_name: string;
  relationship_type: string;
  pan_hash_prefix: string;
}

export interface HouseholdResponse {
  household: { id: string; household_name: string } | null;
  members: HouseholdMemberRecord[];
}

export async function fetchMyHousehold(): Promise<HouseholdResponse> {
  return apiFetch<HouseholdResponse>('/api/v1/compliance/households/me');
}

export async function createMyHousehold(payload: {
  household_name: string;
  members: Array<{ full_name: string; relationship_type: string; pan: string }>;
}): Promise<{ household_id: string; household_name: string; member_count: number }> {
  return apiFetch('/api/v1/compliance/households', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

// --- Phase 3: Retention (OTP Pull, Family X-Ray, Multi-Bank, Timeline, Alerts) ---

export interface ClientBankAccount {
  id: string;
  account_holder_name: string;
  account_masked: string;
  ifsc: string;
  bank_name: string;
  is_primary: boolean;
  penny_drop_verified: boolean;
  mandate_ref: string | null;
}

export interface OrderTimelineItem {
  proposal_id: string;
  stage: string;
  created_at: string | null;
  orders: Array<{
    id: string;
    instrument_id: string;
    side: string;
    quantity_or_amount: number;
    status: string;
    sequence_order: number;
  }>;
}

export interface ClientNotificationItem {
  id: string;
  event_type: string;
  title: string;
  body: string;
  status: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface FamilyXrayResponse {
  household_id: string | null;
  member_client_count: number;
  total_lots: number;
  xray: {
    total_value_inr?: number;
    regular_plan_value_inr?: number;
    annual_commission_drag_inr?: number;
    [key: string]: unknown;
  };
}

export async function initiateOtpPull(payload: {
  mobile: string;
  pan: string;
  provider?: 'MF_CENTRAL' | 'SETU_AA';
}): Promise<{
  session_id: string;
  provider: string;
  status: string;
  expires_at: string;
}> {
  return apiFetch('/api/v1/retention/otp-pull/initiate', {
    method: 'POST',
    body: JSON.stringify({ provider: 'MF_CENTRAL', ...payload }),
  });
}

export async function verifyOtpPull(payload: {
  session_id: string;
  otp: string;
}): Promise<{
  session_id: string;
  provider: string;
  status: string;
  lots: Array<Record<string, unknown>>;
  xray: {
    total_value_inr?: number;
    regular_plan_value_inr?: number;
    annual_commission_drag_inr?: number;
    [key: string]: unknown;
  };
}> {
  return apiFetch('/api/v1/retention/otp-pull/verify', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchFamilyXray(): Promise<FamilyXrayResponse> {
  return apiFetch<FamilyXrayResponse>('/api/v1/retention/family-xray');
}

export async function fetchMyBanks(): Promise<ClientBankAccount[]> {
  const data = await apiFetch<{ banks: ClientBankAccount[] }>('/api/v1/retention/banks');
  return data.banks;
}

export async function addMyBank(payload: {
  account_holder_name: string;
  account_number: string;
  ifsc: string;
  bank_name: string;
  is_primary?: boolean;
  mandate_ref?: string | null;
}): Promise<{
  id: string;
  account_masked: string;
  ifsc: string;
  bank_name: string;
  is_primary: boolean;
}> {
  return apiFetch('/api/v1/retention/banks', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchOrderTimeline(): Promise<OrderTimelineItem[]> {
  const data = await apiFetch<{ timeline: OrderTimelineItem[] }>('/api/v1/retention/orders/timeline');
  return data.timeline;
}

export async function fetchMyNotifications(): Promise<ClientNotificationItem[]> {
  const data = await apiFetch<{ notifications: ClientNotificationItem[] }>(
    '/api/v1/retention/notifications/me'
  );
  return data.notifications;
}
