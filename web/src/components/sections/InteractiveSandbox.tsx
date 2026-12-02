"use client";

import { useLayoutEffect, useMemo, useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { ArrowRight, Check, ShieldCheck, SlidersHorizontal } from "lucide-react";
import {
  BASKETS,
  calculatePersonalizedPortfolio,
  calculateTenYearFeeTaxEdge,
  formatINR,
  type BasketId,
  type RiskComfortOption,
  type TimeframeKey,
  type TimeframePerformance,
  type TimeHorizonOption,
} from "@/data/baskets";
import { Flip, gsap, registerGsap, SplitText } from "@/lib/gsap";

type SandboxTabId = "personalized" | BasketId;

interface SandboxTab {
  id: SandboxTabId;
  label: string;
}

const SANDBOX_TABS: SandboxTab[] = [
  { id: "personalized", label: "Personalized Maker (USP)" },
  { id: "shield", label: "Sikka SHIELD" },
  { id: "core", label: "Sikka CORE" },
  { id: "edge", label: "Sikka EDGE" },
];

const HORIZON_OPTIONS: { value: TimeHorizonOption; label: string }[] = [
  { value: "3-5", label: "3–5 Yrs" },
  { value: "5-10", label: "5–10 Yrs" },
  { value: "10+", label: "10+ Yrs" },
];

const RISK_OPTIONS: { value: RiskComfortOption; label: string }[] = [
  { value: "conservative", label: "Conservative" },
  { value: "balanced", label: "Balanced" },
  { value: "growth", label: "Growth" },
];

const SLEEVE_BAR_COLORS: Record<"equities" | "gold" | "debt", string> = {
  equities: "bg-[#182418]",
  gold: "bg-[#DFF264]",
  debt: "bg-[#526052]",
};

const TIMEFRAME_OPTIONS: TimeframeKey[] = ["1Y", "3Y", "5Y", "ALL"];

function buildLinePath(points: { x: number; y: number }[]): string {
  if (points.length === 0) return "";
  return points
    .map((pt, idx) => `${idx === 0 ? "M" : "L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`)
    .join(" ");
}

function buildAreaPath(
  points: { x: number; y: number }[],
  baselineY: number
): string {
  if (points.length === 0) return "";
  const line = buildLinePath(points);
  const last = points[points.length - 1];
  const first = points[0];
  return `${line} L${last.x.toFixed(1)},${baselineY.toFixed(1)} L${first.x.toFixed(1)},${baselineY.toFixed(1)} Z`;
}

function ArrowReveal() {
  return (
    <span
      aria-hidden="true"
      className="relative inline-flex h-4 w-4 items-center justify-center overflow-hidden"
    >
      <ArrowRight className="h-3.5 w-3.5 transition-transform duration-300 ease-out group-hover:translate-x-full" />
      <ArrowRight className="absolute h-3.5 w-3.5 -translate-x-full transition-transform duration-300 ease-out group-hover:translate-x-0" />
    </span>
  );
}

interface BacktestPerformanceCardProps {
  basketId: BasketId;
  basketName: string;
  performanceByTimeframe: Record<TimeframeKey, TimeframePerformance>;
  timeframe: TimeframeKey;
  onTimeframeChange: (tf: TimeframeKey) => void;
}

function BacktestPerformanceCard({
  basketId,
  basketName,
  performanceByTimeframe,
  timeframe,
  onTimeframeChange,
}: BacktestPerformanceCardProps) {
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  const perf = performanceByTimeframe[timeframe];

  const chart = useMemo(() => {
    const width = 680;
    const height = 200;
    const padLeft = 12;
    const padRight = 12;
    const padTop = 16;
    const padBottom = 18;
    const innerWidth = width - padLeft - padRight;
    const innerHeight = height - padTop - padBottom;

    const allVals = [...perf.basketSeries, ...perf.benchmarkSeries];
    const rawMin = Math.min(...allVals);
    const rawMax = Math.max(...allVals);
    const span = Math.max(1, rawMax - rawMin);
    const minVal = rawMin - span * 0.1;
    const maxVal = rawMax + span * 0.1;
    const range = Math.max(1, maxVal - minVal);

    const count = perf.basketSeries.length;
    const toX = (idx: number) =>
      count <= 1 ? padLeft : padLeft + (idx / (count - 1)) * innerWidth;
    const toY = (val: number) =>
      padTop + ((maxVal - val) / range) * innerHeight;

    const basketPts = perf.basketSeries.map((val, idx) => ({
      x: toX(idx),
      y: toY(val),
    }));
    const benchmarkPts = perf.benchmarkSeries.map((val, idx) => ({
      x: toX(idx),
      y: toY(val),
    }));

    return {
      width,
      height,
      padLeft,
      padRight,
      padTop,
      baselineY: height - padBottom,
      basketPts,
      benchmarkPts,
      basketLine: buildLinePath(basketPts),
      basketArea: buildAreaPath(basketPts, height - padBottom),
      benchmarkLine: buildLinePath(benchmarkPts),
    };
  }, [perf]);

  const activeIdx =
    hoveredIndex !== null && hoveredIndex < perf.labels.length
      ? hoveredIndex
      : perf.labels.length - 1;

  const activeLabel = perf.labels[activeIdx] ?? "";
  const activeBasketVal = perf.basketSeries[activeIdx] ?? 100;
  const activeBenchmarkVal = perf.benchmarkSeries[activeIdx] ?? 100;
  const activeBasketPt = chart.basketPts[activeIdx];
  const activeBenchmarkPt = chart.benchmarkPts[activeIdx];
  const gradientId = `sikka-backtest-fill-${basketId}`;

  const handlePointerMove = (clientX: number, rect: DOMRect) => {
    const count = perf.labels.length;
    if (count <= 1 || rect.width <= 0) return;
    const ratio = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
    const idx = Math.round(ratio * (count - 1));
    setHoveredIndex(idx);
  };

  const midIdx = Math.floor((perf.labels.length - 1) / 2);

  return (
    <div className="mt-8 rounded-xl bg-white border border-[#182418]/10 p-5 sm:p-6">
      {/* Top Row: Title + Timeframe Pills */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-[#182418]/10">
        <div>
          <div className="text-xs font-medium text-[#526052]">
            Backtest &amp; Previous Performance (Indexed to 100)
          </div>
          <div className="mt-0.5 font-display text-lg sm:text-xl font-medium text-[#182418]">
            {basketName} vs Nifty 50 TRI
          </div>
        </div>

        <div
          role="group"
          aria-label="Backtest timeframe"
          className="inline-flex items-center gap-1 rounded-full bg-[#F7F7F2] p-1 border border-[#182418]/10"
        >
          {TIMEFRAME_OPTIONS.map((tf) => {
            const isSelected = timeframe === tf;
            return (
              <button
                key={tf}
                type="button"
                aria-pressed={isSelected}
                onClick={() => {
                  setHoveredIndex(null);
                  onTimeframeChange(tf);
                }}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold transition-all active:scale-[0.98] cursor-pointer tabular-nums ${
                  isSelected
                    ? "bg-[#182418] text-[#DFF264] shadow-sm"
                    : "text-[#526052] hover:text-[#182418]"
                }`}
              >
                {tf}
              </button>
            );
          })}
        </div>
      </div>

      {/* Summary Metrics Grid */}
      <div className="mt-4 grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="rounded-lg bg-[#F7F7F2] border border-[#182418]/10 px-3.5 py-2.5">
          <div className="text-[11px] font-medium text-[#526052]">
            Basket CAGR
          </div>
          <div className="mt-0.5 font-sans text-sm sm:text-base font-semibold text-[#182418] tabular-nums">
            {perf.cagr}
          </div>
        </div>
        <div className="rounded-lg bg-[#F7F7F2] border border-[#182418]/10 px-3.5 py-2.5">
          <div className="text-[11px] font-medium text-[#526052]">
            Nifty 50 TRI
          </div>
          <div className="mt-0.5 font-sans text-sm sm:text-base font-semibold text-[#526052] tabular-nums">
            {perf.benchmarkCagr}
          </div>
        </div>
        <div className="rounded-lg bg-[#DFF264]/45 border border-[#182418]/10 px-3.5 py-2.5">
          <div className="text-[11px] font-medium text-[#182418]">Alpha</div>
          <div className="mt-0.5 font-sans text-sm sm:text-base font-semibold text-[#182418] tabular-nums">
            {perf.alpha}
          </div>
        </div>
        <div className="rounded-lg bg-[#F7F7F2] border border-[#182418]/10 px-3.5 py-2.5">
          <div className="text-[11px] font-medium text-[#526052]">
            Max Drawdown
          </div>
          <div className="mt-0.5 font-sans text-sm sm:text-base font-semibold text-[#182418] tabular-nums">
            {perf.maxDrawdown}
          </div>
        </div>
        <div className="col-span-2 sm:col-span-1 rounded-lg bg-[#F7F7F2] border border-[#182418]/10 px-3.5 py-2.5">
          <div className="text-[11px] font-medium text-[#526052]">Sharpe</div>
          <div className="mt-0.5 font-sans text-sm sm:text-base font-semibold text-[#182418] tabular-nums">
            {perf.sharpe}
          </div>
        </div>
      </div>

      {/* Live Point Readout & Legend */}
      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-4 text-[#526052]">
          <span className="inline-flex items-center gap-2 font-medium text-[#182418]">
            <span className="h-0.5 w-4 rounded-full bg-[#182418]" />
            <span>{basketName}</span>
          </span>
          <span className="inline-flex items-center gap-2">
            <span className="h-0.5 w-4 border-t-2 border-dashed border-[#526052]" />
            <span>Nifty 50 TRI</span>
          </span>
        </div>

        <div className="rounded-full bg-[#F7F7F2] border border-[#182418]/10 px-3 py-1 font-sans text-xs font-medium text-[#182418] tabular-nums">
          <span>{activeLabel}: </span>
          <span className="font-semibold">{activeBasketVal.toFixed(1)}</span>
          <span className="text-[#526052]"> vs {activeBenchmarkVal.toFixed(1)}</span>
        </div>
      </div>

      {/* Responsive SVG Area / Line Chart */}
      <div className="mt-3">
        <svg
          viewBox={`0 0 ${chart.width} ${chart.height}`}
          className="w-full h-48 sm:h-52 overflow-visible touch-pan-y select-none"
          role="img"
          aria-label={`${basketName} backtest performance chart for ${timeframe}`}
          onMouseMove={(e) =>
            handlePointerMove(e.clientX, e.currentTarget.getBoundingClientRect())
          }
          onMouseLeave={() => setHoveredIndex(null)}
          onTouchMove={(e) => {
            if (e.touches[0]) {
              handlePointerMove(
                e.touches[0].clientX,
                e.currentTarget.getBoundingClientRect()
              );
            }
          }}
          onTouchEnd={() => setHoveredIndex(null)}
        >
          <defs>
            <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#DFF264" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#DFF264" stopOpacity="0.02" />
            </linearGradient>
          </defs>

          {[0.25, 0.5, 0.75].map((ratio) => {
            const y =
              chart.padTop + (chart.baselineY - chart.padTop) * ratio;
            return (
              <line
                key={ratio}
                x1={chart.padLeft}
                x2={chart.width - chart.padRight}
                y1={y}
                y2={y}
                stroke="#182418"
                strokeOpacity="0.08"
                strokeWidth="1"
              />
            );
          })}

          <path d={chart.basketArea} fill={`url(#${gradientId})`} />

          <path
            d={chart.benchmarkLine}
            fill="none"
            stroke="#526052"
            strokeWidth="1.75"
            strokeDasharray="5 4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          <path
            d={chart.basketLine}
            fill="none"
            stroke="#182418"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {activeBasketPt && activeBenchmarkPt && (
            <g>
              <line
                x1={activeBasketPt.x}
                x2={activeBasketPt.x}
                y1={chart.padTop}
                y2={chart.baselineY}
                stroke="#182418"
                strokeOpacity="0.2"
                strokeWidth="1"
              />
              <circle
                cx={activeBenchmarkPt.x}
                cy={activeBenchmarkPt.y}
                r="4"
                fill="#FFFFFF"
                stroke="#526052"
                strokeWidth="2"
              />
              <circle
                cx={activeBasketPt.x}
                cy={activeBasketPt.y}
                r="5"
                fill="#DFF264"
                stroke="#182418"
                strokeWidth="2"
              />
            </g>
          )}
        </svg>

        <div className="mt-1 flex items-center justify-between text-[11px] font-medium text-[#526052] tabular-nums px-1">
          <span>{perf.labels[0]}</span>
          <span>{perf.labels[midIdx]}</span>
          <span>{perf.labels[perf.labels.length - 1]}</span>
        </div>
      </div>
    </div>
  );
}

export function InteractiveSandbox() {
  const [activeTab, setActiveTab] = useState<SandboxTabId>("personalized");
  const [timeframe, setTimeframe] = useState<TimeframeKey>("3Y");
  const [horizon, setHorizon] = useState<TimeHorizonOption>("5-10");
  const [risk, setRisk] = useState<RiskComfortOption>("balanced");
  const [capital, setCapital] = useState<number>(1_500_000);

  const sectionRef = useRef<HTMLElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const switcherRef = useRef<HTMLDivElement>(null);
  const flipStateRef = useRef<Flip.FlipState | null>(null);

  useGSAP(
    () => {
      registerGsap();
      if (!headingRef.current) return;

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;
      if (prefersReducedMotion) return;

      let split: SplitText | null = null;
      let cancelled = false;

      const runSplit = () => {
        if (cancelled || !headingRef.current) return;
        split = SplitText.create(headingRef.current, {
          type: "lines",
          mask: "lines",
        });

        gsap.from(split.lines, {
          yPercent: 105,
          duration: 0.8,
          stagger: 0.08,
          ease: "power4.out",
          clearProps: "transform",
          scrollTrigger: {
            trigger: headingRef.current,
            start: "top 85%",
            once: true,
          },
        });
      };

      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(runSplit);
      } else {
        runSplit();
      }

      return () => {
        cancelled = true;
        split?.revert();
      };
    },
    { scope: sectionRef }
  );

  useLayoutEffect(() => {
    if (!flipStateRef.current) return;
    const state = flipStateRef.current;
    flipStateRef.current = null;

    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }

    const nextPill = switcherRef.current?.querySelector(
      '[data-flip-id="sandbox-active-pill"]'
    );
    if (!nextPill) return;

    Flip.from(state, {
      targets: nextPill,
      duration: 0.42,
      ease: "power3.out",
    });
  }, [activeTab]);

  const handleTabSelect = (nextTab: SandboxTabId) => {
    if (nextTab === activeTab) return;
    registerGsap();
    const currentPill = switcherRef.current?.querySelector(
      '[data-flip-id="sandbox-active-pill"]'
    );
    if (currentPill) {
      flipStateRef.current = Flip.getState(currentPill);
    }
    setActiveTab(nextTab);
  };

  const personalizedResult = useMemo(
    () =>
      calculatePersonalizedPortfolio({
        horizon,
        risk,
        capital,
      }),
    [horizon, risk, capital]
  );

  const feeTaxEdge = useMemo(
    () =>
      calculateTenYearFeeTaxEdge(capital, personalizedResult.estimatedCagr),
    [capital, personalizedResult.estimatedCagr]
  );

  const selectedBasket = activeTab !== "personalized" ? BASKETS[activeTab] : null;
  const sliderPct = ((capital - 500_000) / (10_000_000 - 500_000)) * 100;

  return (
    <section
      ref={sectionRef}
      id="studio"
      className="bg-white text-[#182418] py-28 border-t border-[#182418]/10 overflow-x-clip"
    >
      <div className="max-w-[1240px] mx-auto px-6">
        {/* Section Header */}
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full bg-[#F7F7F2] border border-[#182418]/10 px-3.5 py-1.5 text-xs font-medium text-[#182418]">
            <SlidersHorizontal className="h-3.5 w-3.5 text-[#0D9468]" />
            <span>Interactive Portfolio Studio</span>
          </div>

          <h2
            ref={headingRef}
            className="mt-5 font-display text-[clamp(2rem,4vw,3.25rem)] font-medium tracking-[-0.04em] leading-[1.02] text-[#182418]"
          >
            Build a 1-of-1 Demat portfolio, or inspect the 3 curated baskets.
          </h2>

          <p className="mt-4 font-sans text-base sm:text-lg text-[#526052] leading-relaxed max-w-2xl">
            Every sleeve executes in whole shares inside your own CDSL or NSDL
            Demat account—with transparent drift rules, Sec 112A tax-lot
            awareness, and zero exit loads.
          </p>
        </div>

        {/* GSAP Flip Gliding Switcher */}
        <div className="mt-10">
          <div
            ref={switcherRef}
            role="tablist"
            aria-label="Portfolio strategy selector"
            className="inline-flex flex-wrap items-center gap-1.5 rounded-2xl sm:rounded-full bg-[#F7F7F2] p-1.5 border border-[#182418]/10 max-w-full"
          >
            {SANDBOX_TABS.map((tab) => {
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  onClick={() => handleTabSelect(tab.id)}
                  className={`relative px-4 sm:px-5 py-2.5 rounded-xl sm:rounded-full text-sm font-medium transition-colors duration-200 active:scale-[0.98] cursor-pointer ${
                    isActive
                      ? "text-white"
                      : "text-[#526052] hover:text-[#182418]"
                  }`}
                >
                  {isActive && (
                    <span
                      data-flip-id="sandbox-active-pill"
                      aria-hidden="true"
                      className="absolute inset-0 rounded-xl sm:rounded-full bg-[#182418] shadow-sm"
                    />
                  )}
                  <span className="relative z-10 inline-flex items-center gap-2 whitespace-nowrap">
                    {isActive && (
                      <span
                        aria-hidden="true"
                        className="h-1.5 w-1.5 rounded-full bg-[#DFF264]"
                      />
                    )}
                    <span>{tab.label}</span>
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Content Stage */}
        <div className="mt-8 bg-[#F7F7F2] rounded-2xl p-6 sm:p-8 border border-[#182418]/10">
          {selectedBasket ? (
            <>
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
                {/* Left Column: Basket Overview & Asset Allocation Bars */}
                <div className="lg:col-span-7 flex flex-col justify-between gap-6">
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <span className="inline-flex items-center rounded-full bg-[#DFF264] px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[#182418]">
                          {selectedBasket.subtitle}
                        </span>
                        <h3 className="mt-2 font-display text-2xl sm:text-3xl font-medium tracking-[-0.03em] text-[#182418]">
                          {selectedBasket.name}
                        </h3>
                      </div>

                      <div className="rounded-full bg-white border border-[#182418]/10 px-4 py-2 text-sm font-semibold text-[#182418] tabular-nums">
                        {selectedBasket.targetCagrLabel}
                      </div>
                    </div>

                    <p className="mt-3 font-sans text-sm sm:text-base text-[#526052] leading-relaxed max-w-xl">
                      {selectedBasket.description}
                    </p>
                  </div>

                  {/* Exact Asset Allocation Bars */}
                  <div className="rounded-xl bg-white border border-[#182418]/10 p-5 sm:p-6">
                    <div className="flex items-center justify-between text-xs font-medium text-[#526052] pb-4 border-b border-[#182418]/10">
                      <span>Exact Asset Allocation</span>
                      <span className="tabular-nums">100% Direct Demat</span>
                    </div>

                    <div className="mt-5 space-y-4">
                      {selectedBasket.allocations.map((sleeve) => (
                        <div key={sleeve.label}>
                          <div className="flex items-baseline justify-between gap-4 text-sm">
                            <div className="flex flex-wrap items-baseline gap-2">
                              <span className="font-medium text-[#182418]">
                                {sleeve.label}
                              </span>
                              <span className="text-xs text-[#526052]">
                                {sleeve.instrumentHint}
                              </span>
                            </div>
                            <span className="font-sans font-semibold text-[#182418] tabular-nums">
                              {sleeve.percentage}%
                            </span>
                          </div>
                          <div className="mt-2 h-2 w-full rounded-full bg-[#F7F7F2] overflow-hidden">
                            <div
                              className={`h-full rounded-full transition-all duration-500 ease-out ${
                                SLEEVE_BAR_COLORS[sleeve.category]
                              }`}
                              style={{ width: `${sleeve.percentage}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Rebalance & Guardrail Rules */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="rounded-xl bg-white border border-[#182418]/10 p-4">
                      <div className="text-xs font-medium text-[#526052]">
                        Rebalance Trigger Rule
                      </div>
                      <div className="mt-1.5 font-sans text-sm font-semibold text-[#182418] tabular-nums">
                        {selectedBasket.rebalanceRule}
                      </div>
                      <div className="mt-1 text-xs text-[#526052]">
                        {selectedBasket.rebalanceCadence}
                      </div>
                    </div>

                    <div className="rounded-xl bg-white border border-[#182418]/10 p-4">
                      <div className="text-xs font-medium text-[#526052]">
                        Historical Drawdown Guardrail
                      </div>
                      <div className="mt-1.5 font-sans text-sm font-semibold text-[#182418] tabular-nums">
                        {selectedBasket.drawdownGuardrail}
                      </div>
                      <div className="mt-1 text-xs text-[#526052]">
                        Rules-based downside protection
                      </div>
                    </div>
                  </div>
                </div>

                {/* Right Column: Sample Whole-Share Demat Execution Ticket */}
                <div className="lg:col-span-5 rounded-xl bg-white border border-[#182418]/10 p-5 sm:p-6 flex flex-col justify-between h-full">
                  <div>
                    <div className="flex items-center justify-between gap-2 pb-4 border-b border-[#182418]/10">
                      <div>
                        <div className="text-xs font-medium text-[#526052]">
                          Sample Demat Execution Ticket
                        </div>
                        <div className="mt-0.5 text-sm font-semibold text-[#182418]">
                          {selectedBasket.executionMode}
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1 rounded-full bg-[#DFF264]/50 border border-[#182418]/10 px-2.5 py-1 text-xs font-medium text-[#182418]">
                        <ShieldCheck className="h-3.5 w-3.5 text-[#0D9468]" />
                        2FA Consent
                      </span>
                    </div>

                    <div className="mt-4 divide-y divide-[#182418]/10">
                      {selectedBasket.sampleOrders.map((order) => (
                        <div
                          key={order.symbol}
                          className="py-3.5 flex items-center justify-between gap-4"
                        >
                          <div>
                            <div className="font-sans text-sm font-semibold text-[#182418] tracking-[-0.01em]">
                              {order.symbol}
                            </div>
                            <div className="text-xs text-[#526052]">
                              {order.segment} · {order.executionNote}
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="font-sans text-sm font-semibold text-[#182418] tabular-nums">
                              {order.weightPct}%
                            </div>
                            <div className="text-xs text-[#0D9468] font-semibold">
                              BUY
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="mt-6 pt-4 border-t border-[#182418]/10 flex flex-wrap items-center justify-between gap-3">
                    <div className="text-xs text-[#526052]">
                      Held directly in your CDSL / NSDL Demat
                    </div>
                    <a
                      href="#advantage"
                      className="group inline-flex items-center gap-2 rounded-full bg-[#182418] text-[#DFF264] px-4 py-2 text-xs font-semibold transition-all hover:bg-[#223222] active:scale-[0.98] shrink-0"
                    >
                      <span>Custody Guarantee</span>
                      <ArrowReveal />
                    </a>
                  </div>
                </div>
              </div>

              <BacktestPerformanceCard
                basketId={selectedBasket.id}
                basketName={selectedBasket.name}
                performanceByTimeframe={selectedBasket.performanceByTimeframe}
                timeframe={timeframe}
                onTimeframeChange={setTimeframe}
              />
            </>
          ) : (
            /* Personalized Maker (USP) Default View */
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
              {/* Left Column: Capital Slider + Horizon + Risk Comfort */}
              <div className="lg:col-span-5 space-y-5">
                <div>
                  <span className="inline-flex items-center rounded-full bg-[#DFF264] px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[#182418]">
                    1-of-1 Portfolio Engine
                  </span>
                  <h3 className="mt-2 font-display text-2xl sm:text-3xl font-medium tracking-[-0.03em] text-[#182418]">
                    Personalized Maker
                  </h3>
                  <p className="mt-2 font-sans text-sm text-[#526052] leading-relaxed">
                    Dial in your capital, horizon, and risk comfort to preview
                    your custom Demat sleeve mix and 10-year fee &amp; Sec 112A
                    tax edge.
                  </p>
                </div>

                {/* Control 1: Starting Capital Slider */}
                <div className="rounded-xl bg-white border border-[#182418]/10 p-4 sm:p-5">
                  <div className="flex items-baseline justify-between gap-3 mb-3">
                    <label
                      htmlFor="studio-capital-slider"
                      className="text-xs font-medium text-[#526052]"
                    >
                      1. Starting Capital
                    </label>
                    <span className="font-display text-lg font-medium text-[#182418] tabular-nums">
                      {formatINR(capital)}
                    </span>
                  </div>
                  <input
                    id="studio-capital-slider"
                    type="range"
                    min={500_000}
                    max={10_000_000}
                    step={100_000}
                    value={capital}
                    onChange={(e) => setCapital(Number(e.target.value))}
                    style={{
                      background: `linear-gradient(to right, #182418 0%, #182418 ${sliderPct}%, #E5E7E0 ${sliderPct}%, #E5E7E0 100%)`,
                    }}
                    className="w-full h-2 rounded-full appearance-none cursor-pointer accent-[#182418]"
                  />
                  <div className="mt-2 flex items-center justify-between text-[11px] font-medium text-[#526052] tabular-nums">
                    <span>₹5,00,000</span>
                    <span>₹50,00,000</span>
                    <span>₹1,00,00,000</span>
                  </div>
                </div>

                {/* Control 2: Time Horizon */}
                <div className="rounded-xl bg-white border border-[#182418]/10 p-4 sm:p-5">
                  <div className="text-xs font-medium text-[#526052] mb-3">
                    2. Time Horizon
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    {HORIZON_OPTIONS.map((option) => {
                      const isSelected = horizon === option.value;
                      return (
                        <button
                          key={option.value}
                          type="button"
                          aria-pressed={isSelected}
                          onClick={() => setHorizon(option.value)}
                          className={`px-3 py-2.5 rounded-lg text-xs sm:text-sm font-medium transition-all active:scale-[0.98] cursor-pointer tabular-nums ${
                            isSelected
                              ? "bg-[#182418] text-[#DFF264] shadow-sm"
                              : "bg-[#F7F7F2] text-[#526052] hover:text-[#182418] border border-[#182418]/10"
                          }`}
                        >
                          {option.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Control 3: Risk Comfort */}
                <div className="rounded-xl bg-white border border-[#182418]/10 p-4 sm:p-5">
                  <div className="text-xs font-medium text-[#526052] mb-3">
                    3. Risk Comfort
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    {RISK_OPTIONS.map((option) => {
                      const isSelected = risk === option.value;
                      return (
                        <button
                          key={option.value}
                          type="button"
                          aria-pressed={isSelected}
                          onClick={() => setRisk(option.value)}
                          className={`px-3 py-2.5 rounded-lg text-xs sm:text-sm font-medium transition-all active:scale-[0.98] cursor-pointer ${
                            isSelected
                              ? "bg-[#182418] text-[#DFF264] shadow-sm"
                              : "bg-[#F7F7F2] text-[#526052] hover:text-[#182418] border border-[#182418]/10"
                          }`}
                        >
                          {option.label}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>

              {/* Right Column: Live 1-of-1 Custom Sleeve Mix + Rebalance Rule + 10Y Fee & Tax Edge */}
              <div className="lg:col-span-7 rounded-2xl bg-white border border-[#182418]/10 p-6 sm:p-8 flex flex-col justify-between gap-6">
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#182418]/10">
                    <div>
                      <div className="text-xs font-medium text-[#526052]">
                        1-of-1 Custom Sleeve Mix
                      </div>
                      <div className="mt-0.5 font-display text-xl sm:text-2xl font-medium text-[#182418] tabular-nums">
                        {formatINR(capital)} Allocated
                      </div>
                    </div>

                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DFF264]/50 border border-[#182418]/10 px-3 py-1.5 text-xs font-semibold text-[#182418] tabular-nums">
                      <Check className="h-3.5 w-3.5 text-[#0D9468]" />
                      {personalizedResult.estimatedCagrLabel}
                    </span>
                  </div>

                  {/* Sleeve Percentage + Exact Rupee Allocation */}
                  <div className="mt-5 space-y-4">
                    {personalizedResult.sleeves.map((sleeve) => (
                      <div key={sleeve.key}>
                        <div className="flex items-baseline justify-between gap-4">
                          <span className="font-sans text-sm font-medium text-[#182418]">
                            {sleeve.label}
                          </span>
                          <div className="flex items-baseline gap-3">
                            <span className="font-sans text-sm font-semibold text-[#182418] tabular-nums">
                              {sleeve.formattedAmount}
                            </span>
                            <span className="font-sans text-xs font-medium text-[#526052] tabular-nums w-9 text-right">
                              {sleeve.percentage}%
                            </span>
                          </div>
                        </div>

                        <div className="mt-2 h-2 w-full rounded-full bg-[#F7F7F2] overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all duration-500 ease-out ${
                              SLEEVE_BAR_COLORS[sleeve.key]
                            }`}
                            style={{ width: `${sleeve.percentage}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Personalized Rebalance Rule */}
                <div className="rounded-xl bg-[#F7F7F2] border border-[#182418]/10 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-medium text-[#526052]">
                      Personalized Rebalance Rule
                    </span>
                    <span className="text-xs font-medium text-[#526052] tabular-nums">
                      {personalizedResult.drawdownGuardrail}
                    </span>
                  </div>
                  <div className="mt-1 font-sans text-sm font-semibold text-[#182418] tabular-nums">
                    {personalizedResult.rebalanceTrigger}
                  </div>
                  <div className="mt-1 text-xs text-[#0D9468] font-medium tabular-nums">
                    {personalizedResult.taxLotMode}
                  </div>
                </div>

                {/* 10-Year Direct Demat Fee & Sec 112A Tax Savings */}
                <div className="rounded-xl bg-[#182418] text-white p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-white/10">
                    <div>
                      <div className="text-xs font-medium text-[#B4C0B4]">
                        10-Year Direct Demat Fee &amp; Sec 112A Tax Edge
                      </div>
                      <div className="mt-1 font-display text-2xl sm:text-3xl font-medium text-[#DFF264] tabular-nums">
                        +{feeTaxEdge.formattedTotalTenYearSavings}
                      </div>
                    </div>
                    <span className="rounded-full bg-[#223222] border border-white/10 px-3 py-1 text-[11px] font-medium text-[#B4C0B4] tabular-nums">
                      vs Regular MF (1.35% TER)
                    </span>
                  </div>

                  <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div className="rounded-lg bg-[#223222] px-3.5 py-2.5">
                      <div className="text-[11px] text-[#B4C0B4]">
                        Sikka Direct Net
                      </div>
                      <div className="mt-0.5 font-sans text-sm font-semibold text-white tabular-nums">
                        {feeTaxEdge.formattedSikkaDirectNetCorpus}
                      </div>
                    </div>
                    <div className="rounded-lg bg-[#223222] px-3.5 py-2.5">
                      <div className="text-[11px] text-[#B4C0B4]">
                        Regular MF Net
                      </div>
                      <div className="mt-0.5 font-sans text-sm font-semibold text-[#B4C0B4] tabular-nums">
                        {feeTaxEdge.formattedRegularMfNetCorpus}
                      </div>
                    </div>
                    <div className="rounded-lg bg-[#223222] px-3.5 py-2.5">
                      <div className="text-[11px] text-[#B4C0B4]">
                        Sec 112A Harvested
                      </div>
                      <div className="mt-0.5 font-sans text-sm font-semibold text-[#DFF264] tabular-nums">
                        {feeTaxEdge.formattedSikkaTaxHarvested}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 px-1">
                  <span className="text-xs text-[#526052]">
                    Whole Shares · Zero Exit Loads · Direct CDSL/NSDL Custody
                  </span>
                  <a
                    href="#advantage"
                    className="group inline-flex items-center gap-2 rounded-full bg-[#DFF264] text-[#182418] border border-[#182418]/15 px-4 py-2 text-xs font-semibold transition-all hover:bg-[#d3e852] active:scale-[0.98] shrink-0"
                  >
                    <span>Custody Guarantee</span>
                    <ArrowReveal />
                  </a>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export default InteractiveSandbox;
