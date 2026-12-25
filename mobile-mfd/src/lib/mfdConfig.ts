import type {
  BasketId,
  MfdBasketSpec,
  RiskProfileRecord,
  SuitabilityDraft,
} from '../types';

export const API_BASE_URL = (
  process.env.EXPO_PUBLIC_API_BASE_URL || 'https://api.sikkawealth.com'
).replace(/\/+$/, '');

export const MFD_NAME = (
  process.env.EXPO_PUBLIC_MFD_NAME || 'Sikka Wealth'
).trim();

export const MFD_ARN = (process.env.EXPO_PUBLIC_MFD_ARN || '').trim();

export const MFD_ROLE_LABEL = 'AMFI-registered Mutual Fund Distributor';

export const DISCLOSURES_URL = 'https://www.sikkawealth.com/disclosures/';
export const PRIVACY_URL = 'https://www.sikkawealth.com/privacy/';
export const TERMS_URL = 'https://www.sikkawealth.com/terms';
export const SEBI_SCORES_URL = 'https://scores.sebi.gov.in';
export const SMART_ODR_URL = 'https://smartodr.in';
export const GRIEVANCE_EMAIL = 'grievance@sikkawealth.com';
export const DPDP_POLICY_VERSION = '2026-12';

export const MFD_BASKETS: MfdBasketSpec[] = [
  {
    id: 'conservative',
    name: 'Conservative',
    planLabel: 'Regular Growth Plans',
    riskProfile: 'Lower volatility',
    horizon: '2 – 4 years',
    description:
      'Built for capital stability and steadier compounding through short-duration debt, arbitrage, and measured large-cap equity exposure.',
    rebalanceCadence: 'Semi-annual drift review',
    allocation: [
      { label: 'Short-Duration & Corporate Debt MFs', assetClass: 'Debt', pct: 55 },
      { label: 'Arbitrage & Hybrid Stability MFs', assetClass: 'Arbitrage', pct: 25 },
      { label: 'Large-Cap & Flexi-Cap Equity MFs', assetClass: 'Equity', pct: 20 },
    ],
    schemes: [
      {
        name: 'HDFC Short Term Debt Fund - Regular Growth',
        category: 'Short Duration Debt',
        assetClass: 'Debt',
        weightPct: 30,
        role: 'Core accrual & stability',
      },
      {
        name: 'ICICI Prudential Corporate Bond Fund - Regular Growth',
        category: 'Corporate Bond',
        assetClass: 'Debt',
        weightPct: 25,
        role: 'High-grade credit sleeve',
      },
      {
        name: 'Kotak Equity Arbitrage Fund - Regular Growth',
        category: 'Arbitrage',
        assetClass: 'Arbitrage',
        weightPct: 15,
        role: 'Tax-efficient liquidity cushion',
      },
      {
        name: 'SBI Conservative Hybrid Fund - Regular Growth',
        category: 'Conservative Hybrid',
        assetClass: 'Hybrid',
        weightPct: 10,
        role: 'Measured hybrid blend',
      },
      {
        name: 'Parag Parikh Flexi Cap Fund - Regular Growth',
        category: 'Flexi Cap Equity',
        assetClass: 'Equity',
        weightPct: 20,
        role: 'Long-term inflation hedge',
      },
    ],
  },
  {
    id: 'moderate',
    name: 'Moderate',
    planLabel: 'Regular Growth Plans',
    riskProfile: 'Balanced growth',
    horizon: '5 – 7 years',
    description:
      'Balances long-term equity compounding with debt and hybrid cushions to dampen drawdowns across market cycles.',
    rebalanceCadence: 'Quarterly drift review',
    allocation: [
      { label: 'Core Flexi-Cap & Large-Cap Equity MFs', assetClass: 'Equity', pct: 45 },
      { label: 'Mid-Cap Equity MFs', assetClass: 'Equity', pct: 15 },
      { label: 'Debt & Dynamic Asset Hybrid MFs', assetClass: 'Debt', pct: 40 },
    ],
    schemes: [
      {
        name: 'Parag Parikh Flexi Cap Fund - Regular Growth',
        category: 'Flexi Cap Equity',
        assetClass: 'Equity',
        weightPct: 25,
        role: 'Core equity compounder',
      },
      {
        name: 'ICICI Prudential Bluechip Fund - Regular Growth',
        category: 'Large Cap Equity',
        assetClass: 'Equity',
        weightPct: 20,
        role: 'Large-cap anchor',
      },
      {
        name: 'HDFC Mid-Cap Opportunities Fund - Regular Growth',
        category: 'Mid Cap Equity',
        assetClass: 'Equity',
        weightPct: 15,
        role: 'Growth satellite',
      },
      {
        name: 'ICICI Prudential Balanced Advantage Fund - Regular Growth',
        category: 'Dynamic Asset Allocation',
        assetClass: 'Hybrid',
        weightPct: 20,
        role: 'Counter-cyclical cushion',
      },
      {
        name: 'HDFC Short Term Debt Fund - Regular Growth',
        category: 'Short Duration Debt',
        assetClass: 'Debt',
        weightPct: 20,
        role: 'Stability & rebalance reserve',
      },
    ],
  },
  {
    id: 'aggressive',
    name: 'Aggressive',
    planLabel: 'Regular Growth Plans',
    riskProfile: 'Higher growth potential',
    horizon: '7+ years',
    description:
      'Focused on long-horizon wealth creation across diversified core equity, mid-cap, and small-cap mutual fund categories with a disciplined liquidity buffer.',
    rebalanceCadence: 'Quarterly drift review',
    allocation: [
      { label: 'Core Flexi-Cap & Large-Cap Equity MFs', assetClass: 'Equity', pct: 50 },
      { label: 'Mid-Cap & Small-Cap Equity MFs', assetClass: 'Equity', pct: 35 },
      { label: 'Short-Duration Debt Cushion MFs', assetClass: 'Debt', pct: 15 },
    ],
    schemes: [
      {
        name: 'Parag Parikh Flexi Cap Fund - Regular Growth',
        category: 'Flexi Cap Equity',
        assetClass: 'Equity',
        weightPct: 30,
        role: 'Core multi-cap compounder',
      },
      {
        name: 'SBI Bluechip Fund - Regular Growth',
        category: 'Large Cap Equity',
        assetClass: 'Equity',
        weightPct: 20,
        role: 'Large-cap liquidity core',
      },
      {
        name: 'Kotak Emerging Equity Fund - Regular Growth',
        category: 'Mid Cap Equity',
        assetClass: 'Equity',
        weightPct: 20,
        role: 'Mid-cap alpha sleeve',
      },
      {
        name: 'Nippon India Small Cap Fund - Regular Growth',
        category: 'Small Cap Equity',
        assetClass: 'Equity',
        weightPct: 15,
        role: 'High-conviction satellite',
      },
      {
        name: 'HDFC Short Term Debt Fund - Regular Growth',
        category: 'Short Duration Debt',
        assetClass: 'Debt',
        weightPct: 15,
        role: 'Dry-powder & stability sleeve',
      },
    ],
  },
];

export const SUITABILITY_GOALS = [
  'Grow wealth over the long run',
  'Build my retirement fund',
  'Save for a home or child’s education',
  'Keep money steady and accessible',
  'Save taxes while staying invested',
] as const;

export const HORIZON_OPTIONS = [
  { id: 'lt3', label: 'Under 3 years — I’ll need this money soon', sub: 'Protecting what you put in comes first', score: 2 },
  { id: '3to5', label: '3 – 5 years — medium-term milestone', sub: 'A steadier mix keeps surprises small', score: 10 },
  { id: '5to7', label: '5 – 7 years — I can stay patient', sub: 'Enough room to ride out a rough patch', score: 18 },
  { id: '7plus', label: '7+ years — I’m building long-term wealth', sub: 'Time is on your side through full cycles', score: 25 },
] as const;

export const INCOME_OPTIONS = [
  { id: 'variable', label: 'Unpredictable — freelance, commission, or seasonal', sub: 'Extra cushion helps you sleep easy in lean months', score: 1 },
  { id: 'steady', label: 'Reliable — regular salary or stable business', sub: 'Easy to keep monthly SIPs going steadily', score: 7 },
  { id: 'high', label: 'Very secure — dual income or strong surplus', sub: 'Can comfortably ride out dips without touching investments', score: 12 },
] as const;

export const EMERGENCY_OPTIONS = [
  { id: 'lt3', label: 'Less than 3 months of expenses saved', sub: 'Unexpected bills could force an early withdrawal', score: 0 },
  { id: '3to6', label: '3 – 6 months of expenses in bank or FD', sub: 'Covers most surprises without selling funds', score: 7 },
  { id: '6plus', label: '6+ months safely tucked away', sub: 'Your long-term investments stay untouched in tough times', score: 13 },
] as const;

export const DRAWDOWN_OPTIONS = [
  { id: 'exit', label: 'I’d lose sleep and move to safer funds', sub: 'A 20% drop would make me want out right away', score: 0 },
  { id: 'pause', label: 'I’d pause SIPs until things calm down', sub: 'I’d rather wait on the sidelines for clearer skies', score: 9 },
  { id: 'hold', label: 'I’d stay the course and ignore the noise', sub: 'Dips happen — I’d keep my plan running', score: 18 },
  { id: 'add', label: 'I’d see a 20% drop as a sale and invest more', sub: 'Lower prices are a chance to add for the long run', score: 25 },
] as const;

export const EXPERIENCE_OPTIONS = [
  { id: 'beginner', label: 'I’m mostly used to FDs and savings accounts', sub: 'Mutual fund ups and downs are still new to me', score: 0 },
  { id: 'intermediate', label: 'I’ve invested in mutual funds for 2 – 5 years', sub: 'Comfortable holding through normal market swings', score: 8 },
  { id: 'experienced', label: 'I’ve stayed invested for 5+ years', sub: 'Seen sharp crashes and recoveries firsthand', score: 15 },
] as const;

export function computeSuitabilityResult(draft: SuitabilityDraft): {
  score: number;
  basketId: BasketId;
  basket: MfdBasketSpec;
  horizonLabel: string;
  drawdownLabel: string;
  rationaleBullets: string[];
  projected5Y: number;
  projected10Y: number;
  assumedRatePct: number;
} {
  const goalScore =
    draft.goals.includes('Keep money steady and accessible') && draft.goals.length === 1
      ? 2
      : draft.goals.some(
          (g) => g === 'Grow wealth over the long run' || g === 'Build my retirement fund'
        )
      ? 10
      : 6;

  const h = HORIZON_OPTIONS.find((o) => o.id === draft.horizon) || HORIZON_OPTIONS[2];
  const inc = INCOME_OPTIONS.find((o) => o.id === draft.incomeStability) || INCOME_OPTIONS[1];
  const em = EMERGENCY_OPTIONS.find((o) => o.id === draft.emergencyReserve) || EMERGENCY_OPTIONS[1];
  const dd = DRAWDOWN_OPTIONS.find((o) => o.id === draft.drawdownComfort) || DRAWDOWN_OPTIONS[2];
  const exp = EXPERIENCE_OPTIONS.find((o) => o.id === draft.experience) || EXPERIENCE_OPTIONS[1];

  const score = Math.min(
    100,
    Math.max(0, goalScore + h.score + inc.score + em.score + dd.score + exp.score)
  );

  // Hard guardrail: Under 3 years horizon always gets Conservative
  const basketId: BasketId =
    draft.horizon === 'lt3'
      ? 'conservative'
      : score <= 42
      ? 'conservative'
      : score <= 63
      ? 'moderate'
      : 'aggressive';

  const basket = MFD_BASKETS.find((b) => b.id === basketId) || MFD_BASKETS[1];

  // Illustrative blended annual return rates (strictly non-guaranteed)
  const assumedRatePct = basketId === 'conservative' ? 8 : basketId === 'moderate' ? 10.5 : 12;
  const rMonth = assumedRatePct / 100 / 12;
  const sip = draft.investmentMode === 'Lumpsum' ? 0 : draft.sipInr;
  const lump = draft.investmentMode === 'SIP' ? 0 : draft.lumpsumInr;

  const project = (years: number) => {
    const n = years * 12;
    const lumpFv = lump * Math.pow(1 + rMonth, n);
    const sipFv = sip > 0 ? sip * ((Math.pow(1 + rMonth, n) - 1) / rMonth) * (1 + rMonth) : 0;
    return Math.round(lumpFv + sipFv);
  };

  const goalsText =
    draft.goals.length > 0 ? draft.goals.slice(0, 2).join(' & ') : 'balanced growth';

  const rationaleBullets = [
    `Matched for your ${h.label.split(' — ')[0].toLowerCase()} timeline and ${goalsText}.`,
    `Aligned with how you handle drops: "${dd.label}".`,
    `Reflects your emergency buffer and investing experience.`,
  ];

  return {
    score,
    basketId,
    basket,
    horizonLabel: h.label.split(' — ')[0],
    drawdownLabel: dd.label,
    rationaleBullets,
    projected5Y: project(5),
    projected10Y: project(10),
    assumedRatePct,
  };
}

export const DEFAULT_RISK_PROFILE: RiskProfileRecord = {
  basketId: 'moderate',
  score: 54,
  horizonLabel: '5 – 7 years',
  drawdownComfortLabel: 'I’d stay the course and ignore the noise',
  completedAt: 'Not completed yet',
  answers: {},
};
