import type {
  BasketId,
  MfdBasketSpec,
  PortfolioSnapshot,
  RiskProfileRecord,
  SuitabilityDraft,
} from '../types';

export const API_BASE_URL = (
  process.env.EXPO_PUBLIC_API_BASE_URL || 'https://api.sikkawealth.com'
).replace(/\/+$/, '');

export const MFD_NAME = (
  process.env.EXPO_PUBLIC_MFD_NAME || 'Sikka Wealth'
).trim();

export const MFD_ARN = (
  process.env.EXPO_PUBLIC_MFD_ARN || 'ARN registration in progress'
).trim();

export const MFD_ROLE_LABEL = 'AMFI-registered Mutual Fund Distributor';

export const DISCLOSURES_URL = 'https://www.sikkawealth.com/disclosures/';
export const PRIVACY_URL = 'https://www.sikkawealth.com/privacy/';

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
  'Long-term Wealth Creation',
  'Retirement Corpus',
  'Home / Child Education',
  'Stability & Liquidity',
  'Tax-Efficient Growth',
] as const;

export const HORIZON_OPTIONS = [
  { id: 'lt3', label: 'Under 3 years', sub: 'Liquidity & capital stability come first', score: 5 },
  { id: '3to5', label: '3 – 5 years', sub: 'Moderate horizon suited to debt-led balance', score: 12 },
  { id: '5to7', label: '5 – 7 years', sub: 'Full cycle room for balanced compounding', score: 19 },
  { id: '7plus', label: '7+ years', sub: 'Long runway to ride out short-term dips', score: 25 },
] as const;

export const INCOME_OPTIONS = [
  { id: 'variable', label: 'Variable or seasonal income', sub: 'Higher cushion protects monthly flexibility', score: 4 },
  { id: 'steady', label: 'Steady salaried / business cash flow', sub: 'Supports consistent monthly SIPs', score: 8 },
  { id: 'high', label: 'Highly predictable multi-source income', sub: 'Strong capacity to stay invested through dips', score: 12 },
] as const;

export const EMERGENCY_OPTIONS = [
  { id: 'lt3', label: 'Under 3 months of expenses', sub: 'Keep near-term reserves outside equity MFs', score: 3 },
  { id: '3to6', label: '3 – 6 months of expenses', sub: 'Moderate liquid buffer in bank or FD', score: 8 },
  { id: '6plus', label: '6+ months liquid reserve', sub: 'Protects your mutual fund SIPs from forced exits', score: 13 },
] as const;

export const DRAWDOWN_OPTIONS = [
  { id: 'exit', label: 'Move to safer debt or arbitrage funds', sub: 'A 20% decline feels too uncomfortable', score: 4 },
  { id: 'pause', label: 'Pause new SIPs until markets steady', sub: 'Prefer moderated swings over top upside', score: 12 },
  { id: 'hold', label: 'Stay invested and keep SIPs running', sub: 'Stick to target asset allocation', score: 20 },
  { id: 'add', label: 'Add capital at lower NAVs', sub: 'Treat sharp dips as long-term entry points', score: 25 },
] as const;

export const EXPERIENCE_OPTIONS = [
  { id: 'beginner', label: 'New to mutual funds', sub: 'Mostly familiar with FDs and savings accounts', score: 4 },
  { id: 'intermediate', label: '2 – 5 years invested', sub: 'Comfortable with diversified equity & hybrid MFs', score: 10 },
  { id: 'experienced', label: '5+ years across market cycles', sub: 'Familiar with mid-cap & small-cap volatility', score: 15 },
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
  const goalScore = draft.goals.includes('Stability & Liquidity') && draft.goals.length === 1
    ? 4
    : draft.goals.some((g) => g === 'Long-term Wealth Creation' || g === 'Retirement Corpus')
      ? 10
      : 7;

  const h = HORIZON_OPTIONS.find((o) => o.id === draft.horizon) || HORIZON_OPTIONS[2];
  const inc = INCOME_OPTIONS.find((o) => o.id === draft.incomeStability) || INCOME_OPTIONS[1];
  const em = EMERGENCY_OPTIONS.find((o) => o.id === draft.emergencyReserve) || EMERGENCY_OPTIONS[1];
  const dd = DRAWDOWN_OPTIONS.find((o) => o.id === draft.drawdownComfort) || DRAWDOWN_OPTIONS[2];
  const exp = EXPERIENCE_OPTIONS.find((o) => o.id === draft.experience) || EXPERIENCE_OPTIONS[1];

  const score = Math.min(100, Math.max(0, goalScore + h.score + inc.score + em.score + dd.score + exp.score));
  const basketId: BasketId = score < 44 ? 'conservative' : score < 70 ? 'moderate' : 'aggressive';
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

  const goalsText = draft.goals.length > 0 ? draft.goals.slice(0, 2).join(' & ') : 'balanced mutual fund growth';

  const rationaleBullets = [
    `Matched for your ${h.label.toLowerCase()} horizon and ${goalsText} priority.`,
    `Aligned with your drawdown comfort: "${dd.label}".`,
    `Backed by your ${em.label.toLowerCase()} emergency cushion and ${exp.label.toLowerCase()} experience.`,
  ];

  return {
    score,
    basketId,
    basket,
    horizonLabel: h.label,
    drawdownLabel: dd.label,
    rationaleBullets,
    projected5Y: project(5),
    projected10Y: project(10),
    assumedRatePct,
  };
}

export const DEFAULT_RISK_PROFILE: RiskProfileRecord = {
  basketId: 'moderate',
  score: 12,
  horizonLabel: '5 – 7 years',
  drawdownComfortLabel: 'Stay invested through 15% dips',
  completedAt: 'Sample profile',
  answers: { horizon: 2, drawdown: 2, goal: 2, stability: 2, experience: 2, liquidity: 2 },
};

export const DEMO_PORTFOLIO: PortfolioSnapshot = {
  source: 'demo',
  asOfLabel: 'Sample Portfolio (Demo Mode)',
  totalValueInr: 1845000,
  schemeCount: 6,
  assetClassPct: {
    Equity: 64,
    Debt: 21,
    Hybrid: 10,
    Arbitrage: 5,
  },
  holdings: [
    {
      id: 'h1',
      isin: 'INF879O01019',
      name: 'Parag Parikh Flexi Cap Fund - Regular Growth',
      amc: 'PPFAS Mutual Fund',
      folio: '11204982/31',
      category: 'Flexi Cap Equity',
      assetClass: 'Equity',
      units: 7240.15,
      currentValueInr: 562000,
      planType: 'Regular Growth',
      weightPct: 30.5,
    },
    {
      id: 'h2',
      isin: 'INF109K01BL4',
      name: 'ICICI Prudential Bluechip Fund - Regular Growth',
      amc: 'ICICI Prudential MF',
      folio: '8841203/19',
      category: 'Large Cap Equity',
      assetClass: 'Equity',
      units: 3910.4,
      currentValueInr: 368000,
      planType: 'Regular Growth',
      weightPct: 19.9,
    },
    {
      id: 'h3',
      isin: 'INF179K01CR2',
      name: 'HDFC Mid-Cap Opportunities Fund - Regular Growth',
      amc: 'HDFC Mutual Fund',
      folio: '4092817/04',
      category: 'Mid Cap Equity',
      assetClass: 'Equity',
      units: 1412.88,
      currentValueInr: 251000,
      planType: 'Regular Growth',
      weightPct: 13.6,
    },
    {
      id: 'h4',
      isin: 'INF179K01YM6',
      name: 'HDFC Short Term Debt Fund - Regular Growth',
      amc: 'HDFC Mutual Fund',
      folio: '4092817/04',
      category: 'Short Duration Debt',
      assetClass: 'Debt',
      units: 12915.6,
      currentValueInr: 387500,
      planType: 'Regular Growth',
      weightPct: 21.0,
    },
    {
      id: 'h5',
      isin: 'INF109K01830',
      name: 'ICICI Prudential Balanced Advantage Fund - Regular Growth',
      amc: 'ICICI Prudential MF',
      folio: '9910455/08',
      category: 'Dynamic Asset Allocation',
      assetClass: 'Hybrid',
      units: 2740.0,
      currentValueInr: 184500,
      planType: 'Regular Growth',
      weightPct: 10.0,
    },
    {
      id: 'h6',
      isin: 'INF174K01LC6',
      name: 'Kotak Equity Arbitrage Fund - Regular Growth',
      amc: 'Kotak Mahindra MF',
      folio: '5510291/12',
      category: 'Arbitrage',
      assetClass: 'Arbitrage',
      units: 2518.9,
      currentValueInr: 92000,
      planType: 'Regular Growth',
      weightPct: 5.0,
    },
  ],
  concentrationAlerts: [
    {
      id: 'c1',
      title: 'Single-scheme weight above 25%',
      detail:
        'Parag Parikh Flexi Cap Fund is 30.5% of the sample portfolio. Review allocation alongside your assigned basket during the next cycle.',
      severity: 'warning',
    },
  ],
  duplicateFolioAlerts: [
    {
      id: 'd1',
      title: 'Multiple folios with ICICI Prudential MF',
      detail:
        'Two separate folios detected (8841203/19 and 9910455/08). Consolidating folios simplifies statements and nominee updates.',
      severity: 'info',
    },
  ],
};

export const RISK_QUESTIONS = [
  {
    id: 'horizon',
    prompt: 'When will you need to withdraw most of this mutual fund corpus?',
    options: [
      { label: 'Under 3 years', score: 1 },
      { label: '3 – 7 years', score: 2 },
      { label: '7+ years', score: 3 },
    ],
  },
  {
    id: 'drawdown',
    prompt: 'If markets decline 20% in a year, what would you most likely do?',
    options: [
      { label: 'Shift to lower-volatility debt funds', score: 1 },
      { label: 'Hold steady and continue SIPs', score: 2 },
      { label: 'Add capital via lumpsum / step-up SIP', score: 3 },
    ],
  },
  {
    id: 'goal',
    prompt: 'What matters most for this portfolio right now?',
    options: [
      { label: 'Capital stability and predictable accrual', score: 1 },
      { label: 'Balanced compounding with moderate swings', score: 2 },
      { label: 'Maximum long-term wealth creation', score: 3 },
    ],
  },
  {
    id: 'experience',
    prompt: 'How comfortable are you holding equity mutual funds through full cycles?',
    options: [
      { label: 'New to equity mutual funds', score: 1 },
      { label: 'Comfortable with diversified core funds', score: 2 },
      { label: 'Experienced across mid & small-cap cycles', score: 3 },
    ],
  },
  {
    id: 'liquidity',
    prompt: 'How soon might you need an emergency withdrawal from this corpus?',
    options: [
      { label: 'Could need up to 30% anytime', score: 1 },
      { label: 'Separate emergency fund covers 6 months', score: 2 },
      { label: 'Separate emergency fund covers 12+ months', score: 3 },
    ],
  },
] as const;

export function scoreToBasketId(score: number): BasketId {
  if (score <= 7) return 'conservative';
  if (score <= 11) return 'moderate';
  return 'aggressive';
}
