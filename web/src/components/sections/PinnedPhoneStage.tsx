"use client";

import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  Lock,
  ShieldCheck,
  SlidersHorizontal,
  TrendingUp,
  Zap,
} from "lucide-react";
import { BASKETS, type BasketId, type TimeframeKey } from "@/data/baskets";
import { gsap, registerGsap, ScrollTrigger } from "@/lib/gsap";

interface ChapterMetric {
  label: string;
  value: string;
  highlight?: boolean;
}

interface ChapterConfig {
  id: string;
  number: string;
  eyebrow: string;
  title: string;
  description: string;
  metrics: [ChapterMetric, ChapterMetric, ChapterMetric];
}

const CHAPTERS: ChapterConfig[] = [
  {
    id: "shield",
    number: "01 / 04",
    eyebrow: "Sikka SHIELD · Capital Preservation",
    title: "Sikka SHIELD",
    description:
      "Built for capital preservation with short-duration sovereign debt, gold ETFs, and low-volatility large caps held directly in your Demat. Quarterly drift checks keep risk anchored without manual intervention.",
    metrics: [
      { label: "Expected CAGR", value: "11.2%" },
      { label: "Max Drawdown Guardrail", value: "-6.5%" },
      { label: "Rebalance Rule", value: "Quarterly Drift" },
    ],
  },
  {
    id: "core",
    number: "02 / 04",
    eyebrow: "Sikka CORE · Wealth Compounders",
    title: "Sikka CORE",
    description:
      "Our flagship long-term compounder pairing quality large caps with emerging mid-cap leaders and tactical liquid reserves. Approve whole-share rebalances in your broker with a single tap.",
    metrics: [
      { label: "Expected CAGR", value: "18.4%" },
      { label: "Drawdown Guardrail", value: "-10.5%" },
      { label: "Demat Execution", value: "1-Tap Ready" },
    ],
  },
  {
    id: "edge",
    number: "03 / 04",
    eyebrow: "Sikka EDGE · Asymmetric Alpha",
    title: "Sikka EDGE",
    description:
      "Concentrated sector momentum leaders and high-beta breakout sleeves engineered for asymmetric alpha. Protected by a trailing drawdown stop and tactical cash hedge.",
    metrics: [
      { label: "Expected CAGR", value: "24.6%" },
      { label: "Trailing Stop", value: "-12.0% Active" },
      { label: "Cash Hedge", value: "10% Tactical" },
    ],
  },
  {
    id: "personalized",
    number: "04 / 04",
    eyebrow: "Flagship USP · 1-of-1 Engine",
    title: "Personalized Portfolio Maker & Custom Rebalancer",
    description:
      "Answer five questions to compile a 1-of-1 Demat portfolio calibrated to your horizon, capital, and Sec 112A tax-lot profile. Your personalized drift rebalancer monitors every holding without pooled-fund drag.",
    metrics: [
      { label: "Custom Drift Band", value: "±2.5% Aware", highlight: true },
      { label: "Tax-Lot Engine", value: "Sec 112A Active", highlight: true },
      { label: "Custody", value: "100% Direct Demat" },
    ],
  },
];

const SHIELD_ALLOCATIONS = [
  {
    label: "Short-Duration Debt",
    hint: "SDL & Liquid ETF",
    pct: 45,
    tone: "bg-[#182418]",
  },
  {
    label: "Sovereign Gold ETF",
    hint: "NSE Gold Reserve",
    pct: 25,
    tone: "bg-[#0D9468]",
  },
  {
    label: "Low-Vol Large Cap",
    hint: "Nifty 100 Low Vol",
    pct: 30,
    tone: "bg-[#526052]",
  },
];

const CORE_ALLOCATIONS = [
  {
    label: "Quality Large Cap",
    hint: "High-ROCE Leaders",
    pct: 60,
    tone: "bg-[#182418]",
  },
  {
    label: "Emerging Mid-Cap Leaders",
    hint: "Midcap Compounders",
    pct: 30,
    tone: "bg-[#0D9468]",
  },
  {
    label: "Tactical Liquid",
    hint: "Liquid ETF Buffer",
    pct: 10,
    tone: "bg-[#8FA08F]",
  },
];

const EDGE_ALLOCATIONS = [
  {
    label: "Sector Momentum Leaders",
    hint: "Factor Momentum",
    pct: 65,
    tone: "bg-[#182418]",
  },
  {
    label: "High-Beta Breakout Sleeve",
    hint: "Earnings Breakouts",
    pct: 25,
    tone: "bg-[#0D9468]",
  },
  {
    label: "Cash Hedge",
    hint: "Liquid Reserve",
    pct: 10,
    tone: "bg-[#8FA08F]",
  },
];

const PERSONALIZED_PROFILE = [
  { label: "1. Horizon", value: "7+ Yrs" },
  { label: "2. Capital", value: "₹15,00,000" },
  { label: "3. Risk", value: "Balanced-Growth" },
  { label: "4. Tax Mode", value: "Sec 112A Aware" },
  { label: "5. Drift Band", value: "±2.5% Custom" },
];

const PERSONALIZED_SLEEVES = [
  { label: "Direct Equities", pct: "65%", amount: "₹9,75,000", width: "65%" },
  { label: "Sovereign Gold ETF", pct: "15%", amount: "₹2,25,000", width: "15%" },
  { label: "Debt & Liquid ETF", pct: "20%", amount: "₹3,00,000", width: "20%" },
];

const TIMEFRAMES: TimeframeKey[] = ["1Y", "3Y", "5Y", "ALL"];

function CompactBacktestChart({
  basketId,
  timeframe,
  onTimeframeChange,
}: {
  basketId: BasketId;
  timeframe: TimeframeKey;
  onTimeframeChange: (tf: TimeframeKey) => void;
}) {
  const basket = BASKETS[basketId];
  const perf = basket.performanceByTimeframe[timeframe];

  const width = 280;
  const height = 60;
  const padX = 4;
  const padY = 6;

  const allValues = [...perf.basketSeries, ...perf.benchmarkSeries];
  const minVal = Math.min(...allValues);
  const maxVal = Math.max(...allValues);
  const span = Math.max(1, maxVal - minVal);

  const toPoints = (series: number[]) =>
    series.map((val, idx) => {
      const x =
        padX +
        (series.length <= 1
          ? 0
          : (idx / (series.length - 1)) * (width - padX * 2));
      const y =
        height - padY - ((val - minVal) / span) * (height - padY * 2);
      return { x, y };
    });

  const basketPts = toPoints(perf.basketSeries);
  const benchPts = toPoints(perf.benchmarkSeries);

  const toPolyline = (pts: { x: number; y: number }[]) =>
    pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  const basketLine = toPolyline(basketPts);
  const benchLine = toPolyline(benchPts);
  const lastPt = basketPts[basketPts.length - 1];
  const areaPath =
    basketPts.length > 0
      ? `M ${basketPts[0].x.toFixed(1)},${height - padY} ` +
        basketPts.map((p) => `L ${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ") +
        ` L ${lastPt.x.toFixed(1)},${height - padY} Z`
      : "";

  return (
    <div className="mt-3 rounded-2xl bg-[#F7F7F2] p-3.5 border border-[#182418]/10">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[10px] font-semibold uppercase tracking-wider text-[#526052]">
          {basket.name} · Backtest
        </span>
        <div
          className="inline-flex items-center rounded-full bg-white p-0.5 border border-[#182418]/10"
          role="group"
          aria-label="Backtest timeframe"
        >
          {TIMEFRAMES.map((tf) => {
            const active = tf === timeframe;
            return (
              <button
                key={tf}
                type="button"
                onClick={() => onTimeframeChange(tf)}
                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold tabular-nums transition-colors cursor-pointer ${
                  active
                    ? "bg-[#182418] text-[#DFF264]"
                    : "text-[#526052] hover:text-[#182418]"
                }`}
              >
                {tf}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-2 flex items-baseline justify-between gap-2">
        <div className="flex items-baseline gap-1.5">
          <span className="font-display text-2xl font-bold tracking-tight text-[#182418] tabular-nums">
            {perf.cagr}
          </span>
          <span className="text-[11px] font-medium text-[#526052]">CAGR</span>
        </div>
        <div className="flex items-center gap-1.5 text-[10px] tabular-nums">
          <span className="text-[#526052]">Nifty 50 {perf.benchmarkCagr}</span>
          <span className="rounded-full bg-[#DFF264] px-2 py-0.5 font-semibold text-[#182418]">
            {perf.alpha}
          </span>
        </div>
      </div>

      <div className="mt-2">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full h-[60px] overflow-visible"
          role="img"
          aria-label={`${basket.name} ${timeframe} backtest curve vs Nifty 50 TRI`}
        >
          <line
            x1={padX}
            y1={height - padY}
            x2={width - padX}
            y2={height - padY}
            stroke="#182418"
            strokeOpacity="0.08"
            strokeWidth="1"
          />
          <line
            x1={padX}
            y1={height / 2}
            x2={width - padX}
            y2={height / 2}
            stroke="#182418"
            strokeOpacity="0.06"
            strokeDasharray="2 3"
            strokeWidth="1"
          />
          {areaPath && <path d={areaPath} fill="#182418" fillOpacity="0.06" />}
          <polyline
            points={benchLine}
            fill="none"
            stroke="#526052"
            strokeWidth="1.4"
            strokeDasharray="3 3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <polyline
            points={basketLine}
            fill="none"
            stroke="#182418"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          {lastPt && (
            <circle
              cx={lastPt.x}
              cy={lastPt.y}
              r="3"
              fill="#182418"
              stroke="#DFF264"
              strokeWidth="1.5"
            />
          )}
        </svg>
      </div>

      <div className="mt-1 flex items-center justify-between text-[10px] text-[#526052] tabular-nums">
        <span>{perf.labels[0]}</span>
        <span className="inline-flex items-center gap-2.5">
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-[2px] bg-[#182418] rounded-full" />
            Basket
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-[1.5px] border-t border-dashed border-[#526052]" />
            Nifty 50 TRI
          </span>
        </span>
        <span>{perf.labels[perf.labels.length - 1]}</span>
      </div>
    </div>
  );
}

export function PinnedPhoneStage() {
  const sectionRef = useRef<HTMLElement>(null);
  const pinRef = useRef<HTMLDivElement>(null);
  const leftBlockRef = useRef<HTMLDivElement>(null);
  const rightMetricsRef = useRef<HTMLDivElement>(null);
  const screenContentRef = useRef<HTMLDivElement>(null);
  const chipRefs = useRef<(HTMLDivElement | null)[]>([]);
  const activeChapterRef = useRef<number>(0);
  const scrollTriggerRef = useRef<ScrollTrigger | null>(null);

  const [activeChapter, setActiveChapter] = useState<number>(0);
  const [timeframe, setTimeframe] = useState<TimeframeKey>("5Y");
  const [isDesktop, setIsDesktop] = useState<boolean>(false);

  useEffect(() => {
    registerGsap();

    const sectionEl = sectionRef.current;
    const pinEl = pinRef.current;
    if (!sectionEl || !pinEl) return;

    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    const applyThemeVars = (darkT: number) => {
      const bg = gsap.utils.interpolate("#F7F7F2", "#182418", darkT);
      const fg = gsap.utils.interpolate("#182418", "#FFFFFF", darkT);
      const muted = gsap.utils.interpolate("#526052", "#B4C0B4", darkT);
      const border = gsap.utils.interpolate(
        "rgba(24, 36, 24, 0.12)",
        "rgba(255, 255, 255, 0.14)",
        darkT
      );
      const pillBg = gsap.utils.interpolate(
        "rgba(24, 36, 24, 0.06)",
        "rgba(223, 242, 100, 0.14)",
        darkT
      );
      const pillBorder = gsap.utils.interpolate(
        "rgba(24, 36, 24, 0.12)",
        "rgba(223, 242, 100, 0.4)",
        darkT
      );
      const pillText = gsap.utils.interpolate("#182418", "#DFF264", darkT);
      const chipBg = gsap.utils.interpolate(
        "rgba(255, 255, 255, 0.94)",
        "rgba(34, 50, 34, 0.94)",
        darkT
      );
      const chipBorder = gsap.utils.interpolate(
        "rgba(24, 36, 24, 0.12)",
        "rgba(223, 242, 100, 0.3)",
        darkT
      );

      sectionEl.style.setProperty("--stage-bg", bg);
      sectionEl.style.setProperty("--stage-fg", fg);
      sectionEl.style.setProperty("--stage-muted", muted);
      sectionEl.style.setProperty("--stage-border", border);
      sectionEl.style.setProperty("--stage-pill-bg", pillBg);
      sectionEl.style.setProperty("--stage-pill-border", pillBorder);
      sectionEl.style.setProperty("--stage-pill-text", pillText);
      sectionEl.style.setProperty("--stage-chip-bg", chipBg);
      sectionEl.style.setProperty("--stage-chip-border", chipBorder);
    };

    applyThemeVars(0);

    const mm = gsap.matchMedia();

    mm.add("(min-width: 1024px)", () => {
      setIsDesktop(true);

      const st = ScrollTrigger.create({
        trigger: sectionEl,
        pin: pinEl,
        start: "top top",
        end: "+=3600",
        scrub: 0.6,
        anticipatePin: 1,
        onUpdate: (self) => {
          const p = self.progress;
          let nextChapter = 0;
          if (p >= 0.75) nextChapter = 3;
          else if (p >= 0.5) nextChapter = 2;
          else if (p >= 0.25) nextChapter = 1;

          if (nextChapter !== activeChapterRef.current) {
            activeChapterRef.current = nextChapter;
            setActiveChapter(nextChapter);
          }

          // Smoothly transition section background & flanking text between 0.72 and 0.78
          const darkT = gsap.utils.clamp(0, 1, (p - 0.72) / 0.06);
          applyThemeVars(darkT);
        },
      });

      scrollTriggerRef.current = st;

      // Counter-directional scrubbed parallax on 3 flanking proof badges
      const chipTweens: gsap.core.Tween[] = [];
      if (!prefersReducedMotion) {
        const chipSpecs = [
          // Left badge: y 55 -> -55
          { yFrom: 55, yTo: -55, scrub: 0.6 },
          // Right badges: y -45 -> 45
          { yFrom: -45, yTo: 45, scrub: 0.85 },
          { yFrom: -45, yTo: 45, scrub: 1.05 },
        ];

        chipRefs.current.forEach((chipEl, idx) => {
          if (!chipEl) return;
          const spec = chipSpecs[idx];
          const tween = gsap.fromTo(
            chipEl,
            { y: spec.yFrom },
            {
              y: spec.yTo,
              ease: "none",
              scrollTrigger: {
                trigger: sectionEl,
                start: "top top",
                end: "+=3600",
                scrub: spec.scrub,
              },
            }
          );
          chipTweens.push(tween);
        });
      }

      return () => {
        scrollTriggerRef.current = null;
        chipTweens.forEach((t) => {
          t.scrollTrigger?.kill();
          t.kill();
        });
        st.kill();
      };
    });

    mm.add("(max-width: 1023px)", () => {
      setIsDesktop(false);
    });

    return () => {
      mm.revert();
    };
  }, []);

  // Multi-directional Ctrl choreography on chapter activation
  useEffect(() => {
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReducedMotion) return;

    if (leftBlockRef.current) {
      gsap.fromTo(
        leftBlockRef.current,
        { x: -40, opacity: 0 },
        {
          x: 0,
          opacity: 1,
          duration: 0.48,
          ease: "power3.out",
          overwrite: "auto",
        }
      );
    }

    if (rightMetricsRef.current) {
      const kpiRows =
        rightMetricsRef.current.querySelectorAll<HTMLElement>("[data-kpi-row]");
      if (kpiRows.length > 0) {
        gsap.fromTo(
          kpiRows,
          { x: 40, opacity: 0 },
          {
            x: 0,
            opacity: 1,
            duration: 0.46,
            stagger: 0.06,
            ease: "power3.out",
            overwrite: "auto",
          }
        );
      }
    }

    if (screenContentRef.current) {
      gsap.fromTo(
        screenContentRef.current,
        { y: 12, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.4,
          ease: "power3.out",
          overwrite: "auto",
        }
      );

      const bars =
        screenContentRef.current.querySelectorAll<HTMLElement>(
          "[data-alloc-bar]"
        );
      if (bars.length > 0) {
        gsap.fromTo(
          bars,
          { scaleX: 0, transformOrigin: "left center" },
          {
            scaleX: 1,
            duration: 0.55,
            stagger: 0.06,
            ease: "power3.out",
            overwrite: "auto",
          }
        );
      }
    }
  }, [activeChapter]);

  // On mobile (<1024px), keep theme variables synced to activeChapter selection
  useEffect(() => {
    if (isDesktop) return;
    const sectionEl = sectionRef.current;
    if (!sectionEl) return;

    const isDark = activeChapter === 3;
    sectionEl.style.setProperty("--stage-bg", isDark ? "#182418" : "#F7F7F2");
    sectionEl.style.setProperty("--stage-fg", isDark ? "#FFFFFF" : "#182418");
    sectionEl.style.setProperty(
      "--stage-muted",
      isDark ? "#B4C0B4" : "#526052"
    );
    sectionEl.style.setProperty(
      "--stage-border",
      isDark ? "rgba(255, 255, 255, 0.14)" : "rgba(24, 36, 24, 0.12)"
    );
    sectionEl.style.setProperty(
      "--stage-pill-bg",
      isDark ? "rgba(223, 242, 100, 0.14)" : "rgba(24, 36, 24, 0.06)"
    );
    sectionEl.style.setProperty(
      "--stage-pill-border",
      isDark ? "rgba(223, 242, 100, 0.4)" : "rgba(24, 36, 24, 0.12)"
    );
    sectionEl.style.setProperty(
      "--stage-pill-text",
      isDark ? "#DFF264" : "#182418"
    );
  }, [activeChapter, isDesktop]);

  const handleSelectChapter = (idx: number) => {
    if (isDesktop && scrollTriggerRef.current) {
      const st = scrollTriggerRef.current;
      const targets = [0.06, 0.34, 0.6, 0.88];
      const targetScroll = st.start + (st.end - st.start) * targets[idx];
      const maybeLenis = (
        window as unknown as {
          lenis?: { scrollTo: (y: number, opts?: { duration?: number }) => void };
        }
      ).lenis;
      if (maybeLenis && typeof maybeLenis.scrollTo === "function") {
        maybeLenis.scrollTo(targetScroll, { duration: 1.0 });
      } else {
        window.scrollTo({ top: targetScroll, behavior: "smooth" });
      }
      return;
    }
    activeChapterRef.current = idx;
    setActiveChapter(idx);
  };

  const chapter = CHAPTERS[activeChapter];
  const isUsp = activeChapter === 3;

  return (
    <section
      id="baskets"
      ref={sectionRef}
      className="relative w-full overflow-x-clip transition-colors duration-500 lg:transition-none"
      style={{
        backgroundColor: "var(--stage-bg, #F7F7F2)",
        color: "var(--stage-fg, #182418)",
      }}
    >
      <div
        ref={pinRef}
        className="relative w-full py-16 lg:py-0 lg:h-screen flex items-center"
      >
        {/* 3 Subtle Flanking Proof Badges with Counter-Directional Scrubbed Parallax */}
        <div
          ref={(el) => {
            chipRefs.current[0] = el;
          }}
          className="hidden lg:flex pointer-events-none absolute top-[10%] left-[21%] xl:left-[24%] z-20 items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium shadow-sm backdrop-blur-md"
          style={{
            backgroundColor: "var(--stage-chip-bg, rgba(255,255,255,0.94))",
            borderColor: "var(--stage-chip-border, rgba(24,36,24,0.12))",
            color: "var(--stage-fg, #182418)",
          }}
        >
          <span
            className="w-1.5 h-1.5 rounded-full"
            style={{ backgroundColor: isUsp ? "#DFF264" : "#0D9468" }}
          />
          <span>CDSL Direct Custody</span>
        </div>

        <div
          ref={(el) => {
            chipRefs.current[1] = el;
          }}
          className="hidden lg:flex pointer-events-none absolute top-[13%] right-[19%] xl:right-[22%] z-20 items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium shadow-sm backdrop-blur-md tabular-nums"
          style={{
            backgroundColor: "var(--stage-chip-bg, rgba(255,255,255,0.94))",
            borderColor: "var(--stage-chip-border, rgba(24,36,24,0.12))",
            color: "var(--stage-fg, #182418)",
          }}
        >
          <span
            className="w-1.5 h-1.5 rounded-full"
            style={{ backgroundColor: isUsp ? "#DFF264" : "#0D9468" }}
          />
          <span>±3.5% Drift Guardrail</span>
        </div>

        <div
          ref={(el) => {
            chipRefs.current[2] = el;
          }}
          className="hidden lg:flex pointer-events-none absolute bottom-[10%] right-[19%] xl:right-[22%] z-20 items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium shadow-sm backdrop-blur-md"
          style={{
            backgroundColor: "var(--stage-chip-bg, rgba(255,255,255,0.94))",
            borderColor: "var(--stage-chip-border, rgba(24,36,24,0.12))",
            color: "var(--stage-fg, #182418)",
          }}
        >
          <span
            className="w-1.5 h-1.5 rounded-full"
            style={{ backgroundColor: isUsp ? "#DFF264" : "#0D9468" }}
          />
          <span>Zero Lock-In</span>
        </div>

        <div className="w-full max-w-[1360px] mx-auto px-6 grid grid-cols-1 lg:grid-cols-12 items-center gap-10 lg:gap-8">
          {/* Mobile Chapter Switcher (<1024px) */}
          <div className="lg:hidden flex items-center justify-between gap-2 overflow-x-auto pb-1">
            {CHAPTERS.map((item, idx) => {
              const selected = idx === activeChapter;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleSelectChapter(idx)}
                  className={`shrink-0 rounded-full px-3.5 py-1.5 text-xs font-medium tabular-nums transition-all active:scale-[0.98] ${
                    selected
                      ? isUsp
                        ? "bg-[#DFF264] text-[#182418]"
                        : "bg-[#182418] text-[#DFF264]"
                      : "border text-[var(--stage-muted,#526052)]"
                  }`}
                  style={
                    selected
                      ? undefined
                      : {
                          borderColor:
                            "var(--stage-border, rgba(24,36,24,0.12))",
                        }
                  }
                >
                  {item.number.slice(0, 2)} ·{" "}
                  {idx === 3 ? "USP Maker" : item.title.replace("Sikka ", "")}
                </button>
              );
            })}
          </div>

          {/* LEFT ZONE: Active Chapter Badge, Satoshi Title, 2-Sentence Explanation */}
          <div
            ref={leftBlockRef}
            className="lg:col-span-4 flex flex-col items-start will-change-transform"
          >
            <div className="flex items-center gap-2.5">
              <span
                className="inline-flex items-center rounded-full border px-3 py-1 text-xs font-medium tabular-nums tracking-wide"
                style={{
                  backgroundColor:
                    "var(--stage-pill-bg, rgba(24,36,24,0.06))",
                  borderColor:
                    "var(--stage-pill-border, rgba(24,36,24,0.12))",
                  color: "var(--stage-pill-text, #182418)",
                }}
              >
                {chapter.number}
              </span>
              <span
                className="text-xs font-medium tracking-wide uppercase"
                style={{
                  color: isUsp ? "#DFF264" : "var(--stage-muted, #526052)",
                }}
              >
                {chapter.eyebrow}
              </span>
            </div>

            <h2 className="mt-5 font-display text-3xl sm:text-4xl lg:text-[42px] font-bold tracking-[-0.04em] leading-[1.02]">
              {chapter.title}
            </h2>

            <p
              className="mt-4 font-sans text-base sm:text-[17px] leading-[1.6] max-w-[44ch]"
              style={{ color: "var(--stage-muted, #526052)" }}
            >
              {chapter.description}
            </p>
          </div>

          {/* CENTER ZONE: Frameless Floating Product UI Card */}
          <div className="lg:col-span-4 flex justify-center">
            <div
              className={`w-[340px] sm:w-[400px] min-h-[520px] rounded-[28px] bg-white border shadow-[0_32px_90px_rgba(24,36,24,0.12)] p-6 flex flex-col justify-between text-[#182418] overflow-hidden transition-colors duration-500 ${
                isUsp
                  ? "border-white/15 shadow-[0_32px_90px_rgba(0,0,0,0.38)]"
                  : "border-[#182418]/12"
              }`}
            >
              <div
                ref={screenContentRef}
                className="flex-1 flex flex-col justify-between gap-4"
              >
                {/* Chapter 01: Sikka SHIELD */}
                {activeChapter === 0 && (
                  <>
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#526052]">
                          <ShieldCheck className="w-3.5 h-3.5 text-[#0D9468]" />
                          Capital Preservation
                        </span>
                        <span className="rounded-full bg-[#F7F7F2] px-2.5 py-0.5 text-[11px] font-medium text-[#182418] tabular-nums border border-[#182418]/10">
                          CDSL · NSDL
                        </span>
                      </div>

                      <CompactBacktestChart
                        basketId="shield"
                        timeframe={timeframe}
                        onTimeframeChange={setTimeframe}
                      />

                      <div className="mt-3 space-y-2.5">
                        {SHIELD_ALLOCATIONS.map((item) => (
                          <div
                            key={item.label}
                            className="rounded-xl border border-[#182418]/10 p-3 bg-white"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <div className="min-w-0">
                                <p className="text-xs font-semibold text-[#182418] truncate">
                                  {item.label}
                                </p>
                                <p className="text-[11px] text-[#526052] truncate">
                                  {item.hint}
                                </p>
                              </div>
                              <span className="shrink-0 text-sm font-semibold text-[#182418] tabular-nums">
                                {item.pct}%
                              </span>
                            </div>
                            <div className="mt-2 h-1.5 w-full rounded-full bg-[#F7F7F2] overflow-hidden">
                              <div
                                data-alloc-bar
                                className={`h-full rounded-full ${item.tone}`}
                                style={{ width: `${item.pct}%` }}
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-xl bg-[#182418] text-white px-4 py-3 flex items-center justify-between gap-2">
                      <span className="text-[11px] font-medium truncate">
                        Quarterly Drift Rebalance Active
                      </span>
                      <CheckCircle2 className="w-4 h-4 shrink-0 text-[#DFF264]" />
                    </div>
                  </>
                )}

                {/* Chapter 02: Sikka CORE */}
                {activeChapter === 1 && (
                  <>
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#526052]">
                          <TrendingUp className="w-3.5 h-3.5 text-[#0D9468]" />
                          Wealth Compounders
                        </span>
                        <span className="rounded-full bg-[#F7F7F2] px-2.5 py-0.5 text-[11px] font-medium text-[#182418] tabular-nums border border-[#182418]/10">
                          ±3.5% Band
                        </span>
                      </div>

                      <CompactBacktestChart
                        basketId="core"
                        timeframe={timeframe}
                        onTimeframeChange={setTimeframe}
                      />

                      <div className="mt-3 space-y-2.5">
                        {CORE_ALLOCATIONS.map((item) => (
                          <div
                            key={item.label}
                            className="rounded-xl border border-[#182418]/10 p-3 bg-white"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <div className="min-w-0">
                                <p className="text-xs font-semibold text-[#182418] truncate">
                                  {item.label}
                                </p>
                                <p className="text-[11px] text-[#526052] truncate">
                                  {item.hint}
                                </p>
                              </div>
                              <span className="shrink-0 text-sm font-semibold text-[#182418] tabular-nums">
                                {item.pct}%
                              </span>
                            </div>
                            <div className="mt-2 h-1.5 w-full rounded-full bg-[#F7F7F2] overflow-hidden">
                              <div
                                data-alloc-bar
                                className={`h-full rounded-full ${item.tone}`}
                                style={{ width: `${item.pct}%` }}
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-xl bg-[#182418] text-white px-4 py-3 flex items-center justify-between gap-2">
                      <span className="text-[11px] font-medium truncate">
                        1-Tap Demat Rebalance Ready
                      </span>
                      <span className="shrink-0 rounded-full bg-[#DFF264] px-2.5 py-0.5 text-[10px] font-semibold text-[#182418]">
                        2FA Ready
                      </span>
                    </div>
                  </>
                )}

                {/* Chapter 03: Sikka EDGE */}
                {activeChapter === 2 && (
                  <>
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#526052]">
                          <Zap className="w-3.5 h-3.5 text-[#0D9468]" />
                          Asymmetric Alpha
                        </span>
                        <span className="rounded-full bg-[#182418] px-2.5 py-0.5 text-[11px] font-medium text-[#DFF264] tabular-nums">
                          -12% Trailing Stop
                        </span>
                      </div>

                      <CompactBacktestChart
                        basketId="edge"
                        timeframe={timeframe}
                        onTimeframeChange={setTimeframe}
                      />

                      <div className="mt-3 space-y-2.5">
                        {EDGE_ALLOCATIONS.map((item) => (
                          <div
                            key={item.label}
                            className="rounded-xl border border-[#182418]/10 p-3 bg-white"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <div className="min-w-0">
                                <p className="text-xs font-semibold text-[#182418] truncate">
                                  {item.label}
                                </p>
                                <p className="text-[11px] text-[#526052] truncate">
                                  {item.hint}
                                </p>
                              </div>
                              <span className="shrink-0 text-sm font-semibold text-[#182418] tabular-nums">
                                {item.pct}%
                              </span>
                            </div>
                            <div className="mt-2 h-1.5 w-full rounded-full bg-[#F7F7F2] overflow-hidden">
                              <div
                                data-alloc-bar
                                className={`h-full rounded-full ${item.tone}`}
                                style={{ width: `${item.pct}%` }}
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-xl bg-[#182418] text-white px-4 py-3 flex items-center justify-between gap-2">
                      <span className="text-[11px] font-medium truncate">
                        Trailing Drawdown Stop Active
                      </span>
                      <Lock className="w-3.5 h-3.5 shrink-0 text-[#DFF264]" />
                    </div>
                  </>
                )}

                {/* Chapter 04: Personalized Portfolio Maker & Custom Rebalancer (USP) */}
                {activeChapter === 3 && (
                  <>
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#182418]">
                          <SlidersHorizontal className="w-3.5 h-3.5 text-[#0D9468]" />
                          5-Question Profile
                        </span>
                        <span className="rounded-full bg-[#DFF264] px-2.5 py-0.5 text-[10px] font-semibold text-[#182418]">
                          1-of-1 Custom
                        </span>
                      </div>

                      {/* 5-Question Profile Grid */}
                      <div className="mt-3 grid grid-cols-2 gap-2">
                        {PERSONALIZED_PROFILE.map((field, idx) => (
                          <div
                            key={field.label}
                            className={`rounded-xl bg-[#F7F7F2] border border-[#182418]/10 px-3 py-2 ${
                              idx === 4 ? "col-span-2 flex items-center justify-between" : ""
                            }`}
                          >
                            <p className="text-[10px] font-medium text-[#526052]">
                              {field.label}
                            </p>
                            <p className="text-xs font-semibold text-[#182418] tabular-nums truncate">
                              {field.value}
                            </p>
                          </div>
                        ))}
                      </div>

                      {/* Output: 1-of-1 Custom Portfolio Card */}
                      <div className="mt-3 rounded-2xl bg-[#182418] text-white p-4 border border-[#223222]">
                        <div className="flex flex-col items-start gap-2">
                          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DFF264] px-2.5 py-0.5 text-[10px] font-semibold text-[#182418]">
                            <span className="w-1.5 h-1.5 rounded-full bg-[#0D9468]" />
                            Personalized Drift Rebalancer: Enabled
                          </span>
                          <span className="text-xs font-semibold tracking-tight text-white">
                            1-of-1 Custom Portfolio
                          </span>
                        </div>

                        <div className="mt-3 space-y-2.5">
                          {PERSONALIZED_SLEEVES.map((sleeve) => (
                            <div key={sleeve.label}>
                              <div className="flex items-center justify-between text-[11px] tabular-nums">
                                <span className="text-[#B4C0B4] truncate">
                                  {sleeve.label}
                                </span>
                                <span className="font-semibold text-white shrink-0">
                                  {sleeve.pct} · {sleeve.amount}
                                </span>
                              </div>
                              <div className="mt-1.5 h-1.5 w-full rounded-full bg-[#223222] overflow-hidden">
                                <div
                                  data-alloc-bar
                                  className="h-full rounded-full bg-[#DFF264]"
                                  style={{ width: sleeve.width }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>

                    <div className="rounded-xl bg-[#F7F7F2] border border-[#182418]/12 px-4 py-2.5 flex items-center justify-between gap-2">
                      <span className="text-[11px] font-medium text-[#182418] truncate">
                        Direct Demat · Sec 112A Tax-Lot Aware
                      </span>
                      <CheckCircle2 className="w-4 h-4 shrink-0 text-[#0D9468]" />
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* RIGHT ZONE: 3-Row Key Metrics List + Vertical 01-04 Clickable Chapter Rail */}
          <div className="lg:col-span-4 flex items-center justify-between gap-6">
            <div
              ref={rightMetricsRef}
              className="flex-1 divide-y"
              style={{
                borderColor: "var(--stage-border, rgba(24,36,24,0.12))",
              }}
            >
              {chapter.metrics.map((metric) => (
                <div
                  key={metric.label}
                  data-kpi-row
                  className="py-5 first:pt-0 last:pb-0 flex items-baseline justify-between gap-4 will-change-transform"
                  style={{
                    borderColor: "var(--stage-border, rgba(24,36,24,0.12))",
                  }}
                >
                  <span
                    className="text-sm font-medium"
                    style={{ color: "var(--stage-muted, #526052)" }}
                  >
                    {metric.label}
                  </span>
                  <span
                    className="text-lg sm:text-xl font-semibold tracking-tight tabular-nums text-right"
                    style={{
                      color:
                        metric.highlight && isUsp
                          ? "#DFF264"
                          : "var(--stage-fg, #182418)",
                    }}
                  >
                    {metric.value}
                  </span>
                </div>
              ))}
            </div>

            {/* Vertical 01-04 Clickable Chapter Rail */}
            <div
              className="hidden lg:flex flex-col items-center gap-3 pl-2"
              aria-label="Chapter progress"
            >
              {CHAPTERS.map((item, idx) => {
                const isActive = idx === activeChapter;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleSelectChapter(idx)}
                    aria-label={`Jump to ${item.title}`}
                    className="group p-1 focus:outline-none cursor-pointer"
                  >
                    <span
                      className={`block rounded-full transition-all duration-300 ${
                        isActive
                          ? "w-2 h-6"
                          : "w-2 h-2 opacity-35 group-hover:opacity-70"
                      }`}
                      style={{
                        backgroundColor: isActive
                          ? isUsp
                            ? "#DFF264"
                            : "var(--stage-fg, #182418)"
                          : "var(--stage-fg, #182418)",
                      }}
                    />
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default PinnedPhoneStage;
