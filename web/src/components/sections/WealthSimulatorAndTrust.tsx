"use client";

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { AnimatePresence, motion, MotionConfig } from "motion/react";
import {
  Landmark,
  Layers,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import { SpotlightCard } from "@/components/ui/Primitives";
import {
  calculateTenYearFeeTaxEdge,
  formatINR,
} from "@/data/baskets";
import { fetchPublicBaskets, type PublicBasketSpec } from "@/lib/sikkaApi";
import { Flip, gsap, registerGsap } from "@/lib/gsap";

type StrategyOptionId = "shield" | "core" | "edge" | "personalized";

const STRATEGY_DEFS: { id: StrategyOptionId; name: string; apiKey?: "SHIELD" | "CORE" | "EDGE" }[] = [
  { id: "shield", name: "Shield", apiKey: "SHIELD" },
  { id: "core", name: "Core", apiKey: "CORE" },
  { id: "edge", name: "Edge", apiKey: "EDGE" },
  { id: "personalized", name: "1-of-1" },
];

const DISCIPLINE_PILLARS = [
  {
    icon: Landmark,
    title: "Direct Broker Integration",
    description:
      "Connects to Zerodha, Dhan, Angel One, and Upstox via official OAuth—never holds your money.",
  },
  {
    icon: Layers,
    title: "3 Baskets + 1-of-1 Engine",
    description:
      "Choose disciplined Shield, Core, or Edge baskets or build a 7-question personalized portfolio.",
  },
  {
    icon: SlidersHorizontal,
    title: "Personalized Drift Rebalancing",
    description:
      "Automated alerts tuned to your risk band and the Sec 112A ₹1.25L tax-free LTCG limit.",
  },
  {
    icon: ShieldCheck,
    title: "Explicit 2FA Consent",
    description:
      "Zero pooled funds, zero exit loads, and zero surprise trades—you approve every rebalance with 1 tap.",
  },
];

function useAnimatedNumber(target: number, durationMs = 420): number {
  const [displayValue, setDisplayValue] = useState<number>(target);
  const currentRef = useRef<number>(target);

  useEffect(() => {
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      currentRef.current = target;
      setDisplayValue(target);
      return;
    }

    const startValue = currentRef.current;
    const delta = target - startValue;
    if (Math.abs(delta) < 1) {
      currentRef.current = target;
      setDisplayValue(target);
      return;
    }

    let rafId = 0;
    const startTime = performance.now();

    const tick = (now: number) => {
      const elapsed = now - startTime;
      const progress = Math.min(1, elapsed / durationMs);
      const eased = 1 - Math.pow(1 - progress, 3);
      const next = Math.round(startValue + delta * eased);
      currentRef.current = next;
      setDisplayValue(next);

      if (progress < 1) {
        rafId = requestAnimationFrame(tick);
      } else {
        currentRef.current = target;
        setDisplayValue(target);
      }
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [target, durationMs]);

  return displayValue;
}

export function WealthSimulatorAndTrust() {
  const [strategyId, setStrategyId] = useState<StrategyOptionId>("personalized");
  const [capital, setCapital] = useState<number>(1_500_000);
  const [hoveredYear, setHoveredYear] = useState<number | null>(null);
  const [liveBaskets, setLiveBaskets] = useState<Record<string, PublicBasketSpec>>({});

  useEffect(() => {
    void fetchPublicBaskets(1_500_000)
      .then((res) => {
        const map: Record<string, PublicBasketSpec> = {};
        for (const b of res.baskets || []) {
          map[b.basket] = b;
        }
        setLiveBaskets(map);
      })
      .catch(() => {});
  }, []);

  const strategyOptions = useMemo(() => {
    const coreCagr = liveBaskets["CORE"]?.backtest_windows?.["5Y"]?.cagr_pct;
    const shieldCagr = liveBaskets["SHIELD"]?.backtest_windows?.["5Y"]?.cagr_pct;
    const blendedCagr =
      coreCagr != null && shieldCagr != null
        ? Number(((coreCagr + shieldCagr) / 2).toFixed(1))
        : undefined;
    return STRATEGY_DEFS.map((def) => {
      const liveCagr = def.apiKey
        ? liveBaskets[def.apiKey]?.backtest_windows?.["5Y"]?.cagr_pct
        : blendedCagr;
      const rate = liveCagr ?? 12.0;
      const label =
        liveCagr != null
          ? `${def.name} (${liveCagr.toFixed(1)}% 5Y)`
          : def.name;
      return { id: def.id, label, cagr: rate };
    });
  }, [liveBaskets]);

  const trustSectionRef = useRef<HTMLElement>(null);
  const simPillRef = useRef<HTMLSpanElement>(null);
  const simFlipStateRef = useRef<Flip.FlipState | null>(null);

  const selectStrategyWithFlip = (nextId: StrategyOptionId) => {
    if (nextId === strategyId) return;
    registerGsap();
    if (
      simPillRef.current &&
      typeof window !== "undefined" &&
      !window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      simFlipStateRef.current = Flip.getState(simPillRef.current);
    }
    setStrategyId(nextId);
  };

  useLayoutEffect(() => {
    const state = simFlipStateRef.current;
    if (!state || !simPillRef.current) return;
    simFlipStateRef.current = null;
    Flip.from(state, {
      targets: simPillRef.current,
      duration: 0.35,
      ease: "power3.out",
      scale: true,
    });
  }, [strategyId]);

  const activeStrategy =
    strategyOptions.find((s) => s.id === strategyId) ?? strategyOptions[3];

  useGSAP(
    () => {
      registerGsap();
      if (!trustSectionRef.current) return;

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;
      if (prefersReducedMotion) return;

      const cards = trustSectionRef.current.querySelectorAll(
        "[data-trust-card]"
      );
      if (!cards.length) return;

      gsap.from(cards, {
        y: 26,
        opacity: 0,
        duration: 0.75,
        stagger: 0.08,
        ease: "power3.out",
        clearProps: "transform,opacity",
        scrollTrigger: {
          trigger: trustSectionRef.current,
          start: "top 82%",
          once: true,
        },
      });
    },
    { scope: trustSectionRef }
  );

  const yearlyBars = useMemo(() => {
    const rate = activeStrategy.cagr / 100;
    const years = Array.from({ length: 15 }, (_, idx) => {
      const year = idx + 1;
      const total = Math.round(capital * Math.pow(1 + rate, year));
      const earned = Math.max(0, total - capital);
      return {
        year,
        invested: capital,
        earned,
        total,
      };
    });
    const maxTotal = years[years.length - 1]?.total ?? capital;
    return { years, maxTotal: Math.max(1, maxTotal) };
  }, [capital, activeStrategy.cagr]);

  const tenYearBar =
    yearlyBars.years[9] ?? yearlyBars.years[yearlyBars.years.length - 1];

  const animatedProjectedTotal = useAnimatedNumber(tenYearBar.total);

  const feeTaxEdge = useMemo(
    () => calculateTenYearFeeTaxEdge(capital, activeStrategy.cagr),
    [capital, activeStrategy.cagr]
  );

  const sliderPct = ((capital - 200_000) / (10_000_000 - 200_000)) * 100;
  const activeHoverBar =
    hoveredYear !== null
      ? yearlyBars.years.find((b) => b.year === hoveredYear) ?? null
      : null;

  return (
    <MotionConfig reducedMotion="user">
      <div className="bg-[#FFFFFF] text-[#182418] overflow-x-clip">
        {/* Section 5: Interactive Stacked Bar Wealth Simulator */}
        <section
          id="simulator"
          className="max-w-5xl mx-auto px-6 py-20 overflow-x-clip"
        >
          <SpotlightCard
            spotlightColor="rgba(223, 242, 100, 0.16)"
            className="!bg-[#F7F7F2] !rounded-[32px] p-8 md:p-12 !border-[#182418]/[0.06]"
          >
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-end">
              {/* Left Column: Projected Value + Controls */}
              <div className="lg:col-span-5">
                <p className="text-sm font-medium text-[#526052]">
                  Simulate your wealth
                </p>

                <div className="font-sans text-5xl md:text-6xl font-normal tracking-[-0.03em] text-[#16A34A] tabular-nums mt-2">
                  {formatINR(animatedProjectedTotal)}
                </div>

                <p className="text-xs text-[#6B756B] mt-2 tabular-nums">
                  {formatINR(capital)} invested · 10 years · +
                  {formatINR(tenYearBar.earned)} compounded
                </p>

                {/* Strategy / Personalized Pill Switcher */}
                <div
                  role="tablist"
                  aria-label="Simulation strategy"
                  className="mt-6 flex flex-wrap gap-1.5"
                >
                  {strategyOptions.map((option) => {
                    const isActive = strategyId === option.id;
                    return (
                      <button
                        key={option.id}
                        type="button"
                        role="tab"
                        aria-selected={isActive}
                        onClick={() => selectStrategyWithFlip(option.id)}
                        className={`relative px-3.5 min-h-[44px] py-2.5 rounded-full text-xs font-medium transition-colors duration-200 active:scale-[0.98] cursor-pointer tabular-nums inline-flex items-center justify-center ${
                          isActive
                            ? "text-white"
                            : "bg-white/75 text-[#526052] hover:text-[#182418] border border-[#182418]/[0.08]"
                        }`}
                      >
                        {isActive && (
                          <span
                            ref={simPillRef}
                            data-flip-id="sim-strategy-pill"
                            aria-hidden="true"
                            className="absolute inset-0 rounded-full bg-[#182418] shadow-sm"
                          />
                        )}
                        <span className="relative z-10 whitespace-nowrap">
                          {option.label}
                        </span>
                      </button>
                    );
                  })}
                </div>

                {/* Sleek Range Slider Box */}
                <div className="mt-4 bg-[#EAECE5] rounded-2xl p-4">
                  <div className="flex items-baseline justify-between gap-3 mb-2.5">
                    <label
                      htmlFor="goldsand-capital-slider"
                      className="text-xs font-medium text-[#526052]"
                    >
                      Initial portfolio
                    </label>
                    <span className="font-sans text-base font-medium text-[#182418] tabular-nums">
                      {formatINR(capital)}
                    </span>
                  </div>

                  <div className="py-4">
                    <input
                      id="goldsand-capital-slider"
                      type="range"
                      min={200_000}
                      max={10_000_000}
                      step={100_000}
                      value={capital}
                      onChange={(e) => setCapital(Number(e.target.value))}
                      style={{
                        background: `linear-gradient(to right, #16A34A 0%, #16A34A ${sliderPct}%, #D4DAD2 ${sliderPct}%, #D4DAD2 100%)`,
                      }}
                      className="w-full h-2 rounded-full appearance-none cursor-pointer accent-[#16A34A] touch-pan-y"
                    />
                  </div>

                  <p className="mt-2.5 text-[11px] font-medium text-[#526052] tabular-nums">
                    Est. Sec 112A + TER savings:{" "}
                    <span className="text-[#182418] font-semibold">
                      {feeTaxEdge.formattedTotalTenYearSavings}
                    </span>{" "}
                    over 10 yrs
                  </p>
                </div>
              </div>

              {/* Right Column: 15-Year Stacked Bar Chart with Spring Bars & Hover Popover */}
              <div className="lg:col-span-7">
                <div
                  className="h-[280px] relative flex items-end gap-1.5 pt-10"
                  onMouseLeave={() => setHoveredYear(null)}
                >
                  {/* Floating Hover Popover */}
                  <AnimatePresence>
                    {activeHoverBar && (
                      <motion.div
                        key="sim-popover"
                        initial={{ opacity: 0, scale: 0.94, y: 4 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.94, y: 4 }}
                        transition={{
                          type: "spring",
                          stiffness: 340,
                          damping: 26,
                        }}
                        className="pointer-events-none absolute top-0 z-20 -translate-x-1/2 rounded-2xl bg-white border border-[#182418]/[0.08] px-3.5 py-2.5 shadow-[0_12px_32px_rgba(24,36,24,0.12)] min-w-[168px]"
                        style={{
                          left: `${Math.min(
                            84,
                            Math.max(16, ((activeHoverBar.year - 0.5) / 15) * 100)
                          )}%`,
                        }}
                      >
                        <div className="flex items-center justify-between gap-3 text-[11px] font-medium text-[#6B756B]">
                          <span>Year {activeHoverBar.year}</span>
                          <span className="font-semibold text-[#182418] tabular-nums">
                            {formatINR(activeHoverBar.total)}
                          </span>
                        </div>
                        <div className="mt-1.5 space-y-1 text-[11px] tabular-nums">
                          <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 text-[#526052]">
                              <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                              Earned
                            </span>
                            <span className="font-medium text-[#182418]">
                              {formatINR(activeHoverBar.earned)}
                            </span>
                          </div>
                          <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 text-[#526052]">
                              <span className="h-2 w-2 rounded-full bg-[#C68B4B]" />
                              Invested
                            </span>
                            <span className="font-medium text-[#182418]">
                              {formatINR(activeHoverBar.invested)}
                            </span>
                          </div>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>

                  {yearlyBars.years.map((bar) => {
                    const totalPct = Math.max(
                      8,
                      (bar.total / yearlyBars.maxTotal) * 100
                    );
                    const investedShare = (bar.invested / bar.total) * 100;
                    const earnedShare = Math.max(0, 100 - investedShare);
                    const isDimmed =
                      hoveredYear !== null && hoveredYear !== bar.year;

                    return (
                      <button
                        key={bar.year}
                        type="button"
                        aria-label={`Year ${bar.year}: Total ${formatINR(bar.total)}`}
                        onMouseEnter={() => setHoveredYear(bar.year)}
                        onFocus={() => setHoveredYear(bar.year)}
                        onClick={() => setHoveredYear(bar.year)}
                        className={`group flex-1 h-full flex flex-col justify-end items-stretch cursor-pointer transition-opacity duration-200 focus:outline-none ${
                          isDimmed ? "opacity-30" : "opacity-100"
                        }`}
                      >
                        <motion.div
                          initial={false}
                          animate={{ height: `${totalPct}%` }}
                          transition={{
                            type: "spring",
                            stiffness: 280,
                            damping: 28,
                          }}
                          className="w-full flex flex-col justify-end overflow-hidden rounded-t-md"
                        >
                          <motion.div
                            initial={false}
                            animate={{ height: `${earnedShare}%` }}
                            transition={{
                              type: "spring",
                              stiffness: 280,
                              damping: 28,
                            }}
                            className="w-full bg-[#16A34A]"
                          />
                          <motion.div
                            initial={false}
                            animate={{ height: `${investedShare}%` }}
                            transition={{
                              type: "spring",
                              stiffness: 280,
                              damping: 28,
                            }}
                            className="w-full bg-[#C68B4B]"
                          />
                        </motion.div>
                      </button>
                    );
                  })}
                </div>

                <div className="mt-2.5 flex items-center justify-between text-[11px] font-medium text-[#6B756B] tabular-nums">
                  <span>Year 1</span>
                  <div className="flex items-center gap-4">
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2 w-2 rounded-full bg-[#C68B4B]" />
                      Invested principal
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                      Compounded growth
                    </span>
                  </div>
                  <span>Year 15</span>
                </div>
              </div>
            </div>
          </SpotlightCard>
        </section>

        {/* Section 6: "Designed with discipline in mind." 2x2 Trust Grid */}
        <section ref={trustSectionRef} className="max-w-5xl mx-auto px-6 py-28">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12">
            <div className="lg:col-span-4">
              <h2 className="font-display text-3xl md:text-4xl font-medium tracking-[-0.03em] leading-[1.08] text-[#182418]">
                Designed with discipline in mind.
              </h2>
              <p className="mt-4 text-sm sm:text-base text-[#6B756B] leading-relaxed">
                Built on direct Demat rails, transparent rules, and client-first
                custody.
              </p>
            </div>

            <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 gap-x-10 gap-y-10">
              {DISCIPLINE_PILLARS.map((item) => {
                const Icon = item.icon;
                return (
                  <div key={item.title} data-trust-card>
                    <Icon
                      className="h-5 w-5 text-[#182418]"
                      strokeWidth={1.5}
                    />
                    <h3 className="mt-4 font-sans text-lg font-medium text-[#182418]">
                      {item.title}
                    </h3>
                    <p className="mt-1.5 text-sm text-[#6B756B] leading-relaxed">
                      {item.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      </div>
    </MotionConfig>
  );
}

export default WealthSimulatorAndTrust;
