"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, ShieldCheck, Upload } from "lucide-react";
import { SikkaLogo } from "@/components/SikkaLogo";
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from "@/lib/mfdConfig";
import {
  formatInrCompact,
  formatInrExact,
  SAMPLE_HOLDINGS,
  SAMPLE_XRAY,
  SIKKA_BASKETS,
  useSikkaAppState,
  type AppHolding,
  type BasketId as StoreBasketId,
  type DrawdownReaction,
  type HorizonOption,
  type PrimaryGoal,
} from "@/lib/sikkaAppStore";

type BasketKey = "conservative" | "moderate" | "aggressive";

function toStoreBasketId(key: BasketKey): StoreBasketId {
  return key === "moderate" ? "balanced" : key;
}

const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "https://api.sikkawealth.com"
).replace(/\/+$/, "");

const TOTAL_QUESTIONS = 7;

type ExperienceLevel = "beginner" | "intermediate" | "experienced";
type InvestmentMode = "sip" | "lumpsum" | "both";

const REGULAR_GROWTH_SCHEMES: Record<
  BasketKey,
  {
    name: string;
    planLabel: string;
    horizon: string;
    tagline: string;
    segments: Array<{ label: string; pct: number }>;
    schemes: Array<{ name: string; category: string; weightPct: number }>;
  }
> = {
  conservative: {
    name: "Conservative",
    planLabel: "Regular Growth Plans",
    horizon: "2 – 4 years",
    tagline: "Capital stability and steadier compounding through debt, arbitrage, and measured equity.",
    segments: [
      { label: "Short-Duration & Corporate Debt MFs", pct: 55 },
      { label: "Arbitrage & Hybrid Stability MFs", pct: 25 },
      { label: "Large-Cap & Flexi-Cap Equity MFs", pct: 20 },
    ],
    schemes: [
      { name: "HDFC Short Term Debt Fund - Regular Growth", category: "Short Duration Debt", weightPct: 30 },
      { name: "ICICI Prudential Corporate Bond Fund - Regular Growth", category: "Corporate Bond", weightPct: 25 },
      { name: "Kotak Equity Arbitrage Fund - Regular Growth", category: "Arbitrage", weightPct: 15 },
      { name: "SBI Conservative Hybrid Fund - Regular Growth", category: "Conservative Hybrid", weightPct: 10 },
      { name: "Parag Parikh Flexi Cap Fund - Regular Growth", category: "Flexi Cap Equity", weightPct: 20 },
    ],
  },
  moderate: {
    name: "Moderate",
    planLabel: "Regular Growth Plans",
    horizon: "5 – 7 years",
    tagline: "Balanced long-term equity compounding paired with debt and hybrid cushions.",
    segments: [
      { label: "Core Flexi-Cap & Large-Cap Equity MFs", pct: 45 },
      { label: "Mid-Cap Equity MFs", pct: 15 },
      { label: "Debt & Dynamic Asset Hybrid MFs", pct: 40 },
    ],
    schemes: [
      { name: "Parag Parikh Flexi Cap Fund - Regular Growth", category: "Flexi Cap Equity", weightPct: 25 },
      { name: "ICICI Prudential Bluechip Fund - Regular Growth", category: "Large Cap Equity", weightPct: 20 },
      { name: "HDFC Mid-Cap Opportunities Fund - Regular Growth", category: "Mid Cap Equity", weightPct: 15 },
      { name: "ICICI Prudential Balanced Advantage Fund - Regular Growth", category: "Dynamic Asset Allocation", weightPct: 20 },
      { name: "HDFC Short Term Debt Fund - Regular Growth", category: "Short Duration Debt", weightPct: 20 },
    ],
  },
  aggressive: {
    name: "Aggressive",
    planLabel: "Regular Growth Plans",
    horizon: "7+ years",
    tagline: "Long-horizon wealth creation across diversified core, mid-cap, and small-cap equity funds.",
    segments: [
      { label: "Core Flexi-Cap & Large-Cap Equity MFs", pct: 50 },
      { label: "Mid-Cap & Small-Cap Equity MFs", pct: 35 },
      { label: "Short-Duration Debt Cushion MFs", pct: 15 },
    ],
    schemes: [
      { name: "Parag Parikh Flexi Cap Fund - Regular Growth", category: "Flexi Cap Equity", weightPct: 30 },
      { name: "SBI Bluechip Fund - Regular Growth", category: "Large Cap Equity", weightPct: 20 },
      { name: "Kotak Emerging Equity Fund - Regular Growth", category: "Mid Cap Equity", weightPct: 20 },
      { name: "Nippon India Small Cap Fund - Regular Growth", category: "Small Cap Equity", weightPct: 15 },
      { name: "HDFC Short Term Debt Fund - Regular Growth", category: "Short Duration Debt", weightPct: 15 },
    ],
  },
};

const GOAL_OPTIONS: Array<{
  id: PrimaryGoal;
  title: string;
  desc: string;
  score: number;
}> = [
  {
    id: "wealth_creation",
    title: "Wealth Growth",
    desc: "Long-term inflation-beating compounding through disciplined equity mutual funds.",
    score: 20,
  },
  {
    id: "financial_freedom",
    title: "Retirement Corpus",
    desc: "Build a multi-decade mutual fund corpus for long-term financial independence.",
    score: 18,
  },
  {
    id: "home_purchase",
    title: "Major Milestone",
    desc: "Grow steadily for a home, education, or family goal with measured swings.",
    score: 11,
  },
  {
    id: "capital_preservation",
    title: "Capital Stability",
    desc: "Keep volatility low through short-duration debt, arbitrage, and light equity.",
    score: 4,
  },
];

const HORIZON_OPTIONS: Array<{
  id: HorizonOption;
  title: string;
  desc: string;
  score: number;
}> = [
  { id: "1_3_yrs", title: "< 3 years", desc: "Short timeline where stability and liquidity matter most.", score: 4 },
  { id: "3_5_yrs", title: "3–5 years", desc: "Medium horizon suited to debt-heavy or balanced allocations.", score: 11 },
  { id: "5_10_yrs", title: "5–10 years", desc: "Full Indian market cycle horizon for balanced compounding.", score: 19 },
  { id: "10_plus_yrs", title: "10+ yrs", desc: "Long runway where short-term equity dips can be ridden out.", score: 25 },
];

const CUSHION_OPTIONS: Array<{
  months: number;
  title: string;
  desc: string;
  score: number;
}> = [
  {
    months: 6,
    title: "6+ months liquid",
    desc: "Stable income with an emergency reserve in bank / FD / liquid funds.",
    score: 15,
  },
  {
    months: 4,
    title: "3–6 months",
    desc: "Moderate liquidity cushion; partial buffer against unexpected expenses.",
    score: 9,
  },
  {
    months: 2,
    title: "< 3 months",
    desc: "Limited liquid reserve; portfolio should avoid aggressive drawdowns.",
    score: 3,
  },
];

const DRAWDOWN_OPTIONS: Array<{
  id: DrawdownReaction;
  title: string;
  desc: string;
  score: number;
}> = [
  {
    id: "buy_more",
    title: "Add capital while NAVs are lower",
    desc: "I view a 15%–20% equity MF dip as a long-term accumulation opportunity.",
    score: 25,
  },
  {
    id: "stay_calm",
    title: "Hold steady and continue SIPs",
    desc: "I ignore short-term volatility and stick to my target allocation.",
    score: 18,
  },
  {
    id: "wait_and_watch",
    title: "Pause fresh SIPs until markets settle",
    desc: "I prefer moderated swings over maximum upside.",
    score: 9,
  },
  {
    id: "exit_to_safety",
    title: "Shift into debt or arbitrage funds",
    desc: "A 15%–20% dip would make me uncomfortable staying invested.",
    score: 3,
  },
];

const EXPERIENCE_OPTIONS: Array<{
  id: ExperienceLevel;
  title: string;
  desc: string;
  score: number;
}> = [
  {
    id: "beginner",
    title: "Beginner",
    desc: "New to mutual funds or mostly familiar with FDs and savings accounts.",
    score: 4,
  },
  {
    id: "intermediate",
    title: "Intermediate",
    desc: "Invested in diversified equity or hybrid mutual funds for 2–5 years.",
    score: 10,
  },
  {
    id: "experienced",
    title: "Experienced",
    desc: "Comfortable holding equity, mid-cap, and small-cap funds through cycles.",
    score: 15,
  },
];

const PORTFOLIO_PRESETS = [500000, 1500000, 2500000, 5000000, 10000000];
const SIP_PRESETS = [15000, 25000, 50000, 100000, 200000];

interface RawCasResponse {
  lot_count: number;
  lots: Array<{
    isin?: string;
    name?: string;
    asset_class?: string;
    plan_type?: string;
    market_value_inr?: number;
  }>;
  xray: {
    total_value_inr: number;
    regular_mf_value_inr: number;
    annual_commission_drag_inr: number;
    five_year_compounded_drag_inr: number;
    concentration_alerts: Array<{
      name: string;
      weight_pct: number;
      reason: string;
    }>;
    overlap_alerts: string[];
    asset_class_skew_pct: Record<string, number>;
  };
}

function scoreToBasket(score: number): BasketKey {
  if (score < 42) return "conservative";
  if (score < 70) return "moderate";
  return "aggressive";
}

function getBasketDisplay(mode: "mfd" | "ria", key: BasketKey) {
  if (mode === "ria") {
    const ria = SIKKA_BASKETS[toStoreBasketId(key)];
    return {
      name: ria.name,
      planLabel: "Direct Growth Plans",
      horizon: key === "conservative" ? "2 – 4 years" : key === "moderate" ? "5 – 7 years" : "7+ years",
      tagline: ria.tagline,
      segments: ria.segments,
      schemes: ria.funds.map((f) => ({
        name: f.name,
        category: f.category,
        weightPct: f.weightPct,
      })),
    };
  }
  return REGULAR_GROWTH_SCHEMES[key];
}

export default function OnboardingPage() {
  const router = useRouter();
  const { state, hydrated, updateState } = useSikkaAppState();

  const [mode, setMode] = useState<"mfd" | "ria">("mfd");
  const [step, setStep] = useState<number>(1);
  const [experience, setExperience] = useState<ExperienceLevel>("intermediate");
  const [investmentMode, setInvestmentMode] = useState<InvestmentMode>("both");
  const [lumpsumInr, setLumpsumInr] = useState<number>(200000);
  const [consentChecked, setConsentChecked] = useState<boolean>(false);

  const [casFile, setCasFile] = useState<File | null>(null);
  const [casPassword, setCasPassword] = useState<string>("");
  const [casLoading, setCasLoading] = useState<boolean>(false);
  const [casError, setCasError] = useState<string | null>(null);
  const [casParsedCount, setCasParsedCount] = useState<number | null>(null);

  const [leadEmail, setLeadEmail] = useState<string>("");
  const [leadPhone, setLeadPhone] = useState<string>("");
  const [savingLead, setSavingLead] = useState<boolean>(false);
  const [leadError, setLeadError] = useState<string | null>(null);
  const [leadSavedId, setLeadSavedId] = useState<string | null>(null);

  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    if (params.get("mode") === "ria") {
      setMode("ria");
    }
  }, []);

  const riskScore = useMemo(() => {
    const g = GOAL_OPTIONS.find((o) => o.id === state.primaryGoal)?.score ?? 15;
    const h = HORIZON_OPTIONS.find((o) => o.id === state.horizon)?.score ?? 15;
    const c =
      state.emergencyFundMonths >= 6
        ? 15
        : state.emergencyFundMonths >= 3
          ? 9
          : 3;
    const d =
      DRAWDOWN_OPTIONS.find((o) => o.id === state.drawdownReaction)?.score ?? 15;
    const e =
      EXPERIENCE_OPTIONS.find((o) => o.id === experience)?.score ?? 10;
    return Math.min(100, Math.max(0, g + h + c + d + e));
  }, [
    state.primaryGoal,
    state.horizon,
    state.emergencyFundMonths,
    state.drawdownReaction,
    experience,
  ]);

  const basketKey = scoreToBasket(riskScore);
  const matchedBasket = getBasketDisplay(mode, basketKey);
  const horizonLabel =
    HORIZON_OPTIONS.find((o) => o.id === state.horizon)?.title || "5–10 years";

  const handleCasParse = async () => {
    if (!casFile) return;
    setCasLoading(true);
    setCasError(null);
    try {
      const formData = new FormData();
      formData.append("file", casFile);
      formData.append("password", casPassword);
      formData.append("target_basket_slug", basketKey);

      const res = await fetch(
        `${API_BASE}/api/v1/personalization/xray/upload-cas`,
        {
          method: "POST",
          body: formData,
        }
      );

      if (!res.ok) {
        let msg = "Could not parse this CAS PDF. Check the password and try again.";
        try {
          const payload = (await res.json()) as { detail?: string };
          if (payload?.detail) msg = payload.detail;
        } catch {
          // keep default
        }
        throw new Error(msg);
      }

      const data = (await res.json()) as RawCasResponse;
      const mappedHoldings: AppHolding[] = (data.lots || []).map((lot, idx) => {
        const val = lot.market_value_inr || 0;
        const plan =
          lot.plan_type === "REGULAR"
            ? "REGULAR"
            : lot.plan_type === "DIRECT"
              ? "DIRECT"
              : "EQUITY";
        return {
          id: `cas-${idx}`,
          isin: lot.isin || `ISIN-${idx}`,
          name: lot.name || lot.isin || `Holding ${idx + 1}`,
          assetClass: lot.asset_class || "Mutual Fund",
          planType: plan,
          marketValueInr: val,
          investedInr: Math.round(val * 0.86),
          dayChangePct: 0.42,
          exitLoadFree: true,
          annualTerPct: plan === "REGULAR" ? 1.45 : 0.45,
        };
      });

      setCasParsedCount(data.lot_count || mappedHoldings.length);
      updateState({
        portfolioValueInr: data.xray.total_value_inr || state.portfolioValueInr,
        holdings: mappedHoldings.length > 0 ? mappedHoldings : SAMPLE_HOLDINGS,
        xray: {
          totalValueInr: data.xray.total_value_inr,
          regularMfValueInr: data.xray.regular_mf_value_inr,
          annualCommissionDragInr: data.xray.annual_commission_drag_inr,
          fiveYearCompoundedDragInr: data.xray.five_year_compounded_drag_inr,
          overlapAlerts: data.xray.overlap_alerts || [],
          concentrationAlerts: (data.xray.concentration_alerts || []).map((a) => ({
            name: a.name,
            weightPct: a.weight_pct,
            reason: a.reason,
          })),
          assetClassSplit: data.xray.asset_class_skew_pct || {},
          source: "cas_pdf",
        },
        riskScore,
        selectedBasket: toStoreBasketId(basketKey),
      });
    } catch (err) {
      setCasError(err instanceof Error ? err.message : "Failed to parse CAS PDF.");
    } finally {
      setCasLoading(false);
    }
  };

  const handleNext = () => {
    if (step === 7 && !consentChecked) return;
    if (step < 8) {
      if (step === 7) {
        updateState({
          riskScore,
          selectedBasket: toStoreBasketId(basketKey),
          onboardingCompleted: true,
          ...(casParsedCount === null && state.holdings.length === 0
            ? { holdings: SAMPLE_HOLDINGS, xray: SAMPLE_XRAY }
            : {}),
        });
      }
      setStep((s) => s + 1);
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  const handleBack = () => {
    if (step > 1) {
      setStep((s) => s - 1);
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  const handleSaveToCrm = async (e: React.FormEvent) => {
    e.preventDefault();
    setLeadError(null);
    if (!leadEmail.trim() || !leadEmail.includes("@")) {
      setLeadError("Please enter a valid email address.");
      return;
    }

    setSavingLead(true);
    try {
      const displayName = (state.userName || "").trim() || leadEmail.split("@")[0];
      const encodedName = [
        displayName,
        `[Basket: ${matchedBasket.name}`,
        `Score: ${riskScore}/100`,
        `Horizon: ${horizonLabel}`,
        `Mode: ${investmentMode.toUpperCase()}`,
        `SIP: ${formatInrCompact(state.monthlySipInr)}`,
        `Corpus: ${formatInrCompact(state.portfolioValueInr)}]`,
      ]
        .join(" | ")
        .slice(0, 195);

      const res = await fetch(`${API_BASE}/api/v1/waitlist`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: encodedName,
          email: leadEmail.trim().toLowerCase(),
          phone: leadPhone.trim() || null,
          interest: mode === "mfd" ? "mutual_funds" : "both",
          utm_source: mode === "mfd" ? "mfd_risk_profile" : "ria_risk_profile",
          lead_tier:
            state.portfolioValueInr >= 1000000
              ? "priority_xray"
              : state.portfolioValueInr >= 250000
                ? "feeder_xray"
                : "general",
          xray_total_inr: Math.round(state.portfolioValueInr),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || "Could not save your risk profile right now.");
      }
      setLeadSavedId(String(data.lead_id || "SAVED"));
    } catch (err) {
      setLeadError(
        err instanceof Error ? err.message : "Could not save your risk profile."
      );
    } finally {
      setSavingLead(false);
    }
  };

  const progressPct =
    step <= TOTAL_QUESTIONS ? Math.round((step / TOTAL_QUESTIONS) * 100) : 100;

  if (!hydrated) {
    return (
      <div className="min-h-screen bg-[#FFFFFF]">
        <div className="h-16 border-b border-[#182418]/10" />
        <div className="mx-auto max-w-2xl px-5 py-12 space-y-6 animate-pulse">
          <div className="h-10 w-3/4 rounded-xl bg-[#F7F7F2]" />
          <div className="h-5 w-1/2 rounded-lg bg-[#F7F7F2]" />
          <div className="h-24 rounded-2xl bg-[#F7F7F2]" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#182418] flex flex-col selection:bg-[#DFF264] selection:text-[#182418]">
      {mode === "mfd" && (
        <div className="border-b border-[#182418]/10 bg-[#182418] text-[#D4DAD2]">
          <div className="mx-auto flex max-w-3xl flex-wrap items-center justify-between gap-2 px-5 py-2 text-[11px] sm:px-8">
            <span className="font-medium text-[#F5FCEB] select-text">
              {MFD_NAME} · {MFD_ROLE_LABEL} · {MFD_ARN}
            </span>
            <Link
              href="/disclosures/"
              className="underline underline-offset-2 text-[#DFF264] hover:text-white"
            >
              Disclosures
            </Link>
          </div>
        </div>
      )}

      <header className="sticky top-0 z-30 border-b border-[#182418]/10 bg-[#FFFFFF]/95 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between px-5 sm:px-8">
          <Link href="/" aria-label="Sikka Wealth Home">
            <SikkaLogo />
          </Link>
          <div className="flex items-center gap-4">
            <span className="text-xs font-medium text-[#4E5C48] tabular-nums">
              {step <= TOTAL_QUESTIONS
                ? `Question ${step} of ${TOTAL_QUESTIONS}`
                : "Risk Profile Complete"}
            </span>
            <Link
              href="/app/"
              className="text-xs font-medium text-[#6B756B] hover:text-[#182418] transition-colors"
            >
              Client Desk
            </Link>
          </div>
        </div>
        <div className="h-1 w-full bg-[#ECEEE7]">
          <div
            className="h-full bg-[#182418] transition-all duration-300 ease-out"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </header>

      <main className="flex-1">
        <div className="mx-auto w-full max-w-2xl px-5 pt-8 pb-16 sm:px-8 sm:pt-12 sm:pb-20">
          {/* Q1: Primary Mutual Fund Goal */}
          {step === 1 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <p className="text-xs font-medium uppercase tracking-[0.06em] text-[#C68B4B]">
                  {mode === "mfd" ? "Mutual Fund Suitability" : "Risk Profile"}
                </p>
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  What is your primary mutual fund goal?
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  Helps match your portfolio to the right Regular Growth allocation band.
                </p>
              </div>

              <div>
                <label htmlFor="user-name" className="block text-xs font-medium text-[#4E5C48]">
                  Your name
                </label>
                <input
                  id="user-name"
                  type="text"
                  value={state.userName}
                  onChange={(e) => updateState({ userName: e.target.value })}
                  placeholder="Enter your full or first name"
                  className="mt-1.5 w-full rounded-xl border border-[#182418]/15 bg-[#F7F7F2]/60 px-4 py-3 text-sm font-medium focus:border-[#182418] focus:bg-white focus:outline-none"
                />
              </div>

              <div className="space-y-3">
                {GOAL_OPTIONS.map((opt) => {
                  const selected = state.primaryGoal === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => updateState({ primaryGoal: opt.id })}
                      className={`w-full rounded-2xl border p-4 sm:p-5 text-left transition-all cursor-pointer ${
                        selected
                          ? "border-[#182418] bg-[#F5FCEB] shadow-sm"
                          : "border-[#182418]/12 bg-white hover:border-[#182418]/35"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-sm font-semibold sm:text-base">{opt.title}</span>
                        <span
                          className={`h-5 w-5 shrink-0 rounded-full border flex items-center justify-center ${
                            selected ? "border-[#182418] bg-[#182418]" : "border-[#182418]/25"
                          }`}
                        >
                          {selected && <span className="h-2 w-2 rounded-full bg-[#DFF264]" />}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Q2: Investment Horizon */}
          {step === 2 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  What is your investment horizon?
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  Longer horizons allow higher equity mutual fund exposure; shorter timelines call for debt and arbitrage cushions.
                </p>
              </div>
              <div className="space-y-3">
                {HORIZON_OPTIONS.map((opt) => {
                  const selected = state.horizon === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => updateState({ horizon: opt.id })}
                      className={`w-full rounded-2xl border p-4 sm:p-5 text-left transition-all cursor-pointer ${
                        selected
                          ? "border-[#182418] bg-[#F5FCEB] shadow-sm"
                          : "border-[#182418]/12 bg-white hover:border-[#182418]/35"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-sm font-semibold sm:text-base">{opt.title}</span>
                        <span
                          className={`h-5 w-5 shrink-0 rounded-full border flex items-center justify-center ${
                            selected ? "border-[#182418] bg-[#182418]" : "border-[#182418]/25"
                          }`}
                        >
                          {selected && <span className="h-2 w-2 rounded-full bg-[#DFF264]" />}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Q3: Income Stability & Emergency Fund Cushion */}
          {step === 3 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  How strong is your emergency fund cushion?
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  Adequate liquid savings outside mutual funds prevent forced redemptions during market downturns.
                </p>
              </div>
              <div className="space-y-3">
                {CUSHION_OPTIONS.map((opt) => {
                  const selected =
                    opt.months === 6
                      ? state.emergencyFundMonths >= 6
                      : opt.months === 4
                        ? state.emergencyFundMonths >= 3 && state.emergencyFundMonths < 6
                        : state.emergencyFundMonths < 3;
                  return (
                    <button
                      key={opt.title}
                      type="button"
                      onClick={() => updateState({ emergencyFundMonths: opt.months })}
                      className={`w-full rounded-2xl border p-4 sm:p-5 text-left transition-all cursor-pointer ${
                        selected
                          ? "border-[#182418] bg-[#F5FCEB] shadow-sm"
                          : "border-[#182418]/12 bg-white hover:border-[#182418]/35"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-sm font-semibold sm:text-base">{opt.title}</span>
                        <span
                          className={`h-5 w-5 shrink-0 rounded-full border flex items-center justify-center ${
                            selected ? "border-[#182418] bg-[#182418]" : "border-[#182418]/25"
                          }`}
                        >
                          {selected && <span className="h-2 w-2 rounded-full bg-[#DFF264]" />}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Q4: Drawdown Tolerance */}
          {step === 4 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  If equity mutual funds fall 15%–20%, how would you respond?
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  There is no right answer—only the allocation you can stay invested in comfortably.
                </p>
              </div>
              <div className="space-y-3">
                {DRAWDOWN_OPTIONS.map((opt) => {
                  const selected = state.drawdownReaction === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => updateState({ drawdownReaction: opt.id })}
                      className={`w-full rounded-2xl border p-4 sm:p-5 text-left transition-all cursor-pointer ${
                        selected
                          ? "border-[#182418] bg-[#F5FCEB] shadow-sm"
                          : "border-[#182418]/12 bg-white hover:border-[#182418]/35"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-sm font-semibold sm:text-base">{opt.title}</span>
                        <span
                          className={`h-5 w-5 shrink-0 rounded-full border flex items-center justify-center ${
                            selected ? "border-[#182418] bg-[#182418]" : "border-[#182418]/25"
                          }`}
                        >
                          {selected && <span className="h-2 w-2 rounded-full bg-[#DFF264]" />}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Q5: Existing Mutual Fund / Equity Experience */}
          {step === 5 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  What is your mutual fund &amp; equity experience?
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  Helps calibrate exposure across diversified large-cap, mid-cap, and small-cap categories.
                </p>
              </div>
              <div className="space-y-3">
                {EXPERIENCE_OPTIONS.map((opt) => {
                  const selected = experience === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setExperience(opt.id)}
                      className={`w-full rounded-2xl border p-4 sm:p-5 text-left transition-all cursor-pointer ${
                        selected
                          ? "border-[#182418] bg-[#F5FCEB] shadow-sm"
                          : "border-[#182418]/12 bg-white hover:border-[#182418]/35"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-sm font-semibold sm:text-base">{opt.title}</span>
                        <span
                          className={`h-5 w-5 shrink-0 rounded-full border flex items-center justify-center ${
                            selected ? "border-[#182418] bg-[#182418]" : "border-[#182418]/25"
                          }`}
                        >
                          {selected && <span className="h-2 w-2 rounded-full bg-[#DFF264]" />}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Q6: Investment Mode & Amount */}
          {step === 6 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  How do you plan to invest?
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  Used to size your scheme weights across your assigned mutual fund basket.
                </p>
              </div>

              <div className="grid grid-cols-3 gap-2 rounded-2xl bg-[#F7F7F2] p-1.5 border border-[#182418]/10">
                {(
                  [
                    { id: "sip", label: "Monthly SIP" },
                    { id: "lumpsum", label: "Lumpsum" },
                    { id: "both", label: "SIP + Lumpsum" },
                  ] as const
                ).map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setInvestmentMode(item.id)}
                    className={`rounded-xl py-2.5 text-xs font-semibold transition-all cursor-pointer ${
                      investmentMode === item.id
                        ? "bg-[#182418] text-[#DFF264]"
                        : "text-[#4E5C48] hover:text-[#182418]"
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>

              <div className="space-y-6 rounded-3xl border border-[#182418]/10 bg-[#F7F7F2]/70 p-6">
                <div>
                  <div className="flex items-baseline justify-between">
                    <label htmlFor="onboard-portfolio" className="text-xs font-medium text-[#4E5C48]">
                      Existing Mutual Fund Portfolio Size
                    </label>
                    <span className="font-display text-2xl font-semibold tabular-nums">
                      {formatInrCompact(state.portfolioValueInr)}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {PORTFOLIO_PRESETS.map((amt) => (
                      <button
                        key={amt}
                        type="button"
                        onClick={() => updateState({ portfolioValueInr: amt })}
                        className={`rounded-full px-3 py-1 text-xs font-medium cursor-pointer tabular-nums ${
                          state.portfolioValueInr === amt
                            ? "bg-[#182418] text-[#DFF264]"
                            : "bg-white text-[#4E5C48] border border-[#182418]/10"
                        }`}
                      >
                        {formatInrCompact(amt)}
                      </button>
                    ))}
                  </div>
                  <input
                    id="onboard-portfolio"
                    type="range"
                    min={100000}
                    max={25000000}
                    step={100000}
                    value={state.portfolioValueInr}
                    onChange={(e) =>
                      updateState({ portfolioValueInr: Number(e.target.value) })
                    }
                    className="mt-4 w-full accent-[#182418] cursor-pointer"
                  />
                </div>

                {(investmentMode === "sip" || investmentMode === "both") && (
                  <div className="border-t border-[#182418]/10 pt-5">
                    <div className="flex items-baseline justify-between">
                      <label htmlFor="onboard-sip" className="text-xs font-medium text-[#4E5C48]">
                        Monthly SIP Amount
                      </label>
                      <span className="font-display text-2xl font-semibold tabular-nums">
                        {formatInrExact(state.monthlySipInr)} / mo
                      </span>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {SIP_PRESETS.map((amt) => (
                        <button
                          key={amt}
                          type="button"
                          onClick={() => updateState({ monthlySipInr: amt })}
                          className={`rounded-full px-3 py-1 text-xs font-medium cursor-pointer tabular-nums ${
                            state.monthlySipInr === amt
                              ? "bg-[#182418] text-[#DFF264]"
                              : "bg-white text-[#4E5C48] border border-[#182418]/10"
                          }`}
                        >
                          {formatInrExact(amt)}
                        </button>
                      ))}
                    </div>
                    <input
                      id="onboard-sip"
                      type="range"
                      min={5000}
                      max={500000}
                      step={5000}
                      value={state.monthlySipInr}
                      onChange={(e) =>
                        updateState({ monthlySipInr: Number(e.target.value) })
                      }
                      className="mt-4 w-full accent-[#182418] cursor-pointer"
                    />
                  </div>
                )}

                {(investmentMode === "lumpsum" || investmentMode === "both") && (
                  <div className="border-t border-[#182418]/10 pt-5">
                    <div className="flex items-baseline justify-between">
                      <label htmlFor="onboard-lumpsum" className="text-xs font-medium text-[#4E5C48]">
                        Planned Lumpsum Investment
                      </label>
                      <span className="font-display text-2xl font-semibold tabular-nums">
                        {formatInrCompact(lumpsumInr)}
                      </span>
                    </div>
                    <input
                      id="onboard-lumpsum"
                      type="range"
                      min={25000}
                      max={5000000}
                      step={25000}
                      value={lumpsumInr}
                      onChange={(e) => setLumpsumInr(Number(e.target.value))}
                      className="mt-3 w-full accent-[#182418] cursor-pointer"
                    />
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Q7: Optional CAS PDF Upload + Electronic Risk Profile Consent */}
          {step === 7 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  Optional CAS upload &amp; suitability consent
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  You may upload a CAMS / KFintech / MFCentral PDF to check existing holdings in memory, or skip straight to your assigned basket.
                </p>
              </div>

              <div className="rounded-3xl border border-[#182418]/12 bg-[#F7F7F2]/60 p-5 sm:p-6 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-2 text-sm font-semibold">
                    <Upload className="h-4 w-4" aria-hidden="true" />
                    <span>Upload CAS / MFCentral PDF (optional)</span>
                  </span>
                  <span className="text-[11px] font-medium text-[#4E5C48]">
                    In-memory only
                  </span>
                </div>

                <input
                  ref={fileRef}
                  type="file"
                  accept=".pdf,application/pdf"
                  className="hidden"
                  onChange={(e) => {
                    setCasError(null);
                    setCasParsedCount(null);
                    setCasFile(e.target.files?.[0] ?? null);
                  }}
                />
                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  className="w-full rounded-xl border border-dashed border-[#182418]/30 bg-white px-4 py-3 text-xs font-medium hover:bg-[#F7F7F2] cursor-pointer"
                >
                  {casFile
                    ? `Selected: ${casFile.name} (${Math.round(casFile.size / 1024)} KB)`
                    : "Choose CAMS / KFintech / MFCentral PDF"}
                </button>

                {casFile && (
                  <div className="flex flex-col sm:flex-row gap-2.5">
                    <input
                      type="password"
                      value={casPassword}
                      onChange={(e) => setCasPassword(e.target.value)}
                      placeholder="PDF password (usually PAN in uppercase)"
                      className="flex-1 rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 text-xs focus:border-[#182418] focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => void handleCasParse()}
                      disabled={casLoading}
                      className="rounded-xl bg-[#182418] px-4 py-2.5 text-xs font-semibold text-[#DFF264] cursor-pointer disabled:opacity-60"
                    >
                      {casLoading ? "Parsing..." : "Parse CAS"}
                    </button>
                  </div>
                )}

                {casError && <p className="text-xs font-medium text-red-700">{casError}</p>}
                {casParsedCount !== null && (
                  <p className="inline-flex items-center gap-1.5 text-xs font-medium text-[#1E6B43]">
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    <span>Parsed {casParsedCount} mutual fund holdings in memory.</span>
                  </p>
                )}
              </div>

              <label className="flex items-start gap-3 rounded-2xl border border-[#182418]/15 bg-white p-5 cursor-pointer hover:border-[#182418]/35 transition-colors">
                <input
                  type="checkbox"
                  checked={consentChecked}
                  onChange={(e) => setConsentChecked(e.target.checked)}
                  className="mt-1 h-4 w-4 accent-[#182418] cursor-pointer"
                />
                <span className="text-xs leading-relaxed text-[#4E5C48] sm:text-sm">
                  <strong className="text-[#182418]">
                    Electronic Risk Profile Consent:
                  </strong>{" "}
                  I confirm these responses accurately reflect my risk appetite and goal horizon for mutual fund suitability assessment.
                </span>
              </label>
            </div>
          )}

          {/* Step 8: Risk Score + Assigned Regular Growth Basket + Save to Ops CRM */}
          {step === 8 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <p className="text-xs font-medium uppercase tracking-[0.06em] text-[#C68B4B]">
                  {mode === "mfd" ? MFD_ROLE_LABEL : "Matched Allocation"}
                </p>
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  {state.userName ? `${state.userName}, your` : "Your"} assigned basket is {matchedBasket.name}.
                </h1>
                <p className="text-sm text-[#4E5C48]">
                  Mapped from your transparent 0–100 risk score into {matchedBasket.planLabel}.
                </p>
              </div>

              <div className="rounded-3xl bg-[#182418] p-6 sm:p-8 text-white space-y-6">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-5">
                  <div>
                    <p className="text-xs text-[#9AA69A]">{matchedBasket.planLabel}</p>
                    <p className="mt-1 font-display text-3xl font-semibold">
                      {matchedBasket.name} Basket
                    </p>
                    <p className="mt-1 text-xs text-[#D4DAD2]">{matchedBasket.tagline}</p>
                  </div>
                  <div className="rounded-2xl bg-white/[0.08] px-4 py-3 text-right">
                    <p className="text-[11px] text-[#9AA69A]">Risk Score</p>
                    <p className="font-display text-2xl font-semibold text-[#DFF264] tabular-nums">
                      {riskScore} / 100
                    </p>
                  </div>
                </div>

                <div className="space-y-2.5">
                  <div className="flex h-3 w-full overflow-hidden rounded-full bg-white/10">
                    {matchedBasket.segments.map((seg, idx) => (
                      <div
                        key={seg.label}
                        style={{
                          width: `${seg.pct}%`,
                          backgroundColor:
                            idx === 0 ? "#DFF264" : idx === 1 ? "#C68B4B" : "#9AA69A",
                        }}
                      />
                    ))}
                  </div>
                  <div className="flex flex-wrap gap-x-5 gap-y-2 text-xs text-[#D4DAD2]">
                    {matchedBasket.segments.map((seg, idx) => (
                      <span key={seg.label} className="inline-flex items-center gap-1.5">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{
                            backgroundColor:
                              idx === 0 ? "#DFF264" : idx === 1 ? "#C68B4B" : "#9AA69A",
                          }}
                        />
                        {seg.label} ({seg.pct}%)
                      </span>
                    ))}
                  </div>
                </div>

                <div className="space-y-2.5 border-t border-white/10 pt-5">
                  <p className="text-xs font-medium text-[#DFF264]">
                    Schemes &amp; Target Weights ({matchedBasket.planLabel})
                  </p>
                  {matchedBasket.schemes.map((scheme) => (
                    <div
                      key={scheme.name}
                      className="flex items-center justify-between gap-3 rounded-xl bg-white/[0.05] px-3.5 py-2.5 text-xs"
                    >
                      <div>
                        <p className="font-medium text-white">{scheme.name}</p>
                        <p className="text-[#9AA69A]">{scheme.category}</p>
                      </div>
                      <span className="font-semibold text-[#DFF264] tabular-nums">
                        {scheme.weightPct}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Save Risk Profile to Ops Terminal CRM */}
              <div className="rounded-3xl border border-[#182418]/12 bg-[#F7F7F2] p-6 space-y-4">
                <div className="flex items-start gap-3">
                  <ShieldCheck className="h-5 w-5 text-[#182418] shrink-0 mt-0.5" aria-hidden="true" />
                  <div>
                    <h2 className="font-display text-xl font-semibold">
                      Save your risk profile to our distribution desk
                    </h2>
                    <p className="text-xs leading-relaxed text-[#4E5C48] mt-1">
                      Records only your risk score, assigned basket, horizon, and investment range—zero PAN or folio numbers are sent.
                    </p>
                  </div>
                </div>

                {leadSavedId ? (
                  <div className="rounded-2xl border border-[#1E6B43]/25 bg-[#E7F3EC] p-4 flex items-start gap-3">
                    <CheckCircle2 className="h-5 w-5 text-[#1E6B43] shrink-0 mt-0.5" aria-hidden="true" />
                    <div className="text-xs leading-relaxed text-[#182418]">
                      <p className="font-semibold">Risk profile saved (Ref: {leadSavedId})</p>
                      <p className="text-[#4E5C48] mt-0.5">
                        Assigned to the {matchedBasket.name} basket ({riskScore}/100). Our {MFD_ROLE_LABEL} desk will follow up with next steps.
                      </p>
                    </div>
                  </div>
                ) : (
                  <form onSubmit={handleSaveToCrm} className="space-y-3">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <input
                        type="email"
                        required
                        value={leadEmail}
                        onChange={(e) => setLeadEmail(e.target.value)}
                        placeholder="Email address"
                        className="rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 text-sm focus:border-[#182418] focus:outline-none"
                      />
                      <input
                        type="tel"
                        value={leadPhone}
                        onChange={(e) => setLeadPhone(e.target.value)}
                        placeholder="Indian mobile (optional)"
                        className="rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 text-sm focus:border-[#182418] focus:outline-none"
                      />
                    </div>
                    {leadError && <p className="text-xs font-medium text-red-700">{leadError}</p>}
                    <button
                      type="submit"
                      disabled={savingLead}
                      className="inline-flex w-full sm:w-auto items-center justify-center gap-2 rounded-full bg-[#182418] px-6 py-3 text-sm font-semibold text-[#DFF264] hover:bg-[#243A24] cursor-pointer disabled:opacity-60"
                    >
                      <span>{savingLead ? "Saving profile..." : "Save Risk Profile & Assigned Basket"}</span>
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </form>
                )}
              </div>

              <button
                type="button"
                onClick={() => router.push("/app/")}
                className="w-full rounded-full border border-[#182418]/18 bg-white py-3.5 text-sm font-semibold text-[#182418] hover:bg-[#F7F7F2] cursor-pointer"
              >
                Open Client Desk
              </button>

              {mode === "mfd" && (
                <p className="text-[11px] leading-relaxed text-[#6B756B]">
                  {MFD_NAME} · {MFD_ROLE_LABEL} ({MFD_ARN}). Mutual fund investments are subject to market risks; read all scheme related documents carefully.
                </p>
              )}
            </div>
          )}

          {/* Step Navigation (Q1–Q7) */}
          {step <= TOTAL_QUESTIONS && (
            <div className="mt-10 flex items-center justify-between border-t border-[#182418]/10 pt-6">
              <button
                type="button"
                onClick={handleBack}
                disabled={step === 1}
                className="rounded-full border border-[#182418]/15 px-5 py-2.5 text-xs font-semibold hover:bg-[#F7F7F2] disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
              >
                Back
              </button>
              <button
                type="button"
                onClick={handleNext}
                disabled={step === 7 && !consentChecked}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-7 py-2.5 text-xs font-semibold text-[#DFF264] hover:bg-[#243A24] disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
              >
                <span>{step === 7 ? "View Assigned Basket" : "Continue"}</span>
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
