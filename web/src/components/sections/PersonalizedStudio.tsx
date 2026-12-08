"use client";

import { useEffect, useMemo, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Loader2,
  Lock,
  RefreshCw,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import HairlineRebalancer from "@/components/HairlineRebalancer";
import PaymentCheckoutPanel from "@/components/pipeline/PaymentCheckoutPanel";
import {
  fetchUnlockedBlueprint,
  formatINR,
  PersonalizedPreviewResponse,
  previewPersonalizedPortfolio,
  RebalanceGoal,
  UnlockedBlueprintResponse,
} from "@/lib/sikkaApi";

type Stage = "intro" | "wizard" | "loading" | "preview" | "unlocked";

const GOAL_CARDS: { value: RebalanceGoal; title: string; desc: string }[] = [
  { value: "TAX_AWARE", title: "Tax-Smart Compounding", desc: "Prioritize Sec 112A ₹1.25L LTCG harvesting & minimize STCG churn." },
  { value: "MAINTAIN", title: "Steady Balanced Drift", desc: "Keep Equity, Gold & Debt aligned inside a tight drift band." },
  { value: "PROTECT", title: "Capital Preservation", desc: "Cap drawdowns with Minimum-Variance & elevated debt/gold cushion." },
  { value: "CASH_FLOW", title: "Smart SIP Cash-Flow", desc: "Deploy new monthly deposits into underweight assets before selling." },
  { value: "GROWTH", title: "High-Conviction Growth", desc: "Maximize risk-adjusted CAGR using Max-Sharpe tangency weighting." },
];

const CAPITAL_PRESETS = [
  { label: "₹5L", value: 500_000 },
  { label: "₹15L", value: 1_500_000 },
  { label: "₹25L", value: 2_500_000 },
  { label: "₹50L", value: 5_000_000 },
  { label: "₹1Cr+", value: 10_000_000 },
] as const;

const HORIZON_OPTIONS = [
  { value: "1_3Y", years: 2, label: "1–3 Years", desc: "Short-to-medium horizon; liquidity & drawdown control first." },
  { value: "3_7Y", years: 5, label: "3–7 Years", desc: "Medium cycle compounding across equity, gold & short debt." },
  { value: "7Y_PLUS", years: 10, label: "7+ Years", desc: "Long-horizon wealth compounding with full cycle resilience." },
] as const;

const AGE_OPTIONS = [
  { value: "UNDER_35", label: "Under 35" },
  { value: "35_50", label: "35 – 50" },
  { value: "51_60", label: "51 – 60" },
  { value: "OVER_60", label: "60+" },
] as const;

const INCOME_OPTIONS = [
  "< ₹25 Lakhs",
  "₹25L – ₹50L",
  "₹50L – ₹1 Crore",
  "₹1 Crore+",
] as const;

const BUFFER_OPTIONS = [
  { value: "YES_6M", label: "6+ Months Cash Reserve" },
  { value: "PARTIAL_3M", label: "3 Months Reserve" },
  { value: "MINIMAL", label: "Minimal (<3 Months)" },
] as const;

const REFLEX_OPTIONS = [
  { value: "DEFENSIVE", label: "Protect & Shift to Debt", desc: "A 20% market drop makes me uncomfortable; cap volatility." },
  { value: "BALANCED", label: "Hold & Rebalance Systematically", desc: "Stay invested and rebalance into cheaper sleeves." },
  { value: "AGGRESSIVE", label: "Buy More at Lower Prices", desc: "I can tolerate short-term swings for higher long-term compounding." },
] as const;

const KNOWLEDGE_OPTIONS = [
  { value: "NOVICE", label: "First-Time Direct Investor" },
  { value: "INTERMEDIATE", label: "3+ Years in Equities / MFs" },
  { value: "EXPERIENCED", label: "Active Direct Equity Investor" },
] as const;

const SECTOR_EXCLUSIONS = ["IT", "FINANCIALS", "AUTO", "METALS"] as const;
const BROKERS = ["Zerodha", "Dhan", "Angel One", "Upstox", "Other CDSL/NSDL"] as const;

export default function PersonalizedStudio() {
  const [stage, setStage] = useState<Stage>("intro");
  const [step, setStep] = useState<number>(1);

  // 7-question MCQ state
  const [goal, setGoal] = useState<RebalanceGoal>("TAX_AWARE");
  const [capital, setCapital] = useState<number>(1_500_000);
  const [horizonBand, setHorizonBand] = useState<"1_3Y" | "3_7Y" | "7Y_PLUS">("3_7Y");
  const [horizonYears, setHorizonYears] = useState<number>(5);
  const [age, setAge] = useState<string>("35_50");
  const [income, setIncome] = useState<string>("₹25L – ₹50L");
  const [buffer, setBuffer] = useState<string>("YES_6M");
  const [reflex, setReflex] = useState<string>("BALANCED");
  const [knowledge, setKnowledge] = useState<string>("INTERMEDIATE");
  const [excludedSectors, setExcludedSectors] = useState<string[]>([]);
  const [excludedTickersRaw, setExcludedTickersRaw] = useState<string>("");
  const [broker, setBroker] = useState<string>("Zerodha");
  const [consent, setConsent] = useState<boolean>(true);

  const [synthPhase, setSynthPhase] = useState<number>(0);
  const [preview, setPreview] = useState<PersonalizedPreviewResponse | null>(null);
  const [btWindow, setBtWindow] = useState<string>("3Y");
  const [unlocked, setUnlocked] = useState<UnlockedBlueprintResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Listen for custom event from Hero / Pillar cards to jump straight into wizard
  useEffect(() => {
    const handler = () => {
      setStage("wizard");
      setStep(1);
    };
    window.addEventListener("sikka:start-personalized", handler);
    return () => window.removeEventListener("sikka:start-personalized", handler);
  }, []);

  const toggleSector = (sec: string) => {
    setExcludedSectors((prev) =>
      prev.includes(sec) ? prev.filter((s) => s !== sec) : [...prev, sec]
    );
  };

  async function runSynthesis() {
    if (!consent) {
      setErrorMsg("Please confirm consent for SEBI RIA suitability scoring.");
      return;
    }
    setErrorMsg(null);
    setStage("loading");
    setSynthPhase(1);

    const t1 = window.setTimeout(() => setSynthPhase(2), 650);
    const t2 = window.setTimeout(() => setSynthPhase(3), 1400);

    try {
      const excludedTickers = excludedTickersRaw
        .split(/[,\s]+/)
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);

      const objectiveMap: Record<RebalanceGoal, string> = {
        PROTECT: "PRESERVE",
        MAINTAIN: "INCOME",
        CASH_FLOW: "GROWTH",
        TAX_AWARE: "GROWTH",
        GROWTH: "MAX_GROWTH",
      };

      const res = await previewPersonalizedPortfolio({
        age,
        income,
        buffer,
        horizon: horizonBand,
        reflex,
        objective: objectiveMap[goal],
        knowledge,
        dependents: "SOME",
        capital,
        broker: broker.toUpperCase().includes("DHAN")
          ? "DHAN"
          : broker.toUpperCase().includes("ANGEL")
          ? "ANGEL_ONE"
          : "ZERODHA",
        excluded_sectors: excludedSectors,
        excluded_tickers: excludedTickers,
        goal,
        horizon_years: horizonYears,
        prefer_tax_harvest: goal === "TAX_AWARE",
      });

      setPreview(res);
      const avail = Object.keys(res.backtest?.windows || {});
      if (avail.length > 0) {
        setBtWindow(avail.includes("3Y") ? "3Y" : avail[avail.length - 1]);
      }
      setStage("preview");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not synthesize personalized portfolio.");
      setStage("wizard");
    } finally {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
    }
  }

  async function handleUnlocked(authToken?: string) {
    if (!preview) return;
    setErrorMsg(null);
    try {
      const data = await fetchUnlockedBlueprint(preview.blueprint_id, authToken);
      setUnlocked(data);
      setStage("unlocked");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load unlocked blueprint.");
    }
  }

  const activeBacktest = useMemo(() => {
    const wins = preview?.backtest?.windows;
    if (!wins) return null;
    return wins[btWindow] || Object.values(wins)[0] || null;
  }, [preview, btWindow]);

  const btSvg = useMemo(() => {
    const curve = activeBacktest?.equity_curve || [];
    if (curve.length < 2) return null;
    const pVals = curve.map((c) => c.portfolio);
    const bVals = curve.map((c) => c.benchmark ?? c.portfolio);
    const all = [...pVals, ...bVals];
    const min = Math.min(...all);
    const max = Math.max(...all);
    const span = Math.max(1, max - min);
    const w = 540;
    const h = 136;
    const pad = 10;
    const toPath = (arr: number[]) =>
      arr
        .map((v, i) => {
          const x = (i / (arr.length - 1)) * w;
          const y = pad + (1 - (v - min) / span) * (h - pad * 2);
          return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(" ");
    return { portfolio: toPath(pVals), benchmark: toPath(bVals) };
  }, [activeBacktest]);

  return (
    <section
      id="studio"
      className="bg-surface-pistachio py-16 md:py-24 px-5 sm:px-8 border-t border-ink/10"
    >
      <div className="max-w-[1120px] mx-auto">
        <div className="max-w-2xl">
          <p className="text-sm font-medium text-olive-accent">
            1-of-1 Personalized Portfolio Maker &amp; Rebalancer
          </p>
          <h2 className="mt-2 font-display text-[clamp(2rem,4vw,3.1rem)] font-medium tracking-[-0.03em] leading-[1.08] text-ink">
            Constructed for your risk, goal &amp; Demat constraints
          </h2>
          <p className="mt-3 text-base text-ink-muted leading-relaxed">
            Answer 7 quick questions. Our engine solves your custom asset &amp; sector weights, runs a point-in-time Indian market backtest, sets your drift &amp; tax-harvest rules, and unlocks exact execution upon activation.
          </p>
        </div>

        {/* STAGE 1: INTRO */}
        {stage === "intro" && (
          <div className="mt-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 rounded-2xl border border-ink/10 bg-surface-white p-6">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-semibold uppercase tracking-[0.08em] text-ink-muted">
                  3-Plate Drift Engine
                </span>
                <span className="text-xs font-semibold text-olive-accent">SIKKA-PERS-1OF1</span>
              </div>
              <HairlineRebalancer driftPct={preview?.policy.drift_corridor_pct ?? 4} />
            </div>

            <div className="lg:col-span-7 rounded-2xl border border-ink/10 bg-surface-white p-6 sm:p-8 space-y-6">
              <div>
                <h3 className="font-display text-2xl font-medium text-ink">
                  How your 1-of-1 pipeline works
                </h3>
                <p className="mt-1.5 text-sm text-ink-muted">
                  Zero generic templates. Every portfolio is mathematically tailored under SEBI RIA suitability standards.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                {[
                  { n: "01", t: "7-Question Suitability & Goal MCQs", d: "Takes ~60 seconds. Captures capital, horizon, risk buffer & ESOP exclusions." },
                  { n: "02", t: "Real Optimizer & Parquet Backtest", d: "Solves HRP / Max-Sharpe / Min-Variance weights and backtests against Nifty 50." },
                  { n: "03", t: "Custom Rebalance & Sec 112A Rules", d: "Inspect your sector mix, drift corridor, and exact payable fee before paying." },
                  { n: "04", t: "Unlock & Direct Demat Execution", d: "Activate via bank gateway/Razorpay to reveal whole-share trades & 24/7 monitoring." },
                ].map((item) => (
                  <div key={item.n} className="rounded-xl bg-surface-tint p-4 border border-ink/10">
                    <div className="text-[11px] font-semibold text-olive-accent">{item.n}</div>
                    <div className="mt-1 font-semibold text-ink text-sm">{item.t}</div>
                    <div className="mt-1 text-ink-muted leading-relaxed">{item.d}</div>
                  </div>
                ))}
              </div>

              <button
                type="button"
                onClick={() => {
                  setStage("wizard");
                  setStep(1);
                }}
                className="w-full min-h-[50px] rounded-xl bg-forest-deep text-surface-pistachio text-sm font-semibold px-6 flex items-center justify-center gap-2 cursor-pointer transition-transform active:scale-[0.98]"
              >
                <SlidersHorizontal className="w-4 h-4" />
                <span>Start 7-Question Portfolio Assessment</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* STAGE 2: 7-STEP MCQ WIZARD */}
        {stage === "wizard" && (
          <div className="mt-10 max-w-2xl mx-auto rounded-2xl border border-ink/10 bg-surface-white p-6 sm:p-8 shadow-sm space-y-6">
            <div className="flex items-center justify-between gap-4">
              <span className="text-xs font-semibold uppercase tracking-[0.08em] text-olive-accent">
                Question {step} of 7
              </span>
              <div className="flex-1 h-2 rounded-full bg-surface-tint overflow-hidden">
                <div
                  className="h-full bg-forest-deep transition-all duration-300"
                  style={{ width: `${(step / 7) * 100}%` }}
                />
              </div>
              <button
                type="button"
                onClick={() => setStage("intro")}
                className="text-xs text-ink-muted hover:text-ink cursor-pointer"
              >
                Cancel
              </button>
            </div>

            {step === 1 && (
              <div className="space-y-3">
                <h3 className="font-display text-2xl font-medium text-ink">
                  What is your primary goal for this portfolio?
                </h3>
                <div className="space-y-2.5">
                  {GOAL_CARDS.map((g) => (
                    <button
                      key={g.value}
                      type="button"
                      onClick={() => {
                        setGoal(g.value);
                        setStep(2);
                      }}
                      className={`w-full rounded-xl border p-4 text-left transition-colors cursor-pointer ${
                        goal === g.value
                          ? "border-forest-deep bg-surface-pistachio/60"
                          : "border-ink/15 bg-surface-white hover:bg-surface-tint"
                      }`}
                    >
                      <div className="font-semibold text-sm text-ink">{g.title}</div>
                      <div className="text-xs text-ink-muted mt-0.5">{g.desc}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-4">
                <h3 className="font-display text-2xl font-medium text-ink">
                  How much capital will you allocate?
                </h3>
                <div className="grid grid-cols-5 gap-2">
                  {CAPITAL_PRESETS.map((p) => (
                    <button
                      key={p.label}
                      type="button"
                      onClick={() => setCapital(p.value)}
                      className={`min-h-[44px] rounded-xl border text-xs sm:text-sm font-semibold cursor-pointer ${
                        capital === p.value
                          ? "bg-forest-deep text-surface-pistachio border-forest-deep"
                          : "bg-surface-white text-ink border-ink/15 hover:bg-surface-tint"
                      }`}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
                <div>
                  <label htmlFor="wizard-cap" className="block text-xs font-medium text-ink-muted mb-1">
                    Or enter exact INR amount
                  </label>
                  <input
                    id="wizard-cap"
                    type="number"
                    min={100000}
                    step={50000}
                    value={capital}
                    onChange={(e) => setCapital(Math.max(100000, Number(e.target.value) || 100000))}
                    className="w-full min-h-[46px] rounded-xl border border-ink/20 px-3.5 text-sm text-ink tabular-nums"
                  />
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-3">
                <h3 className="font-display text-2xl font-medium text-ink">
                  How long can you stay invested without needing this capital?
                </h3>
                <div className="space-y-2.5">
                  {HORIZON_OPTIONS.map((h) => (
                    <button
                      key={h.value}
                      type="button"
                      onClick={() => {
                        setHorizonBand(h.value);
                        setHorizonYears(h.years);
                        setStep(4);
                      }}
                      className={`w-full rounded-xl border p-4 text-left cursor-pointer ${
                        horizonBand === h.value
                          ? "border-forest-deep bg-surface-pistachio/60"
                          : "border-ink/15 hover:bg-surface-tint"
                      }`}
                    >
                      <div className="font-semibold text-sm text-ink">{h.label}</div>
                      <div className="text-xs text-ink-muted mt-0.5">{h.desc}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {step === 4 && (
              <div className="space-y-4">
                <h3 className="font-display text-2xl font-medium text-ink">
                  Your financial capacity profile
                </h3>
                <div>
                  <div className="text-xs font-medium text-ink-muted mb-2">Age bracket</div>
                  <div className="grid grid-cols-4 gap-2">
                    {AGE_OPTIONS.map((a) => (
                      <button
                        key={a.value}
                        type="button"
                        onClick={() => setAge(a.value)}
                        className={`min-h-[40px] rounded-lg border text-xs font-medium cursor-pointer ${
                          age === a.value ? "bg-forest-deep text-surface-pistachio border-forest-deep" : "border-ink/15"
                        }`}
                      >
                        {a.label}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-xs font-medium text-ink-muted mb-2">Annual income</div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    {INCOME_OPTIONS.map((inc) => (
                      <button
                        key={inc}
                        type="button"
                        onClick={() => setIncome(inc)}
                        className={`min-h-[40px] rounded-lg border text-xs font-medium px-2 cursor-pointer ${
                          income === inc ? "bg-forest-deep text-surface-pistachio border-forest-deep" : "border-ink/15"
                        }`}
                      >
                        {inc}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-xs font-medium text-ink-muted mb-2">Emergency cash reserve</div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    {BUFFER_OPTIONS.map((b) => (
                      <button
                        key={b.value}
                        type="button"
                        onClick={() => setBuffer(b.value)}
                        className={`min-h-[40px] rounded-lg border text-xs font-medium px-2 cursor-pointer ${
                          buffer === b.value ? "bg-forest-deep text-surface-pistachio border-forest-deep" : "border-ink/15"
                        }`}
                      >
                        {b.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {step === 5 && (
              <div className="space-y-4">
                <h3 className="font-display text-2xl font-medium text-ink">
                  If markets drop 20% in a month, what is your instinct?
                </h3>
                <div className="space-y-2.5">
                  {REFLEX_OPTIONS.map((r) => (
                    <button
                      key={r.value}
                      type="button"
                      onClick={() => setReflex(r.value)}
                      className={`w-full rounded-xl border p-3.5 text-left cursor-pointer ${
                        reflex === r.value
                          ? "border-forest-deep bg-surface-pistachio/60"
                          : "border-ink/15 hover:bg-surface-tint"
                      }`}
                    >
                      <div className="font-semibold text-sm text-ink">{r.label}</div>
                      <div className="text-xs text-ink-muted mt-0.5">{r.desc}</div>
                    </button>
                  ))}
                </div>
                <div>
                  <div className="text-xs font-medium text-ink-muted mb-2">Equity investing experience</div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    {KNOWLEDGE_OPTIONS.map((k) => (
                      <button
                        key={k.value}
                        type="button"
                        onClick={() => setKnowledge(k.value)}
                        className={`min-h-[40px] rounded-lg border text-xs font-medium px-2 cursor-pointer ${
                          knowledge === k.value ? "bg-forest-deep text-surface-pistachio border-forest-deep" : "border-ink/15"
                        }`}
                      >
                        {k.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {step === 6 && (
              <div className="space-y-4">
                <h3 className="font-display text-2xl font-medium text-ink">
                  Any sectors or ESOP stocks to exclude?
                </h3>
                <p className="text-xs text-ink-muted">
                  Avoid doubling up on concentrated employer RSUs or sectors you already hold heavily.
                </p>
                <div className="flex flex-wrap gap-2">
                  {SECTOR_EXCLUSIONS.map((sec) => {
                    const active = excludedSectors.includes(sec);
                    return (
                      <button
                        key={sec}
                        type="button"
                        onClick={() => toggleSector(sec)}
                        className={`min-h-[40px] px-4 rounded-lg border text-xs font-semibold cursor-pointer ${
                          active
                            ? "bg-forest-deep text-surface-pistachio border-forest-deep"
                            : "bg-surface-white text-ink border-ink/15"
                        }`}
                      >
                        Exclude {sec}
                      </button>
                    );
                  })}
                </div>
                <div>
                  <label htmlFor="wizard-esop" className="block text-xs font-medium text-ink-muted mb-1">
                    Optional NSE tickers to exclude (comma-separated, e.g. TCS, INFY)
                  </label>
                  <input
                    id="wizard-esop"
                    type="text"
                    value={excludedTickersRaw}
                    onChange={(e) => setExcludedTickersRaw(e.target.value)}
                    placeholder="e.g. TCS, RELIANCE"
                    className="w-full min-h-[44px] rounded-xl border border-ink/20 px-3.5 text-sm text-ink uppercase"
                  />
                </div>
              </div>
            )}

            {step === 7 && (
              <div className="space-y-4">
                <h3 className="font-display text-2xl font-medium text-ink">
                  Select your Demat broker &amp; confirm assessment
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {BROKERS.map((b) => (
                    <button
                      key={b}
                      type="button"
                      onClick={() => setBroker(b)}
                      className={`min-h-[44px] rounded-xl border text-xs font-semibold px-3 cursor-pointer ${
                        broker === b
                          ? "bg-forest-deep text-surface-pistachio border-forest-deep"
                          : "bg-surface-white text-ink border-ink/15"
                      }`}
                    >
                      {b}
                    </button>
                  ))}
                </div>
                <label className="flex items-start gap-2.5 text-xs text-ink-muted cursor-pointer pt-2">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-forest-deep"
                  />
                  <span>
                    I consent to SEBI IA Regulation 16–17 suitability scoring and constructing a non-discretionary personalized blueprint for my Demat.
                  </span>
                </label>
              </div>
            )}

            {errorMsg && <p role="alert" className="text-xs font-medium text-red-700">{errorMsg}</p>}

            <div className="flex items-center justify-between pt-4 border-t border-ink/10">
              <button
                type="button"
                disabled={step === 1}
                onClick={() => setStep((s) => Math.max(1, s - 1))}
                className="min-h-[44px] px-4 rounded-xl border border-ink/15 text-xs font-semibold text-ink inline-flex items-center gap-1.5 disabled:opacity-40 cursor-pointer"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                Back
              </button>

              {step < 7 ? (
                <button
                  type="button"
                  onClick={() => setStep((s) => Math.min(7, s + 1))}
                  className="min-h-[44px] px-5 rounded-xl bg-forest-deep text-surface-pistachio text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
                >
                  Next
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={runSynthesis}
                  className="min-h-[44px] px-6 rounded-xl bg-forest-deep text-surface-pistachio text-xs font-semibold inline-flex items-center gap-2 cursor-pointer"
                >
                  <span>Build My Personalized Portfolio</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        )}

        {/* STAGE 3: SYNTHESIS LOADING */}
        {stage === "loading" && (
          <div className="mt-10 max-w-xl mx-auto rounded-2xl border border-ink/10 bg-surface-white p-8 text-center space-y-5">
            <Loader2 className="w-10 h-10 text-forest-deep animate-spin mx-auto" />
            <div>
              <h3 className="font-display text-2xl font-medium text-ink">
                Building your 1-of-1 portfolio...
              </h3>
              <p className="mt-1 text-xs text-ink-muted">
                Running deterministic optimization &amp; historical Indian market backtest.
              </p>
            </div>
            <div className="space-y-2 text-left text-xs max-w-sm mx-auto">
              {[
                { idx: 1, label: "Scoring SEBI RIA capacity & tolerance gates" },
                { idx: 2, label: "Solving multi-asset covariance & integer share allocation" },
                { idx: 3, label: "Simulating multi-year Parquet backtest with delivery frictions" },
              ].map((item) => (
                <div
                  key={item.idx}
                  className={`flex items-center gap-2.5 p-2.5 rounded-lg ${
                    synthPhase >= item.idx ? "bg-surface-pistachio/70 text-ink font-medium" : "text-ink-muted"
                  }`}
                >
                  <CheckCircle2 className={`w-4 h-4 ${synthPhase >= item.idx ? "text-olive-accent" : "opacity-30"}`} />
                  <span>{item.label}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* STAGE 4: IP-REDACTED PERSONALIZED BLUEPRINT + BACKTEST + REBALANCE + PAYMENT */}
        {stage === "preview" && preview && (
          <div className="mt-10 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <span className="text-xs font-semibold uppercase tracking-[0.08em] text-olive-accent">
                  Blueprint Ready · {preview.blueprint_id}
                </span>
                <h3 className="font-display text-2xl sm:text-3xl font-medium text-ink">
                  {preview.suitability.risk_profile} Mandate · {preview.policy.optimizer} Engine
                </h3>
              </div>
              <button
                type="button"
                onClick={() => {
                  setStage("wizard");
                  setStep(1);
                }}
                className="text-xs font-semibold underline text-ink-muted hover:text-ink cursor-pointer"
              >
                Adjust Answers
              </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Left: Asset/Sector Exposure (IP-Protected) & Rebalance Policy */}
              <div className="lg:col-span-6 space-y-5">
                <div className="rounded-2xl border border-ink/10 bg-surface-white p-6 space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-[0.06em] text-ink-muted">
                      Asset &amp; Sector Exposure
                    </span>
                    <span className="inline-flex items-center gap-1 text-xs text-ink-muted">
                      <Lock className="w-3.5 h-3.5" /> {preview.security_count} securities hidden pre-payment
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-3 pb-4 border-b border-ink/10 tabular-nums">
                    <div>
                      <div className="text-xs text-ink-muted">Equities</div>
                      <div className="text-xl font-semibold text-ink">{preview.allocation.equity_pct}%</div>
                      <div className="text-[11px] text-ink-muted">{formatINR(preview.allocation.equity_inr)}</div>
                    </div>
                    <div>
                      <div className="text-xs text-ink-muted">Sovereign Gold</div>
                      <div className="text-xl font-semibold text-ink">{preview.allocation.gold_pct}%</div>
                      <div className="text-[11px] text-ink-muted">{formatINR(preview.allocation.gold_inr)}</div>
                    </div>
                    <div>
                      <div className="text-xs text-ink-muted">Short Debt</div>
                      <div className="text-xl font-semibold text-ink">{preview.allocation.debt_pct}%</div>
                      <div className="text-[11px] text-ink-muted">{formatINR(preview.allocation.debt_inr)}</div>
                    </div>
                  </div>

                  <div className="space-y-2.5">
                    {preview.sector_breakdown.map((s) => (
                      <div key={s.sector}>
                        <div className="flex justify-between text-xs text-ink mb-1">
                          <span>{s.sector}</span>
                          <span className="font-semibold tabular-nums">{s.weight_pct.toFixed(1)}%</span>
                        </div>
                        <div className="h-2 rounded-full bg-surface-tint overflow-hidden">
                          <div
                            className="h-full bg-forest-deep rounded-full"
                            style={{ width: `${Math.min(100, s.weight_pct)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Rebalancing Rules */}
                <div className="rounded-2xl border border-ink/10 bg-surface-white p-6 space-y-3">
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.06em] text-ink-muted">
                    <RefreshCw className="w-3.5 h-3.5 text-olive-accent" />
                    <span>Your Rebalancing Policy ({preview.policy.policy_id})</span>
                  </div>
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-surface-tint">
                      <div className="text-ink-muted">Rebalance Method</div>
                      <div className="font-semibold text-ink mt-0.5">{preview.policy.rebalance_method}</div>
                    </div>
                    <div className="p-3 rounded-lg bg-surface-tint">
                      <div className="text-ink-muted">Drift Corridor &amp; Cadence</div>
                      <div className="font-semibold text-ink mt-0.5 tabular-nums">
                        ±{preview.policy.drift_corridor_pct}% · Every {preview.policy.rebalance_interval_days}d
                      </div>
                    </div>
                  </div>
                  <p className="text-xs text-ink-muted leading-relaxed">{preview.policy.rationale}</p>
                  <div className="flex items-center gap-1.5 text-[11px] text-olive-accent">
                    <ShieldCheck className="w-3.5 h-3.5" />
                    <span>Strict non-discretionary 2FA · Exact stocks stay hidden until payment</span>
                  </div>
                </div>
              </div>

              {/* Right: Real Historical Backtest + Capital-Specific Checkout */}
              <div className="lg:col-span-6 space-y-5">
                {activeBacktest && (
                  <div className="rounded-2xl border border-ink/10 bg-surface-white p-6 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-[0.06em] text-ink-muted">
                          Custom Portfolio Historical Backtest
                        </div>
                        <div className="text-[11px] text-ink-muted">
                          Local NSE Parquet simulation with Indian delivery costs vs. Nifty 50
                        </div>
                      </div>
                      <div className="flex items-center gap-1 bg-surface-tint p-1 rounded-lg">
                        {Object.keys(preview.backtest?.windows || {}).map((wk) => (
                          <button
                            key={wk}
                            type="button"
                            onClick={() => setBtWindow(wk)}
                            className={`px-2.5 py-1 rounded text-xs font-semibold cursor-pointer ${
                              btWindow === wk ? "bg-forest-deep text-surface-pistachio" : "text-ink-muted"
                            }`}
                          >
                            {wk}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 tabular-nums">
                      <div className="p-2.5 rounded-lg bg-surface-pistachio/60">
                        <div className="text-[11px] text-ink-muted">Portfolio CAGR</div>
                        <div className="text-lg font-semibold text-ink">
                          {activeBacktest.cagr_pct?.toFixed(2) ?? "—"}%
                        </div>
                      </div>
                      <div className="p-2.5 rounded-lg bg-surface-tint">
                        <div className="text-[11px] text-ink-muted">Nifty 50 CAGR</div>
                        <div className="text-lg font-semibold text-ink-muted">
                          {activeBacktest.benchmark_cagr_pct?.toFixed(2) ?? "—"}%
                        </div>
                      </div>
                      <div className="p-2.5 rounded-lg bg-surface-tint">
                        <div className="text-[11px] text-ink-muted">Sharpe</div>
                        <div className="text-lg font-semibold text-ink">
                          {activeBacktest.sharpe_ratio?.toFixed(2) ?? "—"}
                        </div>
                      </div>
                      <div className="p-2.5 rounded-lg bg-surface-tint">
                        <div className="text-[11px] text-ink-muted">Max DD</div>
                        <div className="text-lg font-semibold text-[#9B4D1A]">
                          {activeBacktest.max_drawdown_pct?.toFixed(2) ?? "—"}%
                        </div>
                      </div>
                    </div>

                    {btSvg && (
                      <svg viewBox="0 0 540 136" className="w-full h-[136px] overflow-visible">
                        <path
                          d={btSvg.benchmark}
                          fill="none"
                          stroke="#C58B4B"
                          strokeWidth="1.75"
                          strokeDasharray="4 4"
                        />
                        <path
                          d={btSvg.portfolio}
                          fill="none"
                          stroke="#182418"
                          strokeWidth="2.4"
                          strokeLinecap="round"
                        />
                      </svg>
                    )}
                  </div>
                )}

                <PaymentCheckoutPanel
                  planType="PERSONALIZED"
                  pricing={preview.pricing}
                  blueprintId={preview.blueprint_id}
                  onUnlocked={handleUnlocked}
                />
              </div>
            </div>
          </div>
        )}

        {/* STAGE 5: UNLOCKED BLUEPRINT */}
        {stage === "unlocked" && unlocked && (
          <div className="mt-10 rounded-2xl border border-[#166534]/30 bg-surface-white p-6 sm:p-8 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 text-[#166534] font-semibold">
                <CheckCircle2 className="w-6 h-6" />
                <span>Your 1-of-1 Portfolio Is Unlocked ({Object.keys(unlocked.target_weights).length} securities)</span>
              </div>
              <span className="text-xs font-medium text-ink-muted">
                Blueprint {unlocked.blueprint_id}
              </span>
            </div>

            <div className="divide-y divide-ink/10">
              {unlocked.proposal.proposed_trades.map((t) => (
                <div key={`${t.ticker}-${t.side}`} className="py-3 flex items-center justify-between text-xs sm:text-sm">
                  <div>
                    <span className="font-semibold text-ink">{t.ticker}</span>
                    <span className="ml-2 text-xs text-ink-muted">{t.reason}</span>
                  </div>
                  <div className="text-right tabular-nums">
                    <div className="font-semibold text-ink">
                      {t.side} {t.shares} shares @ {formatINR(t.price)}
                    </div>
                    <div className="text-xs text-ink-muted">{formatINR(t.trade_value)}</div>
                  </div>
                </div>
              ))}
            </div>

            <a
              href="/app"
              className="w-full min-h-[48px] rounded-xl bg-forest-deep text-surface-pistachio text-sm font-semibold flex items-center justify-center gap-2"
            >
              <span>Proceed to /app for KYC, Demat Sync, eSign &amp; 1-Tap Execution</span>
              <ArrowRight className="w-4 h-4" />
            </a>
          </div>
        )}
      </div>
    </section>
  );
}
