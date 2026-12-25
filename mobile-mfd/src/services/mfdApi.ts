import { API_BASE_URL } from '../lib/mfdConfig';
import type {
  AlertItem,
  AssetClass,
  BasketId,
  ConsentType,
  HoldingItem,
  PortfolioSnapshot,
  TransactionIntent,
} from '../types';

function inferAssetClass(raw: Record<string, unknown>): AssetClass {
  const text = String(
    raw.asset_class || raw.category || raw.scheme_name || raw.name || ''
  ).toLowerCase();
  if (text.includes('arbitrage')) return 'Arbitrage';
  if (
    text.includes('hybrid') ||
    text.includes('balanced') ||
    text.includes('advantage') ||
    text.includes('multi asset')
  ) {
    return 'Hybrid';
  }
  if (
    text.includes('debt') ||
    text.includes('bond') ||
    text.includes('liquid') ||
    text.includes('gilt') ||
    text.includes('overnight') ||
    text.includes('duration') ||
    text.includes('money market') ||
    text.includes('treasury')
  ) {
    return 'Debt';
  }
  return 'Equity';
}

function normalizeSkew(
  rawSkew: Record<string, unknown> | undefined,
  holdings: HoldingItem[]
): Record<AssetClass, number> {
  const totals: Record<AssetClass, number> = {
    Equity: 0,
    Debt: 0,
    Hybrid: 0,
    Arbitrage: 0,
  };
  if (rawSkew && typeof rawSkew === 'object') {
    let anyVal = false;
    for (const [k, v] of Object.entries(rawSkew)) {
      const n = Number(v);
      if (!Number.isFinite(n)) continue;
      anyVal = true;
      const lower = k.toLowerCase();
      if (lower.includes('arbitrage')) totals.Arbitrage += n;
      else if (lower.includes('hybrid')) totals.Hybrid += n;
      else if (lower.includes('debt') || lower.includes('bond') || lower.includes('cash'))
        totals.Debt += n;
      else totals.Equity += n;
    }
    if (anyVal) {
      return {
        Equity: Math.round(totals.Equity),
        Debt: Math.round(totals.Debt),
        Hybrid: Math.round(totals.Hybrid),
        Arbitrage: Math.round(totals.Arbitrage),
      };
    }
  }
  const sum = holdings.reduce((acc, h) => acc + h.currentValueInr, 0);
  if (sum <= 0) return totals;
  for (const h of holdings) {
    totals[h.assetClass] += (h.currentValueInr / sum) * 100;
  }
  return {
    Equity: Math.round(totals.Equity),
    Debt: Math.round(totals.Debt),
    Hybrid: Math.round(totals.Hybrid),
    Arbitrage: Math.round(totals.Arbitrage),
  };
}

export async function uploadCasPdf(params: {
  uri: string;
  name: string;
  mimeType?: string;
  password?: string;
  targetBasketId?: BasketId;
}): Promise<PortfolioSnapshot> {
  const form = new FormData();
  form.append('file', {
    uri: params.uri,
    name: params.name || 'cas.pdf',
    type: params.mimeType || 'application/pdf',
  } as unknown as Blob);
  form.append('password', params.password || '');
  if (params.targetBasketId) {
    form.append('target_basket_slug', params.targetBasketId);
  }

  const res = await fetch(`${API_BASE_URL}/api/v1/personalization/xray/upload-cas`, {
    method: 'POST',
    body: form,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      data?.detail ||
        'Could not parse this CAS PDF. Check the file password (usually PAN in uppercase) and try again.'
    );
  }

  const rawLots: Array<Record<string, unknown>> = Array.isArray(data?.lots)
    ? data.lots
    : [];
  const xray = (data?.xray || {}) as Record<string, unknown>;

  const totalValueInr =
    Number(xray.total_value_inr ?? xray.total_value) ||
    rawLots.reduce(
      (sum, lot) =>
        sum +
        Number(
          lot.current_value ??
            lot.market_value_inr ??
            lot.current_value_inr ??
            lot.market_value ??
            lot.value ??
            0
        ),
      0
    );

  const holdings: HoldingItem[] = rawLots.map((lot, idx) => {
    const val = Number(
      lot.current_value ??
        lot.market_value_inr ??
        lot.current_value_inr ??
        lot.market_value ??
        lot.value ??
        0
    );
    const name = String(lot.name || lot.scheme_name || lot.security_name || `Scheme ${idx + 1}`);
    const assetClass = inferAssetClass(lot);
    return {
      id: `${lot.isin || 'lot'}-${idx}`,
      isin: String(lot.isin || '—'),
      name,
      amc: String(lot.amc || lot.fund_house || name.split(' ')[0] || 'Mutual Fund'),
      folio: String(lot.folio_or_dp || lot.folio || lot.folio_number || '—'),
      category: String(lot.category || `${assetClass} Mutual Fund`),
      assetClass,
      units: Number(lot.units ?? lot.quantity ?? 0),
      currentValueInr: val,
      planType: name.toLowerCase().includes('regular') ? 'Regular Growth' : 'Growth',
      weightPct: totalValueInr > 0 ? (val / totalValueInr) * 100 : 0,
    };
  });

  const rawConc: Array<Record<string, unknown>> = Array.isArray(xray.concentration_alerts)
    ? xray.concentration_alerts
    : [];
  const concentrationAlerts: AlertItem[] = rawConc.map((a, i) => ({
    id: `conc-${i}`,
    title: `${String(a.name || 'Scheme')} (${Number(a.weight_pct || 0).toFixed(1)}%)`,
    detail: String(a.reason || 'High single-scheme concentration detected.'),
    severity: 'warning',
  }));

  const rawDup: Array<unknown> = Array.isArray(xray.duplicate_folio_alerts)
    ? xray.duplicate_folio_alerts
    : [];
  const duplicateFolioAlerts: AlertItem[] = rawDup.map((d, i) => ({
    id: `dup-${i}`,
    title: 'Duplicate folio detected',
    detail:
      typeof d === 'string'
        ? d
        : String((d as Record<string, unknown>)?.detail || JSON.stringify(d)),
    severity: 'info',
  }));

  return {
    source: 'cas',
    fileName: params.name,
    asOfLabel: `CAS uploaded (${params.name})`,
    totalValueInr,
    schemeCount: holdings.length,
    holdings: holdings.sort((a, b) => b.currentValueInr - a.currentValueInr),
    assetClassPct: normalizeSkew(
      xray.asset_class_skew_pct as Record<string, unknown> | undefined,
      holdings
    ),
    concentrationAlerts,
    duplicateFolioAlerts,
  };
}

export async function submitBasketRequest(params: {
  name: string;
  email: string;
  phone?: string;
  basketId: BasketId;
  basketName: string;
  intent: TransactionIntent;
  amountInr?: number;
  sipAmountInr?: number;
  lumpsumAmountInr?: number;
  sipDayOfMonth?: number;
  note?: string;
  totalPortfolioInr?: number;
}): Promise<{ lead_id: string; message: string }> {
  const parts = [params.intent, params.basketName];
  if (params.intent === 'Both') {
    if (params.sipAmountInr) {
      parts.push(`SIP ₹${Math.round(params.sipAmountInr)}/mo`);
    }
    if (params.lumpsumAmountInr) {
      parts.push(`Lump ₹${Math.round(params.lumpsumAmountInr)}`);
    }
    if (params.sipDayOfMonth) {
      parts.push(`Debit ${params.sipDayOfMonth}th`);
    }
  } else if (params.intent === 'SIP') {
    const amt = params.sipAmountInr || params.amountInr;
    if (amt) parts.push(`₹${Math.round(amt)}/mo`);
    if (params.sipDayOfMonth) parts.push(`Debit ${params.sipDayOfMonth}th`);
  } else {
    const amt = params.lumpsumAmountInr || params.amountInr;
    if (amt) parts.push(`₹${Math.round(amt)}`);
  }
  if (params.note) {
    parts.push(params.note);
  }
  const details = `${params.name.trim()} [${parts.join(' | ')}]`;

  const res = await fetch(`${API_BASE_URL}/api/v1/waitlist`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: details.slice(0, 195),
      email: params.email.trim().toLowerCase(),
      phone: params.phone?.trim() || null,
      interest: 'mutual_funds',
      utm_source: 'mfd_mobile_basket_request',
      lead_tier: params.totalPortfolioInr && params.totalPortfolioInr >= 500000 ? 'priority_xray' : 'general',
      xray_total_inr: params.totalPortfolioInr || null,
    }),
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      data?.detail || 'Could not submit your request. Please check your details and try again.'
    );
  }
  return {
    lead_id: String(data.lead_id || 'SUBMITTED'),
    message:
      'Request received by the Sikka Mutual Funds distribution desk. We will share your execution link once confirmed.',
  };
}

export async function deleteAccountRemote(accessToken: string): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/api/v1/personalization/me/account`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
  if (res.status === 404) {
    // User has a Cognito login without a server-side client profile record yet.
    return;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.detail || 'Unable to delete account right now. Please try again.');
  }
}

export async function postConsentAudit(params: {
  email: string;
  name?: string;
  consent_type: ConsentType;
  policy_version: string;
  granted: boolean;
  basket_id?: BasketId;
  risk_score?: number;
  suitability_answers?: Record<string, unknown>;
}): Promise<{ status: string; audit_id?: string } | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/mfd/consent-audit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: params.email.trim().toLowerCase(),
        name: params.name?.trim() || null,
        consent_type: params.consent_type,
        policy_version: params.policy_version,
        granted: params.granted,
        basket_id: params.basket_id || null,
        risk_score: typeof params.risk_score === 'number' ? params.risk_score : null,
        suitability_answers: params.suitability_answers || null,
      }),
    });
    if (!res.ok) return null;
    return (await res.json().catch(() => null)) as { status: string; audit_id?: string } | null;
  } catch {
    // Fail-safe: never block offline UX
    return null;
  }
}

export async function requestMfdAccountDeletion(params: {
  email: string;
  reason?: string;
}): Promise<{ status: string; request_id?: string } | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/mfd/delete-account`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: params.email.trim().toLowerCase(),
        reason: params.reason?.trim() || null,
      }),
    });
    if (!res.ok) return null;
    return (await res.json().catch(() => null)) as { status: string; request_id?: string } | null;
  } catch {
    // Fail-safe: never block local erasure UX
    return null;
  }
}

export async function registerPushToken(params: {
  email: string;
  expoPushToken: string;
  platform: string;
}): Promise<{ status: string; platform: string } | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/mfd/push-token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: params.email.trim().toLowerCase(),
        expo_push_token: params.expoPushToken,
        platform: params.platform,
      }),
    });
    if (!res.ok) return null;
    return (await res.json().catch(() => null)) as { status: string; platform: string } | null;
  } catch {
    return null;
  }
}

export interface MfdProfilePayload {
  email: string;
  name?: string;
  phone?: string;
  basket_id: BasketId;
  risk_score: number;
  horizon_label?: string;
  sip_inr?: number;
  lumpsum_inr?: number;
  goals?: string[];
}

export async function saveMfdProfile(
  payload: MfdProfilePayload
): Promise<{ status: string; email: string; basket_id: string } | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/mfd/profile`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ...payload,
        email: payload.email.trim().toLowerCase(),
      }),
    });
    if (!res.ok) return null;
    return (await res.json().catch(() => null)) as {
      status: string;
      email: string;
      basket_id: string;
    } | null;
  } catch {
    return null;
  }
}

export async function fetchMfdProfile(
  email: string
): Promise<{
  found: boolean;
  profile?: {
    email: string;
    name?: string | null;
    phone?: string | null;
    basket_id: BasketId;
    risk_score: number;
    horizon_label?: string | null;
    sip_inr?: number | null;
    lumpsum_inr?: number | null;
    goals?: string[];
    updated_at?: string | null;
  };
} | null> {
  try {
    const q = encodeURIComponent(email.trim().toLowerCase());
    const res = await fetch(`${API_BASE_URL}/api/v1/mfd/profile?email=${q}`);
    if (!res.ok) return null;
    return (await res.json().catch(() => null)) as {
      found: boolean;
      profile?: {
        email: string;
        name?: string | null;
        phone?: string | null;
        basket_id: BasketId;
        risk_score: number;
        horizon_label?: string | null;
        sip_inr?: number | null;
        lumpsum_inr?: number | null;
        goals?: string[];
        updated_at?: string | null;
      };
    } | null;
  } catch {
    return null;
  }
}
