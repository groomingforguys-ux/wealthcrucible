"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import SikkaLogo from "@/components/SikkaLogo";
import {
  computeRiskAndBasket,
  formatInrCompact,
  formatInrExact,
  SAMPLE_HOLDINGS,
  SAMPLE_XRAY,
  SIKKA_BASKETS,
  useSikkaAppState,
  type AppHolding,
  type DrawdownReaction,
  type HorizonOption,
  type PrimaryGoal,
} from "@/lib/sikkaAppStore";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(
  /\/+$/,
  ""
);

const TOTAL_STEPS = 7;

const GOAL_OPTIONS: Array<{
  id: PrimaryGoal;
  title: string;
  desc: string;
}> = [
  {
    id: "wealth_creation",
    title: "Long-term wealth growth",
    desc: "Beat inflation over the next decade with disciplined equity.",
  },
  {
    id: "financial_freedom",
    title: "Financial independence or early retirement",
    desc: "Build a corpus that can eventually fund your living expenses.",
  },
  {
    id: "home_purchase",
    title: "Major milestone (home, education, business)",
    desc: "Grow steadily while protecting capital as the target date nears.",
  },
  {
    id: "capital_preservation",
    title: "Steady income and capital protection",
    desc: "Keep volatility low with arbitrage, gold, and large-cap equity.",
  },
];

const HORIZON_OPTIONS: Array<{
  id: HorizonOption;
  title: string;
  desc: string;
}> = [
  {
    id: "10_plus_yrs",
    title: "10+ years",
    desc: "Full market cycle horizon; short-term volatility is acceptable.",
  },
  {
    id: "5_10_yrs",
    title: "5 to 10 years",
    desc: "Enough time to ride through full Indian market cycles.",
  },
  {
    id: "3_5_yrs",
    title: "3 to 5 years",
    desc: "Balanced growth with a built-in shock absorber.",
  },
  {
    id: "1_3_yrs",
    title: "1 to 3 years",
    desc: "Capital safety and liquidity matter more than high returns.",
  },
];

const REACTION_OPTIONS: Array<{
  id: DrawdownReaction;
  title: string;
  desc: string;
}> = [
  {
    id: "buy_more",
    title: "Invest extra while funds are cheaper",
    desc: "I treat market corrections as long-term buying opportunities.",
  },
  {
    id: "stay_calm",
    title: "Stay the course and keep SIPs running",
    desc: "I ignore short-term noise and stick to my allocation.",
  },
  {
    id: "wait_and_watch",
    title: "Pause new money until markets stabilize",
    desc: "I prefer a steadier portfolio over maximum upside.",
  },
  {
    id: "exit_to_safety",
    title: "Move into safer debt or arbitrage",
    desc: "A 15% drop would make me uncomfortable staying invested.",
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

export default function OnboardingPage() {
  const router = useRouter();
  const { state, hydrated, updateState } = useSikkaAppState();
  const [step, setStep] = useState<number>(1);
  const [casFile, setCasFile] = useState<File | null>(null);
  const [casPassword, setCasPassword] = useState<string>("");
  const [casLoading, setCasLoading] = useState<boolean>(false);
  const [casError, setCasError] = useState<string | null>(null);
  const [importChoice, setImportChoice] = useState<"cas" | "sample" | "fresh">(
    "sample"
  );
  const fileRef = useRef<HTMLInputElement>(null);

  const computed = computeRiskAndBasket(
    state.primaryGoal,
    state.horizon,
    state.drawdownReaction,
    state.emergencyFundMonths
  );
  const matchedBasket = SIKKA_BASKETS[computed.basket];

  const handleNext = () => {
    if (step < TOTAL_STEPS) {
      if (step === 5) {
        updateState({
          riskScore: computed.riskScore,
          selectedBasket: computed.basket,
          onboardingStep: step + 1,
        });
      } else {
        updateState({ onboardingStep: step + 1 });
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

  const handleCasImport = async () => {
    if (!casFile) {
      setCasError("Please select your CAS PDF first.");
      return;
    }
    setCasLoading(true);
    setCasError(null);
    try {
      const formData = new FormData();
      formData.append("file", casFile);
      formData.append("password", casPassword);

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
        riskScore: computed.riskScore,
        selectedBasket: computed.basket,
      });
      setStep(7);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setCasError(
        err instanceof Error ? err.message : "Failed to parse CAS PDF."
      );
    } finally {
      setCasLoading(false);
    }
  };

  const handleContinueFromImport = () => {
    if (importChoice === "cas") {
      void handleCasImport();
      return;
    }
    if (importChoice === "sample") {
      updateState({
        portfolioValueInr: SAMPLE_XRAY.totalValueInr,
        holdings: SAMPLE_HOLDINGS,
        xray: SAMPLE_XRAY,
        riskScore: computed.riskScore,
        selectedBasket: computed.basket,
      });
    } else {
      updateState({
        holdings: [],
        xray: {
          totalValueInr: state.portfolioValueInr,
          regularMfValueInr: 0,
          annualCommissionDragInr: 0,
          fiveYearCompoundedDragInr: 0,
          overlapAlerts: [],
          concentrationAlerts: [],
          assetClassSplit: { Cash: 100 },
          source: "fresh",
        },
        riskScore: computed.riskScore,
        selectedBasket: computed.basket,
      });
    }
    setStep(7);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleFinish = () => {
    updateState({
      onboardingCompleted: true,
      riskScore: computed.riskScore,
      selectedBasket: computed.basket,
    });
    router.push("/app");
  };

  const progressPct = Math.round((step / TOTAL_STEPS) * 100);

  if (!hydrated) {
    return (
      <div className="min-h-screen bg-[#FFFFFF]">
        <div className="h-16 border-b border-[#182418]/10" />
        <div className="mx-auto max-w-2xl px-5 py-12 space-y-6 animate-pulse">
          <div className="h-10 w-3/4 rounded-xl bg-[#F7F7F2]" />
          <div className="h-5 w-1/2 rounded-lg bg-[#F7F7F2]" />
          <div className="space-y-3 pt-4">
            <div className="h-20 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-20 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-20 rounded-2xl bg-[#F7F7F2]" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#182418] flex flex-col selection:bg-[#DFF264] selection:text-[#182418]">
      {/* Minimal Top Bar with Honest Step Progress */}
      <header className="sticky top-0 z-30 border-b border-[#182418]/10 bg-[#FFFFFF]/95 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between px-5 sm:px-8">
          <Link href="/" aria-label="Sikka Wealth Home">
            <SikkaLogo />
          </Link>
          <div className="flex items-center gap-4">
            <span className="text-xs font-medium text-[#4E5C48] tabular-nums">
              Step {step} of {TOTAL_STEPS}
            </span>
            <Link
              href="/app"
              className="text-xs font-medium text-[#6B756B] hover:text-[#182418] transition-colors"
            >
              Skip to App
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

      {/* Focused Single-Question Stage */}
      <main className="flex-1">
        <div className="mx-auto w-full max-w-2xl px-5 pt-8 pb-16 sm:px-8 sm:pt-12 sm:pb-20">
          {/* STEP 1: Name + Primary Goal */}
          {step === 1 && (
            <div className="space-y-8">
              <div className="space-y-2.5">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  What are you building wealth for?
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  This anchors how Sikka balances growth against downside protection.
                </p>
              </div>

              <div>
                <label
                  htmlFor="user-name"
                  className="block text-xs font-medium text-[#4E5C48]"
                >
                  First name
                </label>
                <input
                  id="user-name"
                  type="text"
                  value={state.userName}
                  onChange={(e) => updateState({ userName: e.target.value })}
                  placeholder="Enter your first name"
                  className="mt-1.5 w-full rounded-xl border border-[#182418]/15 bg-[#F7F7F2]/60 px-4 py-3 text-sm font-medium text-[#182418] focus:border-[#182418] focus:bg-white focus:outline-none"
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
                        <span className="text-sm font-semibold text-[#182418] sm:text-base">
                          {opt.title}
                        </span>
                        <span
                          className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                            selected
                              ? "border-[#182418] bg-[#182418] text-[#DFF264]"
                              : "border-[#182418]/25"
                          }`}
                        >
                          {selected && (
                            <span className="h-2 w-2 rounded-full bg-[#DFF264]" />
                          )}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* STEP 2: Time Horizon */}
          {step === 2 && (
            <div className="space-y-8">
              <div className="space-y-2.5">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  When will you need most of this money?
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  Longer horizons let equity compound; shorter timelines require more arbitrage and gold cushion.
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
                        <span className="text-sm font-semibold text-[#182418] sm:text-base">
                          {opt.title}
                        </span>
                        <span
                          className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                            selected
                              ? "border-[#182418] bg-[#182418]"
                              : "border-[#182418]/25"
                          }`}
                        >
                          {selected && (
                            <span className="h-2 w-2 rounded-full bg-[#DFF264]" />
                          )}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* STEP 3: Drawdown Reaction */}
          {step === 3 && (
            <div className="space-y-8">
              <div className="space-y-2.5">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  If your portfolio drops 15% in a sharp market fall, what do you do?
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  There is no right answer, only the portfolio you can stay invested in.
                </p>
              </div>

              <div className="space-y-3">
                {REACTION_OPTIONS.map((opt) => {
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
                        <span className="text-sm font-semibold text-[#182418] sm:text-base">
                          {opt.title}
                        </span>
                        <span
                          className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                            selected
                              ? "border-[#182418] bg-[#182418]"
                              : "border-[#182418]/25"
                          }`}
                        >
                          {selected && (
                            <span className="h-2 w-2 rounded-full bg-[#DFF264]" />
                          )}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#4E5C48]">{opt.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* STEP 4: Portfolio Size & Monthly SIP */}
          {step === 4 && (
            <div className="space-y-8">
              <div className="space-y-2.5">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  How much are you investing or managing today?
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  Used to size your per-fund allocations and estimate Regular-to-Direct savings.
                </p>
              </div>

              <div className="space-y-6 rounded-3xl border border-[#182418]/10 bg-[#F7F7F2]/70 p-6">
                <div>
                  <div className="flex items-baseline justify-between">
                    <label
                      htmlFor="onboard-portfolio"
                      className="text-xs font-medium text-[#4E5C48]"
                    >
                      Existing Mutual Funds &amp; Investments
                    </label>
                    <span className="font-display text-2xl font-semibold text-[#182418] tabular-nums">
                      {formatInrCompact(state.portfolioValueInr)}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {PORTFOLIO_PRESETS.map((amt) => (
                      <button
                        key={amt}
                        type="button"
                        onClick={() => updateState({ portfolioValueInr: amt })}
                        className={`rounded-full px-3 py-1 text-xs font-medium transition-colors cursor-pointer tabular-nums ${
                          state.portfolioValueInr === amt
                            ? "bg-[#182418] text-[#DFF264]"
                            : "bg-white text-[#4E5C48] border border-[#182418]/10 hover:text-[#182418]"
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

                <div className="border-t border-[#182418]/10 pt-5">
                  <div className="flex items-baseline justify-between">
                    <label
                      htmlFor="onboard-sip"
                      className="text-xs font-medium text-[#4E5C48]"
                    >
                      Monthly SIP Capacity
                    </label>
                    <span className="font-display text-2xl font-semibold text-[#182418] tabular-nums">
                      {formatInrExact(state.monthlySipInr)} / mo
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {SIP_PRESETS.map((amt) => (
                      <button
                        key={amt}
                        type="button"
                        onClick={() => updateState({ monthlySipInr: amt })}
                        className={`rounded-full px-3 py-1 text-xs font-medium transition-colors cursor-pointer tabular-nums ${
                          state.monthlySipInr === amt
                            ? "bg-[#182418] text-[#DFF264]"
                            : "bg-white text-[#4E5C48] border border-[#182418]/10 hover:text-[#182418]"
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
              </div>
            </div>
          )}

          {/* STEP 5: Safety Cushion & Existing Assets */}
          {step === 5 && (
            <div className="space-y-8">
              <div className="space-y-2.5">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  Quick household safety check.
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  So Sikka never puts emergency cash at risk or doubles up on assets you already own.
                </p>
              </div>

              <div className="space-y-4">
                <div className="rounded-2xl border border-[#182418]/12 bg-white p-5">
                  <p className="text-sm font-semibold text-[#182418]">
                    How many months of living expenses do you keep in bank / FD?
                  </p>
                  <div className="mt-3 grid grid-cols-4 gap-2">
                    {[
                      { val: 2, label: "< 3 mo" },
                      { val: 4, label: "3–6 mo" },
                      { val: 6, label: "6–12 mo" },
                      { val: 12, label: "12+ mo" },
                    ].map((opt) => (
                      <button
                        key={opt.val}
                        type="button"
                        onClick={() =>
                          updateState({ emergencyFundMonths: opt.val })
                        }
                        className={`rounded-xl py-2.5 text-xs font-semibold transition-all cursor-pointer ${
                          state.emergencyFundMonths === opt.val
                            ? "bg-[#182418] text-[#DFF264]"
                            : "bg-[#F7F7F2] text-[#4E5C48] hover:text-[#182418]"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    updateState({
                      hasRealEstateOrGold: !state.hasRealEstateOrGold,
                    })
                  }
                  className={`w-full rounded-2xl border p-5 text-left transition-all cursor-pointer flex items-center justify-between gap-4 ${
                    state.hasRealEstateOrGold
                      ? "border-[#182418] bg-[#F5FCEB]"
                      : "border-[#182418]/12 bg-white hover:border-[#182418]/30"
                  }`}
                >
                  <div>
                    <p className="text-sm font-semibold text-[#182418]">
                      I already hold meaningful physical gold or real estate
                    </p>
                    <p className="mt-0.5 text-xs text-[#4E5C48]">
                      Helps us avoid over-allocating to REITs or gold sleeves.
                    </p>
                  </div>
                  <span
                    className={`h-6 w-11 shrink-0 rounded-full p-0.5 transition-colors ${
                      state.hasRealEstateOrGold ? "bg-[#182418]" : "bg-[#D4DAD2]"
                    }`}
                  >
                    <span
                      className={`block h-5 w-5 rounded-full bg-white transition-transform ${
                        state.hasRealEstateOrGold ? "translate-x-5" : ""
                      }`}
                    />
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() =>
                    updateState({ hasEmployerStock: !state.hasEmployerStock })
                  }
                  className={`w-full rounded-2xl border p-5 text-left transition-all cursor-pointer flex items-center justify-between gap-4 ${
                    state.hasEmployerStock
                      ? "border-[#182418] bg-[#F5FCEB]"
                      : "border-[#182418]/12 bg-white hover:border-[#182418]/30"
                  }`}
                >
                  <div>
                    <p className="text-sm font-semibold text-[#182418]">
                      I hold significant ESOPs / RSUs in my employer
                    </p>
                    <p className="mt-0.5 text-xs text-[#4E5C48]">
                      Flags single-stock and sector concentration in your X-Ray.
                    </p>
                  </div>
                  <span
                    className={`h-6 w-11 shrink-0 rounded-full p-0.5 transition-colors ${
                      state.hasEmployerStock ? "bg-[#182418]" : "bg-[#D4DAD2]"
                    }`}
                  >
                    <span
                      className={`block h-5 w-5 rounded-full bg-white transition-transform ${
                        state.hasEmployerStock ? "translate-x-5" : ""
                      }`}
                    />
                  </span>
                </button>
              </div>
            </div>
          )}

          {/* STEP 6: Import Current Portfolio (Real CAS PDF or Sample) */}
          {step === 6 && (
            <div className="space-y-7">
              <div className="space-y-2.5">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  Bring in your existing holdings.
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  Upload your read-only CAS PDF to run a real fee &amp; overlap X-Ray, or explore immediately with a sample portfolio.
                </p>
              </div>

              <div className="space-y-3">
                {/* Option A: Real CAS PDF */}
                <div
                  className={`rounded-2xl border p-5 transition-all ${
                    importChoice === "cas"
                      ? "border-[#182418] bg-[#F5FCEB]/60"
                      : "border-[#182418]/12 bg-white hover:border-[#182418]/30"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setImportChoice("cas")}
                    className="w-full text-left cursor-pointer"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <span className="text-sm font-semibold text-[#182418]">
                        Upload CAMS / KFintech / NSDL CAS PDF
                      </span>
                      <span className="shrink-0 rounded-full bg-[#182418] px-2.5 py-0.5 text-[11px] font-semibold text-[#DFF264]">
                        Live X-Ray
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-[#4E5C48]">
                      Parsed in memory only. Your PDF and password are never stored.
                    </p>
                  </button>

                  {importChoice === "cas" && (
                    <div className="mt-4 space-y-3 border-t border-[#182418]/10 pt-4">
                      <input
                        ref={fileRef}
                        type="file"
                        accept=".pdf,application/pdf"
                        className="hidden"
                        onChange={(e) => {
                          setCasError(null);
                          setCasFile(e.target.files?.[0] ?? null);
                        }}
                      />
                      <button
                        type="button"
                        onClick={() => fileRef.current?.click()}
                        className="w-full rounded-xl border border-dashed border-[#182418]/30 bg-white px-4 py-3 text-xs font-medium text-[#182418] hover:bg-[#F7F7F2] active:scale-[0.99] transition-all cursor-pointer"
                      >
                        {casFile
                          ? `Selected: ${casFile.name} (${Math.round(casFile.size / 1024)} KB)`
                          : "Choose CAS PDF file"}
                      </button>
                      <div>
                        <label
                          htmlFor="cas-password"
                          className="block text-xs font-medium text-[#4E5C48]"
                        >
                          PDF password (usually your PAN)
                        </label>
                        <input
                          id="cas-password"
                          type="password"
                          value={casPassword}
                          onChange={(e) => setCasPassword(e.target.value)}
                          placeholder="Enter PDF password"
                          className="mt-1.5 w-full rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 text-xs text-[#182418] placeholder:text-[#6B756B] focus:border-[#182418] focus:outline-none"
                        />
                      </div>
                      {casError && (
                        <p className="text-xs font-medium text-[#8A4B12]">{casError}</p>
                      )}
                    </div>
                  )}
                </div>

                {/* Option B: Instant Sample Portfolio */}
                <button
                  type="button"
                  onClick={() => setImportChoice("sample")}
                  className={`w-full rounded-2xl border p-5 text-left transition-all active:scale-[0.99] cursor-pointer ${
                    importChoice === "sample"
                      ? "border-[#182418] bg-[#F5FCEB]"
                      : "border-[#182418]/12 bg-white hover:border-[#182418]/30"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-sm font-semibold text-[#182418]">
                      Explore with a sample ₹25L portfolio
                    </span>
                    <span className="shrink-0 text-xs font-medium text-[#4E5C48]">
                      Fastest preview
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-[#4E5C48]">
                    Pre-loaded with 5 mutual funds (3 Regular, 2 Direct) so you can test the portfolio X-Ray and rebalance right away.
                  </p>
                </button>

                {/* Option C: Starting Fresh */}
                <button
                  type="button"
                  onClick={() => setImportChoice("fresh")}
                  className={`w-full rounded-2xl border p-5 text-left transition-all active:scale-[0.99] cursor-pointer ${
                    importChoice === "fresh"
                      ? "border-[#182418] bg-[#F5FCEB]"
                      : "border-[#182418]/12 bg-white hover:border-[#182418]/30"
                  }`}
                >
                  <span className="text-sm font-semibold text-[#182418]">
                    Skip for now, I&apos;m starting fresh
                  </span>
                  <p className="mt-1 text-xs text-[#4E5C48]">
                    Go straight to your personalized 3-basket plan and SIP allocation.
                  </p>
                </button>
              </div>
            </div>
          )}

          {/* STEP 7: Personalized Plan Reveal */}
          {step === 7 && (
            <div className="space-y-7">
              <div className="space-y-2">
                <h1 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  {state.userName ? `${state.userName}, here` : "Here"} is your recommended plan.
                </h1>
                <p className="text-sm text-[#4E5C48] sm:text-base">
                  Matched to your horizon and risk profile. Direct Growth funds held in your own PAN.
                </p>
              </div>

              <div className="rounded-3xl bg-[#182418] p-6 sm:p-8 text-white space-y-6">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-5">
                  <div>
                    <p className="text-xs text-[#9AA69A]">Matched Core Basket</p>
                    <p className="mt-1 font-display text-2xl font-semibold text-white sm:text-3xl">
                      Sikka {matchedBasket.name}
                    </p>
                    <p className="mt-1 text-xs text-[#D4DAD2]">
                      {matchedBasket.tagline}
                    </p>
                  </div>
                  <div className="rounded-2xl bg-white/[0.07] px-4 py-2.5 text-right">
                    <p className="text-[11px] text-[#9AA69A]">Risk Score</p>
                    <p className="font-display text-xl font-semibold text-[#DFF264] tabular-nums">
                      {computed.riskScore} / 100
                    </p>
                  </div>
                </div>

                {/* Allocation Bar */}
                <div className="space-y-2.5">
                  <div className="flex h-3 w-full overflow-hidden rounded-full bg-white/10">
                    {matchedBasket.segments.map((seg, idx) => (
                      <div
                        key={seg.label}
                        style={{
                          width: `${seg.pct}%`,
                          backgroundColor:
                            idx === 0
                              ? "#DFF264"
                              : idx === 1
                                ? "#C68B4B"
                                : "#9AA69A",
                        }}
                      />
                    ))}
                  </div>
                  <div className="flex flex-wrap gap-4 text-xs text-[#D4DAD2]">
                    {matchedBasket.segments.map((seg, idx) => (
                      <span key={seg.label} className="inline-flex items-center gap-1.5">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{
                            backgroundColor:
                              idx === 0
                                ? "#DFF264"
                                : idx === 1
                                  ? "#C68B4B"
                                  : "#9AA69A",
                          }}
                        />
                        {seg.label} ({seg.pct}%)
                      </span>
                    ))}
                  </div>
                </div>

                {/* Snapshot Metrics */}
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 pt-1">
                  <div className="rounded-2xl bg-white/[0.06] p-4">
                    <p className="text-[11px] text-[#9AA69A]">Monthly SIP</p>
                    <p className="mt-1 font-semibold text-white tabular-nums">
                      {formatInrExact(state.monthlySipInr)}
                    </p>
                  </div>
                  <div className="rounded-2xl bg-white/[0.06] p-4">
                    <p className="text-[11px] text-[#9AA69A]">Underlying Funds</p>
                    <p className="mt-1 font-semibold text-white tabular-nums">
                      {matchedBasket.funds.length} Direct schemes
                    </p>
                  </div>
                  <div className="rounded-2xl bg-white/[0.06] p-4">
                    <p className="text-[11px] text-[#9AA69A]">Est. Annual Fee Leak</p>
                    <p className="mt-1 font-semibold text-[#DFF264] tabular-nums">
                      {formatInrExact(state.xray.annualCommissionDragInr)} / yr
                    </p>
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={handleFinish}
                className="w-full rounded-full bg-[#182418] py-4 text-sm font-semibold text-[#DFF264] shadow-sm transition-all hover:bg-[#243A24] active:scale-[0.98] cursor-pointer"
              >
                Open portfolio
              </button>
            </div>
          )}

          {/* Bottom Step Navigation (Steps 1–6) */}
          {step < TOTAL_STEPS && (
            <div className="mt-10 flex items-center justify-between border-t border-[#182418]/10 pt-6">
              <button
                type="button"
                onClick={handleBack}
                disabled={step === 1}
                className="rounded-full border border-[#182418]/15 px-5 py-2.5 text-xs font-semibold text-[#182418] transition-all hover:bg-[#F7F7F2] active:scale-[0.98] disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
              >
                Back
              </button>

              {step === 6 ? (
                <button
                  type="button"
                  onClick={handleContinueFromImport}
                  disabled={casLoading}
                  className="rounded-full bg-[#182418] px-7 py-2.5 text-xs font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98] disabled:opacity-50 cursor-pointer"
                >
                  {casLoading
                    ? "Analyzing CAS PDF..."
                    : importChoice === "cas"
                      ? "Scan PDF & build plan"
                      : "Build my plan"}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleNext}
                  className="rounded-full bg-[#182418] px-7 py-2.5 text-xs font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98] cursor-pointer"
                >
                  Continue
                </button>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
