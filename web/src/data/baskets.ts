export type BasketId = "shield" | "core" | "edge";
export type TimeframeKey = "1Y" | "3Y" | "5Y" | "ALL";

export interface TimeframePerformance {
  cagr: string;
  benchmarkCagr: string;
  alpha: string;
  maxDrawdown: string;
  sharpe: string;
  labels: string[];
  basketSeries: number[];
  benchmarkSeries: number[];
}

export interface AllocationSleeve {
  label: string;
  percentage: number;
  category: "equities" | "gold" | "debt";
  instrumentHint: string;
}

export interface SampleOrderItem {
  symbol: string;
  segment: string;
  weightPct: number;
  executionNote: string;
}

export interface BasketSpec {
  id: BasketId;
  name: string;
  subtitle: string;
  targetCagr: number;
  targetCagrLabel: string;
  rebalanceRule: string;
  rebalanceCadence: string;
  drawdownGuardrail: string;
  executionMode: string;
  description: string;
  allocations: AllocationSleeve[];
  sampleOrders: SampleOrderItem[];
  performanceByTimeframe: Record<TimeframeKey, TimeframePerformance>;
}

export type TimeHorizonOption = "3-5" | "5-10" | "10+";
export type RiskComfortOption = "conservative" | "balanced" | "growth";

export interface PersonalizedInputs {
  horizon: TimeHorizonOption;
  risk: RiskComfortOption;
  capital: number;
}

export interface PersonalizedSleeveAllocation {
  key: "equities" | "gold" | "debt";
  label: string;
  percentage: number;
  amount: number;
  formattedAmount: string;
}

export interface PersonalizedPortfolioResult {
  equitiesPct: number;
  goldPct: number;
  debtPct: number;
  equitiesAmount: number;
  goldAmount: number;
  debtAmount: number;
  sleeves: PersonalizedSleeveAllocation[];
  rebalanceTrigger: string;
  estimatedCagr: number;
  estimatedCagrLabel: string;
  drawdownGuardrail: string;
  taxLotMode: string;
}

export const BASKETS: Record<BasketId, BasketSpec> = {
  shield: {
    id: "shield",
    name: "Sikka SHIELD",
    subtitle: "Low Volatility",
    targetCagr: 11.2,
    targetCagrLabel: "11.2% Target CAGR",
    rebalanceRule: "±3.5% drift or Quarterly",
    rebalanceCadence: "Auto-Rebalance · Quarterly Drift Check",
    drawdownGuardrail: "-6.5% Volatility Cap",
    executionMode: "Whole Shares · Zero Lock-In",
    description:
      "Capital-preservation core combining short-duration sovereign debt, gold ETFs, and low-volatility large caps in your own Demat.",
    allocations: [
      {
        label: "Short-Duration Debt",
        percentage: 45,
        category: "debt",
        instrumentHint: "SDL & Liquid BeES",
      },
      {
        label: "Sovereign Gold ETF",
        percentage: 25,
        category: "gold",
        instrumentHint: "NSE Gold ETF",
      },
      {
        label: "Low-Vol Large Cap",
        percentage: 30,
        category: "equities",
        instrumentHint: "Nifty 100 Low Vol",
      },
    ],
    sampleOrders: [
      {
        symbol: "LIQUIDBEES",
        segment: "Short-Duration Debt",
        weightPct: 45,
        executionNote: "Whole units · NSE",
      },
      {
        symbol: "LOWVOLIETF",
        segment: "Low-Vol Large Cap",
        weightPct: 30,
        executionNote: "Whole units · NSE",
      },
      {
        symbol: "GOLDBEES",
        segment: "Sovereign Gold ETF",
        weightPct: 25,
        executionNote: "Whole units · NSE",
      },
    ],
    performanceByTimeframe: {
      "1Y": {
        cagr: "11.4%",
        benchmarkCagr: "10.1%",
        alpha: "+1.3%",
        maxDrawdown: "-3.8%",
        sharpe: "1.54",
        labels: ["May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr"],
        basketSeries: [100, 101.1, 102.4, 103.0, 104.2, 103.6, 105.1, 106.4, 107.8, 108.9, 110.2, 111.4],
        benchmarkSeries: [100, 102.2, 104.8, 103.1, 105.6, 101.4, 102.9, 104.0, 103.2, 105.8, 108.4, 110.1],
      },
      "3Y": {
        cagr: "11.1%",
        benchmarkCagr: "12.4%",
        alpha: "-1.3%",
        maxDrawdown: "-5.1%",
        sharpe: "1.48",
        labels: ["Q2 '23", "Q3 '23", "Q4 '23", "Q1 '24", "Q2 '24", "Q3 '24", "Q4 '24", "Q1 '25", "Q2 '25", "Q3 '25", "Q4 '25", "Q1 '26"],
        basketSeries: [100, 102.6, 105.8, 108.2, 111.4, 114.9, 117.8, 121.0, 124.5, 128.2, 132.4, 137.1],
        benchmarkSeries: [100, 104.2, 110.5, 113.8, 118.4, 124.0, 120.2, 123.5, 129.8, 133.4, 137.9, 142.0],
      },
      "5Y": {
        cagr: "11.2%",
        benchmarkCagr: "13.2%",
        alpha: "-2.0%",
        maxDrawdown: "-6.2%",
        sharpe: "1.42",
        labels: ["2021", "H2 '21", "2022", "H2 '22", "2023", "H2 '23", "2024", "H2 '24", "2025", "2026"],
        basketSeries: [100, 105.4, 109.8, 115.2, 122.4, 129.8, 138.6, 147.2, 158.4, 170.0],
        benchmarkSeries: [100, 111.0, 104.2, 116.8, 124.5, 138.2, 152.0, 161.4, 173.8, 185.9],
      },
      ALL: {
        cagr: "11.5%",
        benchmarkCagr: "12.8%",
        alpha: "-1.3%",
        maxDrawdown: "-6.5%",
        sharpe: "1.46",
        labels: ["2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"],
        basketSeries: [100, 109.2, 121.8, 136.4, 151.0, 166.2, 186.4, 210.2, 236.8, 266.5],
        benchmarkSeries: [100, 106.4, 119.2, 134.8, 168.4, 176.5, 208.2, 238.6, 264.0, 295.8],
      },
    },
  },
  core: {
    id: "core",
    name: "Sikka CORE",
    subtitle: "Wealth Compounder",
    targetCagr: 18.4,
    targetCagrLabel: "18.4% Target CAGR",
    rebalanceRule: "±3.5% drift or Quarterly",
    rebalanceCadence: "1-Tap Demat Rebalance Ready",
    drawdownGuardrail: "-10.5% Drawdown Guardrail",
    executionMode: "Whole Shares · Zero Lock-In",
    description:
      "Flagship long-term compounder anchored in quality large caps and emerging sector leaders with disciplined tactical cash.",
    allocations: [
      {
        label: "Quality Large Cap",
        percentage: 60,
        category: "equities",
        instrumentHint: "High-ROCE Leaders",
      },
      {
        label: "Emerging Leaders",
        percentage: 30,
        category: "equities",
        instrumentHint: "Midcap Compounders",
      },
      {
        label: "Tactical Cash",
        percentage: 10,
        category: "debt",
        instrumentHint: "Liquid ETF Buffer",
      },
    ],
    sampleOrders: [
      {
        symbol: "NIFTYQLITY",
        segment: "Quality Large Cap",
        weightPct: 60,
        executionNote: "Whole shares · NSE",
      },
      {
        symbol: "MID150BEES",
        segment: "Emerging Leaders",
        weightPct: 30,
        executionNote: "Whole shares · NSE",
      },
      {
        symbol: "LIQUIDCASE",
        segment: "Tactical Cash",
        weightPct: 10,
        executionNote: "Whole units · NSE",
      },
    ],
    performanceByTimeframe: {
      "1Y": {
        cagr: "17.8%",
        benchmarkCagr: "10.1%",
        alpha: "+7.7%",
        maxDrawdown: "-6.4%",
        sharpe: "1.42",
        labels: ["May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr"],
        basketSeries: [100, 102.4, 104.9, 106.1, 108.8, 105.4, 108.2, 110.6, 112.1, 113.9, 115.8, 117.8],
        benchmarkSeries: [100, 102.2, 104.8, 103.1, 105.6, 101.4, 102.9, 104.0, 103.2, 105.8, 108.4, 110.1],
      },
      "3Y": {
        cagr: "18.6%",
        benchmarkCagr: "12.4%",
        alpha: "+6.2%",
        maxDrawdown: "-8.9%",
        sharpe: "1.51",
        labels: ["Q2 '23", "Q3 '23", "Q4 '23", "Q1 '24", "Q2 '24", "Q3 '24", "Q4 '24", "Q1 '25", "Q2 '25", "Q3 '25", "Q4 '25", "Q1 '26"],
        basketSeries: [100, 105.2, 112.4, 117.8, 124.2, 131.6, 129.4, 136.8, 144.2, 151.9, 159.6, 166.8],
        benchmarkSeries: [100, 104.2, 110.5, 113.8, 118.4, 124.0, 120.2, 123.5, 129.8, 133.4, 137.9, 142.0],
      },
      "5Y": {
        cagr: "18.4%",
        benchmarkCagr: "13.2%",
        alpha: "+5.2%",
        maxDrawdown: "-10.2%",
        sharpe: "1.46",
        labels: ["2021", "H2 '21", "2022", "H2 '22", "2023", "H2 '23", "2024", "H2 '24", "2025", "2026"],
        basketSeries: [100, 112.6, 108.4, 121.2, 134.8, 152.4, 171.8, 186.2, 208.4, 232.7],
        benchmarkSeries: [100, 111.0, 104.2, 116.8, 124.5, 138.2, 152.0, 161.4, 173.8, 185.9],
      },
      ALL: {
        cagr: "18.9%",
        benchmarkCagr: "12.8%",
        alpha: "+6.1%",
        maxDrawdown: "-10.5%",
        sharpe: "1.49",
        labels: ["2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"],
        basketSeries: [100, 111.4, 131.2, 154.8, 204.6, 224.2, 274.8, 336.4, 404.2, 474.9],
        benchmarkSeries: [100, 106.4, 119.2, 134.8, 168.4, 176.5, 208.2, 238.6, 264.0, 295.8],
      },
    },
  },
  edge: {
    id: "edge",
    name: "Sikka EDGE",
    subtitle: "High Growth",
    targetCagr: 24.6,
    targetCagrLabel: "24.6% Target CAGR",
    rebalanceRule: "±3.5% drift or Monthly Momentum",
    rebalanceCadence: "Active Momentum · -12% Hard Stop",
    drawdownGuardrail: "-12% Hard Stop",
    executionMode: "Whole Shares · Zero Lock-In",
    description:
      "Concentrated momentum and alpha sleeve built for higher risk budgets, protected by a rules-based -12% hard stop.",
    allocations: [
      {
        label: "Momentum Leaders",
        percentage: 55,
        category: "equities",
        instrumentHint: "Factor Momentum",
      },
      {
        label: "High-Conviction Mid & Small",
        percentage: 35,
        category: "equities",
        instrumentHint: "Earnings Breakouts",
      },
      {
        label: "Tactical Hedge Cash",
        percentage: 10,
        category: "debt",
        instrumentHint: "Liquid Reserve",
      },
    ],
    sampleOrders: [
      {
        symbol: "MOM100",
        segment: "Momentum Leaders",
        weightPct: 55,
        executionNote: "Whole shares · NSE",
      },
      {
        symbol: "ALPHAETF",
        segment: "High-Conviction Mid & Small",
        weightPct: 35,
        executionNote: "Whole shares · NSE",
      },
      {
        symbol: "LIQUIDBEES",
        segment: "Tactical Hedge Cash",
        weightPct: 10,
        executionNote: "Whole units · NSE",
      },
    ],
    performanceByTimeframe: {
      "1Y": {
        cagr: "23.4%",
        benchmarkCagr: "10.1%",
        alpha: "+13.3%",
        maxDrawdown: "-9.2%",
        sharpe: "1.38",
        labels: ["May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr"],
        basketSeries: [100, 103.4, 107.2, 108.5, 112.4, 106.8, 110.9, 114.2, 116.5, 118.4, 121.0, 123.4],
        benchmarkSeries: [100, 102.2, 104.8, 103.1, 105.6, 101.4, 102.9, 104.0, 103.2, 105.8, 108.4, 110.1],
      },
      "3Y": {
        cagr: "25.1%",
        benchmarkCagr: "12.4%",
        alpha: "+12.7%",
        maxDrawdown: "-11.4%",
        sharpe: "1.44",
        labels: ["Q2 '23", "Q3 '23", "Q4 '23", "Q1 '24", "Q2 '24", "Q3 '24", "Q4 '24", "Q1 '25", "Q2 '25", "Q3 '25", "Q4 '25", "Q1 '26"],
        basketSeries: [100, 107.8, 117.4, 125.6, 134.8, 146.2, 140.5, 151.4, 162.8, 173.4, 184.2, 195.8],
        benchmarkSeries: [100, 104.2, 110.5, 113.8, 118.4, 124.0, 120.2, 123.5, 129.8, 133.4, 137.9, 142.0],
      },
      "5Y": {
        cagr: "24.6%",
        benchmarkCagr: "13.2%",
        alpha: "+11.4%",
        maxDrawdown: "-11.8%",
        sharpe: "1.41",
        labels: ["2021", "H2 '21", "2022", "H2 '22", "2023", "H2 '23", "2024", "H2 '24", "2025", "2026"],
        basketSeries: [100, 116.4, 109.2, 126.8, 146.4, 172.8, 202.4, 224.6, 261.8, 300.5],
        benchmarkSeries: [100, 111.0, 104.2, 116.8, 124.5, 138.2, 152.0, 161.4, 173.8, 185.9],
      },
      ALL: {
        cagr: "24.8%",
        benchmarkCagr: "12.8%",
        alpha: "+12.0%",
        maxDrawdown: "-12.0%",
        sharpe: "1.43",
        labels: ["2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"],
        basketSeries: [100, 114.2, 142.8, 176.4, 248.2, 274.6, 362.4, 468.2, 594.8, 734.1],
        benchmarkSeries: [100, 106.4, 119.2, 134.8, 168.4, 176.5, 208.2, 238.6, 264.0, 295.8],
      },
    },
  },
};

export const BASKET_LIST: BasketSpec[] = [
  BASKETS.shield,
  BASKETS.core,
  BASKETS.edge,
];

/**
 * Formats a rupee amount using Indian numbering conventions (e.g. ₹15,00,000).
 */
export function formatINR(amount: number): string {
  const rounded = Math.round(amount);
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(rounded);
}

const ALLOCATION_MATRIX: Record<
  TimeHorizonOption,
  Record<
    RiskComfortOption,
    {
      equities: number;
      gold: number;
      debt: number;
      cagr: number;
      guardrail: string;
      driftBand: string;
    }
  >
> = {
  "3-5": {
    conservative: {
      equities: 35,
      gold: 20,
      debt: 45,
      cagr: 11.4,
      guardrail: "-6.5% Max Drawdown Target",
      driftBand: "±2.0% Personalized Drift Band · Tax-Lot Aware",
    },
    balanced: {
      equities: 50,
      gold: 15,
      debt: 35,
      cagr: 14.2,
      guardrail: "-8.5% Max Drawdown Target",
      driftBand: "±2.5% Personalized Drift Band · Tax-Lot Aware",
    },
    growth: {
      equities: 65,
      gold: 15,
      debt: 20,
      cagr: 16.8,
      guardrail: "-10.5% Max Drawdown Target",
      driftBand: "±3.0% Personalized Drift Band · Tax-Lot Aware",
    },
  },
  "5-10": {
    conservative: {
      equities: 45,
      gold: 20,
      debt: 35,
      cagr: 13.1,
      guardrail: "-7.5% Max Drawdown Target",
      driftBand: "±2.5% Personalized Drift Band · Tax-Lot Aware",
    },
    balanced: {
      equities: 65,
      gold: 15,
      debt: 20,
      cagr: 17.6,
      guardrail: "-10.0% Max Drawdown Target",
      driftBand: "±2.5% Personalized Drift Band · Tax-Lot Aware",
    },
    growth: {
      equities: 80,
      gold: 10,
      debt: 10,
      cagr: 20.8,
      guardrail: "-12.0% Hard Stop Guardrail",
      driftBand: "±3.0% Personalized Drift Band · Tax-Lot Aware",
    },
  },
  "10+": {
    conservative: {
      equities: 55,
      gold: 15,
      debt: 30,
      cagr: 15.0,
      guardrail: "-8.5% Max Drawdown Target",
      driftBand: "±2.5% Personalized Drift Band · Tax-Lot Aware",
    },
    balanced: {
      equities: 75,
      gold: 15,
      debt: 10,
      cagr: 19.4,
      guardrail: "-11.0% Max Drawdown Target",
      driftBand: "±3.0% Personalized Drift Band · Tax-Lot Aware",
    },
    growth: {
      equities: 88,
      gold: 7,
      debt: 5,
      cagr: 23.2,
      guardrail: "-12.0% Hard Stop Guardrail",
      driftBand: "±3.5% Personalized Drift Band · Tax-Lot Aware",
    },
  },
};

/**
 * Computes a personalized 1-of-1 Demat portfolio mix and exact rupee allocations
 * based on time horizon, risk comfort, and starting capital.
 */
export function calculatePersonalizedPortfolio(
  inputs: PersonalizedInputs
): PersonalizedPortfolioResult {
  const safeCapital = Math.max(0, Number.isFinite(inputs.capital) ? inputs.capital : 0);
  const spec = ALLOCATION_MATRIX[inputs.horizon][inputs.risk];

  const equitiesAmount = Math.round((safeCapital * spec.equities) / 100);
  const goldAmount = Math.round((safeCapital * spec.gold) / 100);
  const debtAmount = Math.max(0, Math.round(safeCapital) - equitiesAmount - goldAmount);

  return {
    equitiesPct: spec.equities,
    goldPct: spec.gold,
    debtPct: spec.debt,
    equitiesAmount,
    goldAmount,
    debtAmount,
    sleeves: [
      {
        key: "equities",
        label: "Direct Equities",
        percentage: spec.equities,
        amount: equitiesAmount,
        formattedAmount: formatINR(equitiesAmount),
      },
      {
        key: "gold",
        label: "Sovereign Gold ETF",
        percentage: spec.gold,
        amount: goldAmount,
        formattedAmount: formatINR(goldAmount),
      },
      {
        key: "debt",
        label: "Debt & Liquid ETF",
        percentage: spec.debt,
        amount: debtAmount,
        formattedAmount: formatINR(debtAmount),
      },
    ],
    rebalanceTrigger: spec.driftBand,
    estimatedCagr: spec.cagr,
    estimatedCagrLabel: `${spec.cagr.toFixed(1)}% Est. CAGR`,
    drawdownGuardrail: spec.guardrail,
    taxLotMode: "Sec 112A ₹1.25L LTCG Harvesting Active",
  };
}

export interface TenYearFeeTaxEdgeResult {
  capital: number;
  years: number;
  grossCorpus: number;
  regularMfNetCorpus: number;
  sikkaDirectNetCorpus: number;
  regularMfFeeDrag: number;
  regularMfTaxDrag: number;
  sikkaTaxHarvested: number;
  totalTenYearSavings: number;
  formattedGrossCorpus: string;
  formattedRegularMfNetCorpus: string;
  formattedSikkaDirectNetCorpus: string;
  formattedRegularMfFeeDrag: string;
  formattedRegularMfTaxDrag: string;
  formattedSikkaTaxHarvested: string;
  formattedTotalTenYearSavings: string;
}

/**
 * Computes 10-year Regular Mutual Fund fee drag (1.35% p.a. TER) + pooled exit LTCG tax drag
 * versus Sikka Direct Demat ownership + annual Sec 112A (₹1.25L/yr) LTCG exemption harvesting.
 */
export function calculateTenYearFeeTaxEdge(
  capital: number,
  expectedCagrPct = 15.0
): TenYearFeeTaxEdgeResult {
  const safeCapital = Math.max(0, Number.isFinite(capital) ? capital : 0);
  const years = 10;
  const annualTerPct = 1.35;
  const annualExemption = 125000;
  const ltcgRate = 0.125;

  const grossCorpus = Math.round(
    safeCapital * Math.pow(1 + expectedCagrPct / 100, years)
  );

  const regularPreTax =
    safeCapital * Math.pow(1 + (expectedCagrPct - annualTerPct) / 100, years);
  const regularMfFeeDrag = Math.max(0, Math.round(grossCorpus - regularPreTax));

  const regularGain = Math.max(0, regularPreTax - safeCapital);
  const regularMfTaxDrag = Math.round(
    Math.max(0, regularGain - annualExemption) * ltcgRate
  );
  const regularMfNetCorpus = Math.round(regularPreTax - regularMfTaxDrag);

  const sikkaGain = Math.max(0, grossCorpus - safeCapital);
  const harvestedGain = Math.min(sikkaGain, years * annualExemption);
  const sikkaTaxPayable = Math.round(
    Math.max(0, sikkaGain - harvestedGain) * ltcgRate
  );
  const sikkaTaxHarvested = Math.round(
    Math.max(0, harvestedGain - Math.min(sikkaGain, annualExemption)) * ltcgRate
  );
  const sikkaDirectNetCorpus = Math.round(grossCorpus - sikkaTaxPayable);
  const totalTenYearSavings = Math.max(
    0,
    sikkaDirectNetCorpus - regularMfNetCorpus
  );

  return {
    capital: safeCapital,
    years,
    grossCorpus,
    regularMfNetCorpus,
    sikkaDirectNetCorpus,
    regularMfFeeDrag,
    regularMfTaxDrag,
    sikkaTaxHarvested,
    totalTenYearSavings,
    formattedGrossCorpus: formatINR(grossCorpus),
    formattedRegularMfNetCorpus: formatINR(regularMfNetCorpus),
    formattedSikkaDirectNetCorpus: formatINR(sikkaDirectNetCorpus),
    formattedRegularMfFeeDrag: formatINR(regularMfFeeDrag),
    formattedRegularMfTaxDrag: formatINR(regularMfTaxDrag),
    formattedSikkaTaxHarvested: formatINR(sikkaTaxHarvested),
    formattedTotalTenYearSavings: formatINR(totalTenYearSavings),
  };
}

