export const MFD_NAME = (
  process.env.NEXT_PUBLIC_MFD_NAME || "Sikka Wealth"
).trim();

export const MFD_ARN = (
  process.env.NEXT_PUBLIC_MFD_ARN || "ARN registration in progress"
).trim();

export const MFD_ROLE_LABEL = "AMFI-registered Mutual Fund Distributor";

export const IOS_APP_URL = (
  process.env.NEXT_PUBLIC_IOS_APP_URL || ""
).trim();

export const ANDROID_APP_URL = (
  process.env.NEXT_PUBLIC_ANDROID_APP_URL || ""
).trim();

export interface MfdBasketSpec {
  id: "conservative" | "moderate" | "aggressive";
  name: string;
  planLabel: string;
  riskProfile: string;
  horizon: string;
  description: string;
  allocation: Array<{ label: string; pct: number }>;
  rebalanceCadence: string;
}

export const MFD_BASKETS: MfdBasketSpec[] = [
  {
    id: "conservative",
    name: "Conservative",
    planLabel: "Regular Growth Plans",
    riskProfile: "Lower volatility",
    horizon: "2 – 4 years",
    description:
      "Steady compounding with mostly debt and arbitrage mutual funds plus a light equity sleeve.",
    allocation: [
      { label: "Short-Duration & Corporate Debt MFs", pct: 55 },
      { label: "Arbitrage & Hybrid Stability MFs", pct: 25 },
      { label: "Large-Cap & Flexi-Cap Equity MFs", pct: 20 },
    ],
    rebalanceCadence: "Semi-annual drift review",
  },
  {
    id: "moderate",
    name: "Moderate",
    planLabel: "Regular Growth Plans",
    riskProfile: "Balanced growth",
    horizon: "5 – 7 years",
    description:
      "Balances long-term equity growth with debt and hybrid cushions to smooth out market swings.",
    allocation: [
      { label: "Core Flexi-Cap & Large-Cap Equity MFs", pct: 45 },
      { label: "Mid-Cap Equity MFs", pct: 15 },
      { label: "Debt & Dynamic Asset Hybrid MFs", pct: 40 },
    ],
    rebalanceCadence: "Quarterly drift review",
  },
  {
    id: "aggressive",
    name: "Aggressive",
    planLabel: "Regular Growth Plans",
    riskProfile: "Higher growth potential",
    horizon: "7+ years",
    description:
      "Long-term growth across core, mid-cap, and small-cap equity funds with a small debt buffer.",
    allocation: [
      { label: "Core Flexi-Cap & Large-Cap Equity MFs", pct: 50 },
      { label: "Mid-Cap & Small-Cap Equity MFs", pct: 35 },
      { label: "Short-Duration Debt Cushion MFs", pct: 15 },
    ],
    rebalanceCadence: "Quarterly drift review",
  },
];

export interface AssetSplit {
  Equity: number;
  Debt: number;
  Hybrid: number;
}

export interface SipRoutingResult {
  status: "On Target" | "Rebalance via SIP";
  equityDriftPct: number;
  standardInr: AssetSplit;
  routedInr: AssetSplit;
  reason: string;
}

function roundTo500(val: number): number {
  return Math.max(0, Math.round(val / 500) * 500);
}

function normalizeSplit(raw: AssetSplit, total: number): AssetSplit {
  const safeTotal = Math.max(0, Math.round(total / 500) * 500 || total);
  const rounded: AssetSplit = {
    Equity: roundTo500(raw.Equity),
    Debt: roundTo500(raw.Debt),
    Hybrid: roundTo500(raw.Hybrid),
  };
  const diff = safeTotal - (rounded.Equity + rounded.Debt + rounded.Hybrid);
  if (diff !== 0) {
    const keys: Array<keyof AssetSplit> = ["Debt", "Equity", "Hybrid"];
    keys.sort((a, b) => rounded[b] - rounded[a]);
    rounded[keys[0]] = Math.max(0, rounded[keys[0]] + diff);
  }
  return rounded;
}

export function computeDriftAwareSipSplit(params: {
  monthlySipInr: number;
  targetSplit: AssetSplit;
  actualSplit: AssetSplit;
}): SipRoutingResult {
  const total = Math.max(1000, Math.round(params.monthlySipInr));
  const tSum =
    params.targetSplit.Equity +
      params.targetSplit.Debt +
      params.targetSplit.Hybrid || 100;
  const target: AssetSplit = {
    Equity: (params.targetSplit.Equity / tSum) * 100,
    Debt: (params.targetSplit.Debt / tSum) * 100,
    Hybrid: (params.targetSplit.Hybrid / tSum) * 100,
  };
  const aSum =
    params.actualSplit.Equity +
      params.actualSplit.Debt +
      params.actualSplit.Hybrid || 100;
  const actual: AssetSplit = {
    Equity: (params.actualSplit.Equity / aSum) * 100,
    Debt: (params.actualSplit.Debt / aSum) * 100,
    Hybrid: (params.actualSplit.Hybrid / aSum) * 100,
  };

  const standardInr = normalizeSplit(
    {
      Equity: (target.Equity / 100) * total,
      Debt: (target.Debt / 100) * total,
      Hybrid: (target.Hybrid / 100) * total,
    },
    total
  );
  const equityDrift = Math.round(actual.Equity - target.Equity);

  if (Math.abs(equityDrift) <= 3) {
    return {
      status: "On Target",
      equityDriftPct: equityDrift,
      standardInr,
      routedInr: standardInr,
      reason: "Portfolio is within ±3% of target — keep your regular SIP split.",
    };
  }

  const shiftInr = (Math.min(35, Math.abs(equityDrift) * 0.6) / 100) * total;
  if (equityDrift > 3) {
    const newEq = Math.max(0, standardInr.Equity - shiftInr);
    const actualShift = standardInr.Equity - newEq;
    const routedInr = normalizeSplit(
      {
        Equity: newEq,
        Debt: standardInr.Debt + actualShift,
        Hybrid: standardInr.Hybrid,
      },
      total
    );
    return {
      status: "Rebalance via SIP",
      equityDriftPct: equityDrift,
      standardInr,
      routedInr,
      reason: `Equity is +${equityDrift}% above target — route more fresh SIP into Debt without selling.`,
    };
  }

  const newEq = Math.min(total, standardInr.Equity + shiftInr);
  const actualShift = newEq - standardInr.Equity;
  const routedInr = normalizeSplit(
    {
      Equity: newEq,
      Debt: Math.max(0, standardInr.Debt - actualShift),
      Hybrid: standardInr.Hybrid,
    },
    total
  );
  return {
    status: "Rebalance via SIP",
    equityDriftPct: equityDrift,
    standardInr,
    routedInr,
    reason: `Equity is ${Math.abs(equityDrift)}% below target — route more fresh SIP into Equity without selling.`,
  };
}
