"use client";

import { useCallback, useEffect, useState } from "react";

export type BasketId = "aggressive" | "balanced" | "conservative";

export type PrimaryGoal =
  | "wealth_creation"
  | "financial_freedom"
  | "home_purchase"
  | "capital_preservation";

export type HorizonOption = "1_3_yrs" | "3_5_yrs" | "5_10_yrs" | "10_plus_yrs";

export type DrawdownReaction =
  | "buy_more"
  | "stay_calm"
  | "wait_and_watch"
  | "exit_to_safety";

export interface BasketFund {
  name: string;
  category: string;
  weightPct: number;
  sleeve: "Core Equity" | "Satellite Equity" | "Gold & Silver" | "REITs & InvIT" | "Arbitrage & Debt";
}

export interface BasketSpec {
  id: BasketId;
  name: string;
  tagline: string;
  horizon: string;
  expectedRange: string;
  equityPct: number;
  nonEquityPct: number;
  segments: Array<{ label: string; pct: number; color: string }>;
  funds: BasketFund[];
}

export const SIKKA_BASKETS: Record<BasketId, BasketSpec> = {
  aggressive: {
    id: "aggressive",
    name: "Aggressive",
    tagline: "100% Direct Growth Equity for long-term compounding",
    horizon: "5–7+ years",
    expectedRange: "13–15% hist. CAGR",
    equityPct: 100,
    nonEquityPct: 0,
    segments: [
      { label: "Core Equity", pct: 70, color: "#182418" },
      { label: "Satellite Small Cap", pct: 30, color: "#C68B4B" },
    ],
    funds: [
      { name: "Old Bridge Focused Equity Fund (Direct)", category: "Focused", weightPct: 20, sleeve: "Core Equity" },
      { name: "Abakkus Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 20, sleeve: "Core Equity" },
      { name: "Bajaj Finserv Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 15, sleeve: "Core Equity" },
      { name: "Parag Parikh Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 15, sleeve: "Core Equity" },
      { name: "Carnelian Small Cap Fund (Direct)", category: "Small Cap", weightPct: 12.5, sleeve: "Satellite Equity" },
      { name: "Bandhan Small Cap Fund (Direct)", category: "Small Cap", weightPct: 10, sleeve: "Satellite Equity" },
      { name: "DSP Small Cap Fund (Direct)", category: "Small Cap", weightPct: 7.5, sleeve: "Satellite Equity" },
    ],
  },
  balanced: {
    id: "balanced",
    name: "Balanced",
    tagline: "50% Equity growth paired with 50% REITs, Gold & Arbitrage stability",
    horizon: "3–5+ years",
    expectedRange: "11–13% hist. CAGR",
    equityPct: 50,
    nonEquityPct: 50,
    segments: [
      { label: "Diversified Equity", pct: 50, color: "#182418" },
      { label: "REITs & Gold/Silver", pct: 35, color: "#C68B4B" },
      { label: "Arbitrage Buffer", pct: 15, color: "#6B756B" },
    ],
    funds: [
      { name: "Old Bridge Focused Equity Fund (Direct)", category: "Focused", weightPct: 15, sleeve: "Core Equity" },
      { name: "Abakkus Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 15, sleeve: "Core Equity" },
      { name: "Bajaj Finserv Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 12.5, sleeve: "Core Equity" },
      { name: "Bandhan Small Cap Fund (Direct)", category: "Small Cap", weightPct: 7.5, sleeve: "Satellite Equity" },
      { name: "Edelweiss Nifty REITs & Realty Fund (Direct)", category: "REITs", weightPct: 20, sleeve: "REITs & InvIT" },
      { name: "Mirae Asset Gold & Silver Passive FoF (Direct)", category: "Precious Metals", weightPct: 15, sleeve: "Gold & Silver" },
      { name: "Axis Income Plus Arbitrage Passive FoF (Direct)", category: "Arbitrage", weightPct: 15, sleeve: "Arbitrage & Debt" },
    ],
  },
  conservative: {
    id: "conservative",
    name: "Conservative",
    tagline: "30% steady Equity with 70% Arbitrage, Gold, REITs & InvIT cushion",
    horizon: "1–3+ years",
    expectedRange: "8.5–10.5% hist. CAGR",
    equityPct: 30,
    nonEquityPct: 70,
    segments: [
      { label: "Steady Equity", pct: 30, color: "#182418" },
      { label: "Arbitrage & Income", pct: 32.5, color: "#6B756B" },
      { label: "REITs, InvIT & Gold", pct: 37.5, color: "#C68B4B" },
    ],
    funds: [
      { name: "ICICI Prudential Dividend Yield Equity (Direct)", category: "Dividend Yield", weightPct: 10, sleeve: "Core Equity" },
      { name: "Parag Parikh Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 7.5, sleeve: "Core Equity" },
      { name: "Bajaj Finserv Flexi Cap Fund (Direct)", category: "Flexi Cap", weightPct: 7.5, sleeve: "Core Equity" },
      { name: "Old Bridge Focused Equity Fund (Direct)", category: "Focused", weightPct: 5, sleeve: "Core Equity" },
      { name: "Kotak Equity Arbitrage Fund (Direct)", category: "Arbitrage", weightPct: 17.5, sleeve: "Arbitrage & Debt" },
      { name: "Axis Income Plus Arbitrage Passive FoF (Direct)", category: "Arbitrage", weightPct: 15, sleeve: "Arbitrage & Debt" },
      { name: "Edelweiss Nifty REITs & Realty Fund (Direct)", category: "REITs", weightPct: 15, sleeve: "REITs & InvIT" },
      { name: "Mirae Asset Gold & Silver Passive FoF (Direct)", category: "Precious Metals", weightPct: 15, sleeve: "Gold & Silver" },
      { name: "Raajmarg Infra InvIT (Direct)", category: "InvIT", weightPct: 7.5, sleeve: "REITs & InvIT" },
    ],
  },
};

export interface AppHolding {
  id: string;
  isin: string;
  name: string;
  assetClass: string;
  planType: "REGULAR" | "DIRECT" | "EQUITY";
  marketValueInr: number;
  investedInr: number;
  dayChangePct: number;
  exitLoadFree: boolean;
  annualTerPct: number;
}

export interface AppXraySummary {
  totalValueInr: number;
  regularMfValueInr: number;
  annualCommissionDragInr: number;
  fiveYearCompoundedDragInr: number;
  overlapAlerts: string[];
  concentrationAlerts: Array<{ name: string; weightPct: number; reason: string }>;
  assetClassSplit: Record<string, number>;
  source: "cas_pdf" | "sample" | "fresh";
}

export interface FamilyMember {
  id: string;
  name: string;
  relation: "Spouse" | "Father" | "Mother" | "Sibling" | "Child";
  portfolioValueInr: number;
  regularPlanPct: number;
  xirrPct: number;
}

export interface SikkaAppState {
  onboardingCompleted: boolean;
  onboardingStep: number;
  userName: string;
  primaryGoal: PrimaryGoal;
  horizon: HorizonOption;
  drawdownReaction: DrawdownReaction;
  portfolioValueInr: number;
  monthlySipInr: number;
  emergencyFundMonths: number;
  hasRealEstateOrGold: boolean;
  hasEmployerStock: boolean;
  selectedBasket: BasketId;
  riskScore: number;
  holdings: AppHolding[];
  xray: AppXraySummary;
  rebalanceApprovedAt: string | null;
  taxHarvestQueued: boolean;
  sipDayOfMonth: number;
  sipPaused: boolean;
  familyMembers: FamilyMember[];
}

export const SAMPLE_HOLDINGS: AppHolding[] = [
  {
    id: "h-1",
    isin: "INF879O01019",
    name: "Parag Parikh Flexi Cap Fund - Regular Growth",
    assetClass: "Equity MF",
    planType: "REGULAR",
    marketValueInr: 820000,
    investedInr: 620000,
    dayChangePct: 0.64,
    exitLoadFree: true,
    annualTerPct: 1.33,
  },
  {
    id: "h-2",
    isin: "INF204K01HY3",
    name: "Nippon India Small Cap Fund - Regular Growth",
    assetClass: "Equity MF",
    planType: "REGULAR",
    marketValueInr: 510000,
    investedInr: 465000,
    dayChangePct: 0.92,
    exitLoadFree: false,
    annualTerPct: 1.41,
  },
  {
    id: "h-3",
    isin: "INF109KA1TX4",
    name: "HDFC Top 100 Large Cap Fund - Regular Growth",
    assetClass: "Equity MF",
    planType: "REGULAR",
    marketValueInr: 470000,
    investedInr: 385000,
    dayChangePct: 0.41,
    exitLoadFree: true,
    annualTerPct: 1.65,
  },
  {
    id: "h-4",
    isin: "INF769K01DM9",
    name: "Mirae Asset Gold & Silver Passive FoF - Direct",
    assetClass: "Gold & Silver",
    planType: "DIRECT",
    marketValueInr: 310000,
    investedInr: 255000,
    dayChangePct: 0.28,
    exitLoadFree: true,
    annualTerPct: 0.34,
  },
  {
    id: "h-5",
    isin: "INF174K01LS2",
    name: "Kotak Equity Arbitrage Fund - Direct Growth",
    assetClass: "Arbitrage & Debt",
    planType: "DIRECT",
    marketValueInr: 390000,
    investedInr: 360000,
    dayChangePct: 0.04,
    exitLoadFree: true,
    annualTerPct: 0.43,
  },
];

export const SAMPLE_XRAY: AppXraySummary = {
  totalValueInr: 2500000,
  regularMfValueInr: 1800000,
  annualCommissionDragInr: 18900,
  fiveYearCompoundedDragInr: 121400,
  overlapAlerts: [
    "Parag Parikh Flexi Cap and HDFC Top 100 share 38% overlap across top large-cap banking & IT stocks.",
    "72% of your mutual fund value sits in Regular plans paying ongoing distributor trail commissions.",
  ],
  concentrationAlerts: [
    {
      name: "HDFC Bank & ICICI Bank (indirect via 3 funds)",
      weightPct: 16.4,
      reason: "Combined indirect exposure across three equity schemes exceeds 15%.",
    },
  ],
  assetClassSplit: {
    "Equity MF": 72,
    "Arbitrage & Debt": 15.6,
    "Gold & Silver": 12.4,
  },
  source: "sample",
};

export function computeRiskAndBasket(
  goal: PrimaryGoal,
  horizon: HorizonOption,
  reaction: DrawdownReaction,
  emergencyMonths: number
): { riskScore: number; basket: BasketId } {
  let score = 50;

  if (goal === "wealth_creation") score += 16;
  else if (goal === "financial_freedom") score += 12;
  else if (goal === "home_purchase") score -= 6;
  else score -= 18;

  if (horizon === "10_plus_yrs") score += 20;
  else if (horizon === "5_10_yrs") score += 10;
  else if (horizon === "3_5_yrs") score -= 2;
  else score -= 22;

  if (reaction === "buy_more") score += 16;
  else if (reaction === "stay_calm") score += 6;
  else if (reaction === "wait_and_watch") score -= 8;
  else score -= 20;

  if (emergencyMonths >= 6) score += 4;
  else if (emergencyMonths < 3) score -= 8;

  const clamped = Math.max(15, Math.min(95, score));
  const basket: BasketId =
    clamped >= 68 ? "aggressive" : clamped >= 42 ? "balanced" : "conservative";

  return { riskScore: clamped, basket };
}

export const DEFAULT_APP_STATE: SikkaAppState = {
  onboardingCompleted: false,
  onboardingStep: 0,
  userName: "Priyankit",
  primaryGoal: "wealth_creation",
  horizon: "5_10_yrs",
  drawdownReaction: "stay_calm",
  portfolioValueInr: 2500000,
  monthlySipInr: 50000,
  emergencyFundMonths: 6,
  hasRealEstateOrGold: false,
  hasEmployerStock: false,
  selectedBasket: "balanced",
  riskScore: 64,
  holdings: SAMPLE_HOLDINGS,
  xray: SAMPLE_XRAY,
  rebalanceApprovedAt: null,
  taxHarvestQueued: false,
  sipDayOfMonth: 5,
  sipPaused: false,
  familyMembers: [
    {
      id: "fam-1",
      name: "Meera",
      relation: "Mother",
      portfolioValueInr: 1450000,
      regularPlanPct: 65,
      xirrPct: 11.4,
    },
  ],
};

const STORAGE_KEY = "sikka_wealth_app_state_v1";

export function formatInrCompact(amount: number): string {
  if (!Number.isFinite(amount)) return "₹0";
  const neg = amount < 0;
  const abs = Math.abs(amount);
  let out = "";
  if (abs >= 10000000) {
    out = `₹${(abs / 10000000).toFixed(2)} Cr`;
  } else if (abs >= 100000) {
    out = `₹${(abs / 100000).toFixed(2)} L`;
  } else {
    out = `₹${Math.round(abs).toLocaleString("en-IN")}`;
  }
  return neg ? `−${out}` : out;
}

export function formatInrExact(amount: number): string {
  if (!Number.isFinite(amount)) return "₹0";
  const neg = amount < 0;
  const abs = Math.round(Math.abs(amount));
  return `${neg ? "−" : ""}₹${abs.toLocaleString("en-IN")}`;
}

export function useSikkaAppState() {
  const [state, setState] = useState<SikkaAppState>(DEFAULT_APP_STATE);
  const [hydrated, setHydrated] = useState<boolean>(false);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as Partial<SikkaAppState>;
        setState((prev) => ({ ...prev, ...parsed }));
      }
    } catch {
      // ignore storage errors
    } finally {
      setHydrated(true);
    }
  }, []);

  const updateState = useCallback(
    (updater: Partial<SikkaAppState> | ((prev: SikkaAppState) => SikkaAppState)) => {
      setState((prev) => {
        const next =
          typeof updater === "function" ? updater(prev) : { ...prev, ...updater };
        try {
          window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
        } catch {
          // ignore storage quota errors
        }
        return next;
      });
    },
    []
  );

  const resetState = useCallback(() => {
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore
    }
    setState(DEFAULT_APP_STATE);
  }, []);

  return { state, hydrated, updateState, resetState };
}
