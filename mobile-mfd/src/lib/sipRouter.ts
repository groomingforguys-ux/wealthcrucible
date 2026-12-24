export interface AssetSplit {
  Equity: number;
  Debt: number;
  Hybrid: number;
}

export interface SipRoutingInput {
  monthlySipInr: number;
  targetSplit: AssetSplit;
  actualSplit: AssetSplit;
}

export interface SipRoutingResult {
  status: 'On Target' | 'Rebalance via SIP';
  equityDriftPct: number;
  standardInr: AssetSplit;
  routedInr: AssetSplit;
  reason: string;
}

function roundTo500(val: number): number {
  return Math.max(0, Math.round(val / 500) * 500);
}

function normalizeToSum(
  raw: AssetSplit,
  total: number
): AssetSplit {
  const safeTotal = Math.max(0, Math.round(total / 500) * 500 || total);
  const rounded: AssetSplit = {
    Equity: roundTo500(raw.Equity),
    Debt: roundTo500(raw.Debt),
    Hybrid: roundTo500(raw.Hybrid),
  };
  let diff = safeTotal - (rounded.Equity + rounded.Debt + rounded.Hybrid);
  if (diff !== 0) {
    // Apply rounding residual to the largest active sleeve so total is exact
    const keys: Array<keyof AssetSplit> = ['Debt', 'Equity', 'Hybrid'];
    keys.sort((a, b) => rounded[b] - rounded[a]);
    const targetKey = keys[0];
    rounded[targetKey] = Math.max(0, rounded[targetKey] + diff);
  }
  return rounded;
}

/**
 * Computes an AMFI-compliant fresh-flow SIP routing split.
 * Directs next month's fresh SIP instalments toward underweight asset classes
 * to move back toward target allocation without unnecessary selling.
 */
export function computeDriftAwareSipSplit({
  monthlySipInr,
  targetSplit,
  actualSplit,
}: SipRoutingInput): SipRoutingResult {
  const total = Math.max(1000, Math.round(monthlySipInr));
  const targetSum = targetSplit.Equity + targetSplit.Debt + targetSplit.Hybrid || 100;
  const normTarget: AssetSplit = {
    Equity: (targetSplit.Equity / targetSum) * 100,
    Debt: (targetSplit.Debt / targetSum) * 100,
    Hybrid: (targetSplit.Hybrid / targetSum) * 100,
  };

  const actualSum = actualSplit.Equity + actualSplit.Debt + actualSplit.Hybrid || 100;
  const normActual: AssetSplit = {
    Equity: (actualSplit.Equity / actualSum) * 100,
    Debt: (actualSplit.Debt / actualSum) * 100,
    Hybrid: (actualSplit.Hybrid / actualSum) * 100,
  };

  const standardInr = normalizeToSum(
    {
      Equity: (normTarget.Equity / 100) * total,
      Debt: (normTarget.Debt / 100) * total,
      Hybrid: (normTarget.Hybrid / 100) * total,
    },
    total
  );

  const equityDrift = Math.round(normActual.Equity - normTarget.Equity);
  const debtDrift = normActual.Debt - normTarget.Debt;
  const hybridDrift = normActual.Hybrid - normTarget.Hybrid;
  const maxAbsDrift = Math.max(
    Math.abs(normActual.Equity - normTarget.Equity),
    Math.abs(debtDrift),
    Math.abs(hybridDrift)
  );

  if (maxAbsDrift <= 3) {
    return {
      status: 'On Target',
      equityDriftPct: equityDrift,
      standardInr,
      routedInr: standardInr,
      reason: 'Portfolio is within ±3% of target — keep your regular SIP split.',
    };
  }

  // Shift up to 60% of the overweight delta into underweight sleeves
  const shiftPct = Math.min(35, Math.abs(equityDrift) * 0.6);
  const shiftInr = (shiftPct / 100) * total;

  if (equityDrift > 3) {
    const newEq = Math.max(0, standardInr.Equity - shiftInr);
    const actualShift = standardInr.Equity - newEq;
    const debtGap = Math.max(0, normTarget.Debt - normActual.Debt);
    const hybridGap = Math.max(0, normTarget.Hybrid - normActual.Hybrid);
    const gapSum = debtGap + hybridGap;

    const debtShare = gapSum > 0 ? debtGap / gapSum : normTarget.Hybrid > 0 ? 0.7 : 1;
    const hybridShare = 1 - debtShare;

    const routedInr = normalizeToSum(
      {
        Equity: newEq,
        Debt: standardInr.Debt + actualShift * debtShare,
        Hybrid: standardInr.Hybrid + actualShift * hybridShare,
      },
      total
    );

    return {
      status: 'Rebalance via SIP',
      equityDriftPct: equityDrift,
      standardInr,
      routedInr,
      reason: `Equity is ${equityDrift}% above target — route more of next month's SIP into Debt to rebalance without selling.`,
    };
  }

  if (equityDrift < -3) {
    const under = Math.abs(equityDrift);
    const newEq = Math.min(total, standardInr.Equity + shiftInr);
    const actualShift = newEq - standardInr.Equity;
    const debtOver = Math.max(0, normActual.Debt - normTarget.Debt);
    const hybridOver = Math.max(0, normActual.Hybrid - normTarget.Hybrid);
    const overSum = debtOver + hybridOver;

    const debtCutShare = overSum > 0 ? debtOver / overSum : normTarget.Hybrid > 0 ? 0.7 : 1;
    const hybridCutShare = 1 - debtCutShare;

    const routedInr = normalizeToSum(
      {
        Equity: newEq,
        Debt: Math.max(0, standardInr.Debt - actualShift * debtCutShare),
        Hybrid: Math.max(0, standardInr.Hybrid - actualShift * hybridCutShare),
      },
      total
    );

    return {
      status: 'Rebalance via SIP',
      equityDriftPct: equityDrift,
      standardInr,
      routedInr,
      reason: `Equity is ${under}% below target — route more of next month's SIP into Equity to add units on dips without selling Debt.`,
    };
  }

  return {
    status: 'On Target',
    equityDriftPct: equityDrift,
    standardInr,
    routedInr: standardInr,
    reason: 'Allocation is close to target — keep your regular SIP split.',
  };
}
