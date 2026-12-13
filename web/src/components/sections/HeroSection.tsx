"use client";

import { useEffect, useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { AlertTriangle, ArrowRight, Menu, Sparkles, X } from "lucide-react";
import BasketPipelineModal from "@/components/pipeline/BasketPipelineModal";
import { ManifestoScroll } from "@/components/ManifestoScroll";
import SikkaLogo from "@/components/SikkaLogo";
import type { TimeframeKey } from "@/data/baskets";
import { fetchPublicBaskets, type PublicBasketId, type PublicBasketSpec } from "@/lib/sikkaApi";
import { gsap, registerGsap } from "@/lib/gsap";

const TIMEFRAMES: TimeframeKey[] = ["1Y", "3Y", "5Y", "ALL"];

function buildHeroChartPaths(
  basketSeries: number[],
  benchmarkSeries: number[],
  width = 420,
  height = 112
): { basketPath: string; areaPath: string; benchPath: string } {
  const all = [...basketSeries, ...benchmarkSeries];
  const min = Math.min(...all);
  const max = Math.max(...all);
  const span = Math.max(1, max - min);
  const padY = 10;
  const usableH = height - padY * 2;
  const toPoint = (v: number, idx: number, len: number) => {
    const x = len <= 1 ? width / 2 : (idx / (len - 1)) * width;
    const y = padY + (1 - (v - min) / span) * usableH;
    return { x, y };
  };
  const bPts = basketSeries.map((v, i) => toPoint(v, i, basketSeries.length));
  const nPts = benchmarkSeries.map((v, i) => toPoint(v, i, benchmarkSeries.length));
  const basketPath = bPts.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
  const benchPath = nPts.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
  const areaPath =
    bPts.length > 1
      ? `${basketPath} L ${bPts[bPts.length - 1].x.toFixed(1)} ${height} L ${bPts[0].x.toFixed(1)} ${height} Z`
      : "";
  return { basketPath, areaPath, benchPath };
}

const HERO_PILLARS = [
  {
    key: "CORE",
    short: "Core",
    title: "Core",
    tagline: "Large- & mid-cap wealth compounder",
    rightTitle: "Inspect Core Mandate & Backtest",
  },
  {
    key: "SHIELD",
    short: "Shield",
    title: "Shield",
    tagline: "Defensive dividend & low-volatility basket",
    rightTitle: "Inspect Shield Mandate & Backtest",
  },
  {
    key: "EDGE",
    short: "Edge",
    title: "Edge",
    tagline: "Systematic momentum growth basket",
    rightTitle: "Inspect Edge Mandate & Backtest",
  },
  {
    key: "1OF1",
    short: "1-of-1",
    title: "1-of-1 Portfolio",
    tagline: "Tailored equity, gold & debt mix built around you",
    rightTitle: "Build Your 1-of-1 Portfolio",
  },
] as const;

const NAV_ITEMS = [
  { label: "Baskets", href: "#baskets" },
  { label: "Personalized", href: "#studio" },
  { label: "Custody", href: "#advantage" },
  { label: "Simulator", href: "#studio" },
  { label: "FAQ", href: "#faq" },
] as const;

const INFINITE_MARQUEE_ITEMS = [
  "SHIELD · LOW VOLATILITY",
  "CORE · WEALTH COMPOUNDER",
  "EDGE · MOMENTUM ROTATION",
  "1-OF-1 PERSONALIZED PORTFOLIO",
  "DIRECT DEMAT CUSTODY",
  "SEC 112A TAX-LOSS HARVESTING",
  "ZERO EXIT LOAD",
  "WHOLE-SHARE ALLOCATION",
  "BHAVCOPY SIMULATED BACKTESTS",
  "FEE-ONLY ALIGNMENT",
] as const;

const SCROLL_STAGE_BLOCKS = [
  {
    side: "left" as const,
    posClass: "lg:top-[18%] lg:left-6 xl:left-12",
    num: "01",
    title: "The pooled fund trap",
    metric: "Pooled NAV",
    body: "Mutual funds lock your gains inside a shared unit pool. When you redeem, you lose control over which tax lots get sold or when losses are booked.",
    footer: "Direct Demat keeps lot-level control",
    highlight: false,
  },
  {
    side: "right" as const,
    posClass: "lg:top-[38%] lg:right-6 xl:right-12",
    num: "02",
    title: "₹1,25,000 annual exemption",
    metric: "Sec 112A",
    body: "Every financial year, Section 112A exempts ₹1,25,000 of long-term equity gains from tax. Unused exemption expires permanently every March 31.",
    footer: "Resets every financial year",
    highlight: false,
  },
  {
    side: "left" as const,
    posClass: "lg:top-[58%] lg:left-6 xl:left-12",
    num: "03",
    title: "Harvest dips & step up cost",
    metric: "Tax-Lot Reset",
    body: "Owning individual shares in your Demat lets us realize tax-exempt LTCG up to ₹1.25L and pair dips against realized gains—raising your cost basis without leaving the market.",
    footer: "Lot-by-lot optimization",
    highlight: false,
  },
  {
    side: "right" as const,
    posClass: "lg:top-[76%] lg:right-6 xl:right-12",
    num: "04",
    title: "More capital stays compounded",
    metric: "~₹15,625 / yr",
    body: "Up to ₹15,625 in annual LTCG tax saved keeps compounding inside your Demat year after year—built directly into Shield, Core, Edge, and 1-of-1.",
    footer: "Automated pre-March checks",
    highlight: true,
  },
] as const;

// Crisp architectural ruler tick pattern: alternating 5px and 10px hairlines every 14px
const RULER_BG_LEFT =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='28'%3E%3Cline x1='0' y1='0' x2='5' y2='0' stroke='rgba(22,35,15,0.2)' stroke-width='1'/%3E%3Cline x1='0' y1='14' x2='10' y2='14' stroke='rgba(22,35,15,0.2)' stroke-width='1'/%3E%3C/svg%3E\")";

const RULER_BG_RIGHT =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='28'%3E%3Cline x1='15' y1='0' x2='20' y2='0' stroke='rgba(22,35,15,0.2)' stroke-width='1'/%3E%3Cline x1='10' y1='14' x2='20' y2='14' stroke='rgba(22,35,15,0.2)' stroke-width='1'/%3E%3C/svg%3E\")";

export function HeroSection() {
  const rootRef = useRef<HTMLDivElement>(null);
  const heroFrameRef = useRef<HTMLDivElement>(null);
  const heroStageRef = useRef<HTMLElement>(null);
  const headlineRef = useRef<HTMLHeadingElement>(null);
  const subtitleRef = useRef<HTMLParagraphElement>(null);
  const ctaRef = useRef<HTMLAnchorElement>(null);
  const liveAmountRef = useRef<HTMLDivElement>(null);
  const leftCard1Ref = useRef<HTMLDivElement>(null);
  const leftCard2Ref = useRef<HTMLDivElement>(null);
  const leftCard1ContentRef = useRef<HTMLDivElement>(null);
  const leftCard2ContentRef = useRef<HTMLDivElement>(null);
  const rightCardRef = useRef<HTMLDivElement>(null);
  const leftPointerRef = useRef<HTMLDivElement>(null);
  const rightPointerRef = useRef<HTMLDivElement>(null);
  const manifestoBlockRef = useRef<HTMLElement>(null);
  const progressLineRef = useRef<HTMLDivElement>(null);
  const scrollSpinRef = useRef<number>(0);

  const [pillarIdx, setPillarIdx] = useState<number>(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);
  const [heroInView, setHeroInView] = useState<boolean>(true);
  const [cardsHovered, setCardsHovered] = useState<boolean>(false);
  const [phoneInput, setPhoneInput] = useState<string>("");
  const [previewIdeasOpen, setPreviewIdeasOpen] = useState<boolean>(false);
  const [fraudNoticeOpen, setFraudNoticeOpen] = useState<boolean>(false);
  const [activePipelineBasket, setActivePipelineBasket] = useState<PublicBasketId | null>(null);
  const [liveBaskets, setLiveBaskets] = useState<Record<string, PublicBasketSpec>>({});
  const [basketsLoading, setBasketsLoading] = useState<boolean>(true);
  const [timeframe, setTimeframe] = useState<TimeframeKey>("3Y");
  const hasMountedCycleRef = useRef<boolean>(false);

  useEffect(() => {
    void fetchPublicBaskets(1_500_000)
      .then((res) => {
        const map: Record<string, PublicBasketSpec> = {};
        for (const b of res.baskets || []) {
          map[b.basket] = b;
        }
        setLiveBaskets(map);
      })
      .catch(() => {})
      .finally(() => setBasketsLoading(false));
  }, []);

  useEffect(() => {
    if (!previewIdeasOpen && !fraudNoticeOpen) return;
    const prevOverflow = document.body.style.overflow;
    const prevHtmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    const win = window as unknown as { __sikkaLenis?: { stop?: () => void; start?: () => void } };
    win.__sikkaLenis?.stop?.();
    return () => {
      document.body.style.overflow = prevOverflow;
      document.documentElement.style.overflow = prevHtmlOverflow;
      win.__sikkaLenis?.start?.();
    };
  }, [previewIdeasOpen, fraudNoticeOpen]);

  const activePillar = HERO_PILLARS[pillarIdx] ?? HERO_PILLARS[0];
  const isOneOfOne = activePillar.key === "1OF1";
  const mappedPublicKey: PublicBasketId =
    activePillar.key === "SHIELD"
      ? "SHIELD"
      : activePillar.key === "EDGE"
        ? "EDGE"
        : "CORE";
  const liveSpec = !isOneOfOne ? liveBaskets[mappedPublicKey] : undefined;
  const liveWin = liveSpec?.backtest_windows?.[timeframe];
  const topSectors = (liveSpec?.sector_allocation ?? []).slice(0, 3);
  const heroChart =
    liveWin?.chart?.basket?.length && liveWin?.chart?.nifty50?.length
      ? buildHeroChartPaths(liveWin.chart.basket, liveWin.chart.nifty50)
      : { basketPath: "", areaPath: "", benchPath: "" };

  function openPillarPipeline(key: string) {
    if (key === "1OF1") {
      document.getElementById("studio")?.scrollIntoView({ behavior: "smooth" });
      window.dispatchEvent(new CustomEvent("sikka:start-personalized"));
      return;
    }
    setActivePipelineBasket(key === "SHIELD" ? "SHIELD" : key === "EDGE" ? "EDGE" : "CORE");
  }

  // Observe Hero viewport visibility to pause 4.5s loop when scrolled past
  useEffect(() => {
    const el = heroStageRef.current;
    if (!el || !("IntersectionObserver" in window)) return;
    const obs = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (entry) setHeroInView(entry.isIntersecting);
      },
      { threshold: 0.1 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  // Living 4.5s rebalance cycle
  useEffect(() => {
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }
    if (!heroInView || cardsHovered) return;
    const timer = window.setInterval(() => {
      setPillarIdx((prev) => (prev + 1) % HERO_PILLARS.length);
    }, 4500);
    return () => window.clearInterval(timer);
  }, [heroInView, cardsHovered]);

  // Smooth transition on pillar change (card micro-crossfade)
  useEffect(() => {
    if (!hasMountedCycleRef.current) {
      hasMountedCycleRef.current = true;
      return;
    }

    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    [leftCard1ContentRef.current, leftCard2ContentRef.current].forEach((el) => {
      if (!el) return;
      gsap.fromTo(
        el,
        { y: 4, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.3, ease: "power3.out", clearProps: "transform,opacity" }
      );
    });
  }, [pillarIdx]);

  useGSAP(
    () => {
      registerGsap();

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;

      if (prefersReducedMotion) {
        if (headlineRef.current) gsap.set(headlineRef.current, { autoAlpha: 1 });
        return;
      }

      let cancelled = false;
      let masterTl: gsap.core.Timeline | null = null;

      const runChoreography = () => {
        if (cancelled) return;

        masterTl = gsap.timeline();

        // 0.00s -> 1.05s — Architectural "Print-Register" Word Reveal + Optical Tracking Lock-In
        if (headlineRef.current) {
          gsap.set(headlineRef.current, { autoAlpha: 1 });

          masterTl.fromTo(
            headlineRef.current,
            { letterSpacing: "-0.015em" },
            { letterSpacing: "-0.04em", duration: 1.05, ease: "expo.out" },
            0
          );

          const wordTimings: Array<[string, number]> = [
            ["curated", 0.0],
            ["baskets", 0.07],
            ["personalized", 0.24],
            ["wealth", 0.33],
          ];

          wordTimings.forEach(([key, startAt]) => {
            const ink = headlineRef.current?.querySelector<HTMLElement>(
              `[data-pr-ink="${key}"]`
            );
            const ghost = headlineRef.current?.querySelector<HTMLElement>(
              `[data-pr-ghost="${key}"]`
            );
            if (ink) {
              masterTl?.fromTo(
                ink,
                { yPercent: 108, opacity: 0.001 },
                { yPercent: 0, opacity: 1, duration: 0.92, ease: "expo.out", clearProps: "transform" },
                startAt
              );
            }
            if (ghost) {
              masterTl?.fromTo(
                ghost,
                { yPercent: 118, opacity: 0.65 },
                { yPercent: 0, opacity: 0, duration: 0.75, ease: "expo.out" },
                startAt
              );
            }
          });

          const amp = headlineRef.current.querySelector<HTMLElement>(
            '[data-pr-ink="amp"]'
          );
          if (amp) {
            masterTl.fromTo(
              amp,
              { yPercent: 40, opacity: 0.001 },
              { yPercent: 0, opacity: 1, duration: 0.7, ease: "expo.out", clearProps: "transform" },
              0.18
            );
          }
        }

        // 0.42s, 0.52s, 0.48s — Engine cards vertical curtain wipes (expo.out)
        const cardWipes: Array<[HTMLDivElement | null, number]> = [
          [leftCard1Ref.current, 0.42],
          [rightCardRef.current, 0.48],
          [leftCard2Ref.current, 0.52],
        ];
        cardWipes.forEach(([el, startAt]) => {
          if (!el) return;
          masterTl?.fromTo(
            el,
            { clipPath: "inset(0% 0% 100% 0%)", y: 12, opacity: 0.001 },
            {
              clipPath: "inset(0% 0% 0% 0%)",
              y: 0,
              opacity: 1,
              duration: 0.75,
              ease: "expo.out",
              clearProps: "clipPath,transform,opacity",
            },
            startAt
          );
        });

        // 0.58s — Subtitle & Dark Olive CTA
        const bottomEls = [subtitleRef.current, ctaRef.current].filter(Boolean);
        if (bottomEls.length > 0) {
          masterTl.fromTo(
            bottomEls,
            { y: 10, opacity: 0 },
            {
              y: 0,
              opacity: 1,
              duration: 0.7,
              ease: "expo.out",
              clearProps: "transform,opacity",
            },
            0.58
          );
        }
      };

      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(runChoreography);
      } else {
        runChoreography();
      }

      // Scroll-driven 3D coin rotation + architectural gutter pointers
      if (heroStageRef.current) {
        gsap.to(scrollSpinRef, {
          current: 1.4,
          ease: "none",
          scrollTrigger: {
            trigger: heroStageRef.current,
            start: "top top",
            end: "bottom top",
            scrub: 0.5,
          },
        });
      }

      if (heroFrameRef.current && leftPointerRef.current && rightPointerRef.current) {
        gsap.to([leftPointerRef.current, rightPointerRef.current], {
          y: 260,
          ease: "none",
          scrollTrigger: {
            trigger: heroFrameRef.current,
            start: "top top",
            end: "bottom top",
            scrub: 0.3,
          },
        });
      }

      // Dark Olive Sticky Scroll Stage: progress bar + alternating left/right blocks
      if (manifestoBlockRef.current && progressLineRef.current) {
        gsap.fromTo(
          progressLineRef.current,
          { scaleX: 0, transformOrigin: "left center" },
          {
            scaleX: 1,
            ease: "none",
            scrollTrigger: {
              trigger: manifestoBlockRef.current,
              start: "top top",
              end: "bottom bottom",
              scrub: 0.3,
            },
          }
        );
      }

      if (manifestoBlockRef.current) {
        const leftBlocks =
          manifestoBlockRef.current.querySelectorAll<HTMLElement>(
            '[data-stage-side="left"]'
          );
        const rightBlocks =
          manifestoBlockRef.current.querySelectorAll<HTMLElement>(
            '[data-stage-side="right"]'
          );

        const mm = gsap.matchMedia();
        mm.add("(min-width: 1024px)", () => {
          leftBlocks.forEach((card) => {
            gsap.fromTo(
              card,
              { x: -90, opacity: 0, rotate: -1.5 },
              {
                x: 0,
                opacity: 1,
                rotate: 0,
                ease: "power2.out",
                scrollTrigger: {
                  trigger: card,
                  start: "top 88%",
                  end: "top 45%",
                  scrub: 0.6,
                },
              }
            );
          });

          rightBlocks.forEach((card) => {
            gsap.fromTo(
              card,
              { x: 90, opacity: 0, rotate: 1.5 },
              {
                x: 0,
                opacity: 1,
                rotate: 0,
                ease: "power2.out",
                scrollTrigger: {
                  trigger: card,
                  start: "top 88%",
                  end: "top 45%",
                  scrub: 0.6,
                },
              }
            );
          });
        });

        mm.add("(max-width: 1023px)", () => {
          [...leftBlocks, ...rightBlocks].forEach((card) => {
            gsap.fromTo(
              card,
              { y: 20, opacity: 0 },
              {
                y: 0,
                opacity: 1,
                duration: 0.55,
                ease: "power3.out",
                clearProps: "transform,opacity",
                scrollTrigger: {
                  trigger: card,
                  start: "top 88%",
                  once: true,
                },
              }
            );
          });
        });
      }

      return () => {
        cancelled = true;
        masterTl?.kill();
      };
    },
    { scope: rootRef }
  );

  return (
    <div ref={rootRef} className="bg-[#FFFFFF] text-[#16230F] overflow-x-clip font-sans pt-[68px]">
      {/* 1. Sticky Spade-Style White Navbar + Mobile Drawer */}
      <header className="fixed top-0 left-0 right-0 z-40 bg-white/95 backdrop-blur-md border-b border-[#16230F]/10 h-[68px] px-4 sm:px-8 flex items-center justify-between gap-2">
        <a
          href="#"
          className="inline-flex items-center min-h-[44px] focus-visible:outline-none"
        >
          <SikkaLogo size={28} showWordmark />
        </a>

        <nav aria-label="Primary Navigation" className="hidden md:flex items-center gap-8">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.label}
              href={item.href}
              className="text-[13px] font-medium text-[#2A3823] hover:text-[#16230F] transition-colors py-2"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
          <a
            href="/app"
            className="bg-[#192811] hover:bg-[#253B1A] text-[#F5FCEB] text-[12px] sm:text-[13px] font-medium px-3.5 sm:px-4 min-h-[40px] inline-flex items-center justify-center rounded-[7px] transition-colors whitespace-nowrap"
          >
            Open App
          </a>
          <button
            type="button"
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            className="md:hidden inline-flex items-center justify-center w-11 h-11 rounded-[6px] border border-[#16230F]/12 text-[#16230F] hover:bg-[#F4F6F0] transition-colors cursor-pointer"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <nav
            aria-label="Mobile Navigation"
            className="md:hidden absolute top-[68px] inset-x-0 z-50 bg-[#FFFFFF] border-y border-[#16230F]/10 shadow-lg px-5 py-3 flex flex-col"
          >
            {NAV_ITEMS.map((item) => (
              <a
                key={item.label}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className="min-h-[44px] flex items-center text-[15px] font-medium text-[#16230F] border-b border-[#16230F]/[0.06] last:border-b-0"
              >
                {item.label}
              </a>
            ))}
          </nav>
        )}
      </header>

      {/* 3. Architectural Ruler Gutters + Pale Pistachio Hero Stage */}
      <div ref={heroFrameRef} className="relative bg-[#FFFFFF] px-5 sm:px-8 pb-6">
        {/* Left Ruler Gutter */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute left-0 top-0 bottom-6 w-5 sm:w-8 overflow-hidden"
          style={{
            backgroundImage: RULER_BG_LEFT,
            backgroundRepeat: "repeat-y",
            backgroundPosition: "left top",
          }}
        >
          <div
            ref={leftPointerRef}
            className="absolute left-0 top-20 w-0 h-0 border-y-[4px] border-y-transparent border-l-[6px] border-l-[#16230F]"
          />
        </div>

        {/* Right Ruler Gutter */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute right-0 top-0 bottom-6 w-5 sm:w-8 overflow-hidden"
          style={{
            backgroundImage: RULER_BG_RIGHT,
            backgroundRepeat: "repeat-y",
            backgroundPosition: "right top",
          }}
        >
          <div
            ref={rightPointerRef}
            className="absolute right-0 top-20 w-0 h-0 border-y-[4px] border-y-transparent border-r-[6px] border-r-[#16230F]"
          />
        </div>

        {/* Inner Rounded Pistachio Hero Canvas — Clean Left/Right Conversion Stage */}
        <section
          ref={heroStageRef}
          className="bg-[#F5FCEB] rounded-[14px] px-5 sm:px-10 lg:px-14 pt-10 sm:pt-14 pb-12 sm:pb-14 relative overflow-hidden"
        >
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-16 items-center">
            {/* LEFT COLUMN: Bigger Bold Headline, Phone-First Conversion */}
            <div className="lg:col-span-6 flex flex-col items-start text-left relative z-10">
              <h1
                ref={headlineRef}
                className="opacity-0 font-display text-[clamp(3.15rem,5.8vw,5.25rem)] font-semibold tracking-[-0.04em] leading-[1.0] text-[#16230F]"
              >
                <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative mr-[0.22em]">
                  <span
                    aria-hidden="true"
                    data-pr-ghost="curated"
                    className="pointer-events-none absolute inset-0 -z-10 text-[#A3D955] inline-block"
                  >
                    Curated
                  </span>
                  <span data-pr-ink="curated" className="inline-block">
                    Curated
                  </span>
                </span>
                <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative mr-[0.22em]">
                  <span
                    aria-hidden="true"
                    data-pr-ghost="baskets"
                    className="pointer-events-none absolute inset-0 -z-10 text-[#A3D955] inline-block"
                  >
                    baskets
                  </span>
                  <span data-pr-ink="baskets" className="inline-block">
                    baskets
                  </span>
                </span>
                <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative">
                  <span data-pr-ink="amp" className="inline-block text-[#5F7A1E]">
                    &amp;
                  </span>
                </span>
                <br />
                <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative mr-[0.22em]">
                  <span
                    aria-hidden="true"
                    data-pr-ghost="personalized"
                    className="pointer-events-none absolute inset-0 -z-10 text-[#A3D955] inline-block"
                  >
                    personalized
                  </span>
                  <span data-pr-ink="personalized" className="inline-block">
                    personalized
                  </span>
                </span>
                <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative">
                  <span
                    aria-hidden="true"
                    data-pr-ghost="wealth"
                    className="pointer-events-none absolute inset-0 -z-10 text-[#A3D955] inline-block"
                  >
                    wealth
                  </span>
                  <span data-pr-ink="wealth" className="inline-block">
                    wealth
                  </span>
                </span>
              </h1>

              <p
                ref={subtitleRef}
                className="max-w-xl text-[16px] sm:text-[18px] text-[#2D3B26] leading-[1.6] mt-5"
              >
                Disciplined asset allocation across 3 auto-rebalanced baskets or a 1-of-1 portfolio, held directly in your own Demat, with tax-loss harvesting and calculators inside the app.
              </p>

              {/* INDmoney-style Phone-First Entry + 3-Minute Promise */}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const clean = phoneInput.replace(/\D/g, "").slice(-10);
                  window.location.href = clean ? `/app?phone=${clean}` : "/app";
                }}
                className="mt-6 w-full max-w-lg flex flex-col sm:flex-row gap-2.5"
              >
                <div className="flex-1 flex items-center bg-[#FFFFFF] border border-[#16230F]/20 rounded-[8px] px-3.5 min-h-[48px] focus-within:border-[#16230F] focus-within:ring-2 focus-within:ring-[#16230F]/20">
                  <span className="text-[14px] font-semibold text-[#4E5C48] pr-2.5 border-r border-[#16230F]/15 tabular-nums">
                    +91
                  </span>
                  <input
                    type="tel"
                    inputMode="numeric"
                    maxLength={10}
                    value={phoneInput}
                    onChange={(e) => setPhoneInput(e.target.value.replace(/\D/g, ""))}
                    placeholder="Enter 10-digit mobile number"
                    aria-label="Mobile number"
                    className="w-full pl-3 text-[14px] text-[#16230F] placeholder:text-[#6B7863] bg-transparent focus-visible:outline-none tabular-nums"
                  />
                </div>
                <button
                  type="submit"
                  className="bg-[#1A2912] hover:bg-[#253B1A] text-[#F5FCEB] text-[14px] font-semibold px-6 min-h-[48px] inline-flex items-center justify-center gap-2 rounded-[8px] transition-colors cursor-pointer whitespace-nowrap"
                >
                  <span>Open in 3 minutes</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </form>

              {/* Novelty-style Wealth Check + Univest-style Preview 3 Free Ideas */}
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <a
                  ref={ctaRef}
                  href="/app"
                  className="bg-[#FFFFFF] hover:bg-[#EEF5E3] border border-[#16230F]/20 text-[#16230F] text-[13px] font-semibold px-4 min-h-[42px] inline-flex items-center justify-center gap-1.5 rounded-[7px] transition-colors"
                >
                  <span>See your Wealth Check first</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </a>
                <button
                  type="button"
                  onClick={() => setPreviewIdeasOpen(true)}
                  className="text-[13px] font-semibold text-[#192811] hover:text-[#3A5622] px-3 min-h-[42px] inline-flex items-center gap-1.5 underline underline-offset-4 cursor-pointer"
                >
                  <Sparkles className="w-3.5 h-3.5 text-[#C58B4B]" />
                  <span>Preview 3 free ideas</span>
                </button>
                <button
                  type="button"
                  onClick={() => setFraudNoticeOpen(true)}
                  className="text-[12px] font-medium text-[#5B6B54] hover:text-[#16230F] px-2 min-h-[42px] inline-flex items-center gap-1 cursor-pointer"
                >
                  <AlertTriangle className="w-3.5 h-3.5 text-[#C58B4B]" />
                  <span>Fraud warning</span>
                </button>
              </div>
            </div>

            {/* RIGHT COLUMN: Bigger, Prominent Portfolio Engine & Target Allocation Showcase (No Coin) */}
            <div
              onMouseEnter={() => setCardsHovered(true)}
              onMouseLeave={() => setCardsHovered(false)}
              className="lg:col-span-6 flex flex-col gap-4 w-full relative z-20"
            >
              {/* Top Engine Header + Interactive Pillar Switcher */}
              <div
                ref={leftCard1Ref}
                className="bg-[#FFFFFF] border border-[#16230F]/15 rounded-[12px] p-5 sm:p-6 shadow-[0_14px_38px_rgba(22,35,15,0.06)]"
              >
                <div ref={leftCard1ContentRef} className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="font-display text-[22px] sm:text-[26px] font-semibold text-[#16230F] tracking-[-0.02em]">
                      {activePillar.title}
                    </div>
                    <div className="text-[12px] text-[#5B6B54] mt-0.5">
                      {activePillar.tagline}
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {HERO_PILLARS.map((p, idx) => {
                      const active = idx === pillarIdx;
                      return (
                        <button
                          key={p.key}
                          type="button"
                          onClick={() => setPillarIdx(idx)}
                          className={`px-3 py-1.5 rounded-[6px] text-[12px] font-semibold tracking-[0.02em] transition-colors cursor-pointer ${
                            active
                              ? "bg-[#192811] text-[#B8E970]"
                              : "bg-[#F5FCEB] text-[#3B4C32] border border-[#16230F]/10 hover:bg-[#EAEFE2]"
                          }`}
                        >
                          {p.short}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>

              {/* Card 2: Backtest Performance (for Shield/Core/Edge) OR Custom Architecture (for 1-of-1) */}
              <div
                ref={leftCard2Ref}
                className="bg-[#FFFFFF] border border-[#16230F]/15 rounded-[12px] p-5 sm:p-6 shadow-[0_14px_38px_rgba(22,35,15,0.06)] tabular-nums"
              >
                <div ref={leftCard2ContentRef}>
                  {isOneOfOne ? (
                    <div className="space-y-4">
                      <div>
                        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EEF6DE] border border-[#16230F]/10 px-2.5 py-0.5 text-[11px] font-semibold text-[#192811]">
                          <Sparkles className="w-3 h-3 text-[#5F7A1E]" />
                          Bespoke Portfolio Synthesis
                        </span>
                        <h3 className="mt-2.5 font-display text-[20px] font-semibold text-[#16230F] leading-snug">
                          Zero shared templates. Your own live backtest.
                        </h3>
                        <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#4E5C48]">
                          Unlike Shield, Core, or Edge, a 1-of-1 portfolio has no pre-canned historical curve. After your 7-question mandate, our engine constructs and simulates your custom universe from NSE/BSE Bhavcopy history around your tax lots, ESOP exclusions, and capital.
                        </p>
                      </div>

                      <div className="grid grid-cols-3 gap-2">
                        {[
                          { step: "01", label: "7-Question Profile" },
                          { step: "02", label: "Custom Constraints" },
                          { step: "03", label: "Personal Backtest" },
                        ].map((item) => (
                          <div key={item.step} className="bg-[#F5FCEB] border border-[#16230F]/10 rounded-[8px] px-3 py-2.5">
                            <div className="text-[10px] font-semibold text-[#5F7A1E] tabular-nums">{item.step}</div>
                            <div className="text-[12px] font-semibold text-[#16230F] mt-0.5 leading-tight">{item.label}</div>
                          </div>
                        ))}
                      </div>

                      <div className="pt-3 border-t border-[#16230F]/10 flex items-center justify-between text-[11.5px] text-[#5B6B54]">
                        <span>Drift &amp; Sec 112A lot-aware</span>
                        <span>Direct CDSL / NSDL Demat</span>
                      </div>
                    </div>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[12px] font-medium text-[#5B6B54]">
                          Bhavcopy backtest vs Nifty 50 (after Indian frictions)
                        </span>
                        <div className="flex items-center gap-1 bg-[#F5FCEB] border border-[#16230F]/10 rounded-[7px] p-0.5">
                          {TIMEFRAMES.map((tf) => {
                            const activeTf = tf === timeframe;
                            return (
                              <button
                                key={tf}
                                type="button"
                                onClick={() => setTimeframe(tf)}
                                className={`px-2.5 py-1 rounded-[5px] text-[11px] font-semibold transition-colors cursor-pointer ${
                                  activeTf
                                    ? "bg-[#192811] text-[#B8E970]"
                                    : "text-[#3B4C32] hover:bg-[#16230F]/10"
                                }`}
                              >
                                {tf}
                              </button>
                            );
                          })}
                        </div>
                      </div>

                      {/* Key Backtest Metrics — Strictly from Bhavcopy/Parquet PIT engine */}
                      <div className="mt-3.5 grid grid-cols-4 gap-2 border-b border-[#16230F]/10 pb-3">
                        <div>
                          <div className="text-[11px] font-medium text-[#5B6B54]">
                            {activePillar.short} CAGR
                          </div>
                          <div className="text-[18px] sm:text-[20px] font-semibold text-[#16230F] mt-0.5">
                            {liveWin?.cagr_pct != null ? `${liveWin.cagr_pct.toFixed(1)}%` : basketsLoading ? "…" : "—"}
                          </div>
                        </div>
                        <div>
                          <div className="text-[11px] font-medium text-[#5B6B54]">
                            Nifty 50
                          </div>
                          <div className="text-[16px] sm:text-[18px] font-semibold text-[#5B6B54] mt-0.5">
                            {liveWin?.benchmark_cagr_pct != null ? `${liveWin.benchmark_cagr_pct.toFixed(1)}%` : basketsLoading ? "…" : "—"}
                          </div>
                        </div>
                        <div>
                          <div className="text-[11px] font-medium text-[#5B6B54]">
                            Alpha
                          </div>
                          <div className="text-[16px] sm:text-[18px] font-semibold text-[#0B8A5E] mt-0.5">
                            {liveWin?.alpha_vs_nifty50_pct != null
                              ? `${liveWin.alpha_vs_nifty50_pct >= 0 ? "+" : ""}${liveWin.alpha_vs_nifty50_pct.toFixed(1)}%`
                              : basketsLoading ? "…" : "—"}
                          </div>
                        </div>
                        <div>
                          <div className="text-[11px] font-medium text-[#5B6B54]">
                            Max DD
                          </div>
                          <div className="text-[16px] sm:text-[18px] font-semibold text-[#9B4D1A] mt-0.5">
                            {liveWin?.max_drawdown_pct != null ? `${liveWin.max_drawdown_pct.toFixed(1)}%` : basketsLoading ? "…" : "—"}
                          </div>
                        </div>
                      </div>

                      {/* Backtest SVG Curve */}
                      <div className="mt-3">
                        {heroChart.basketPath ? (
                          <svg
                            viewBox="0 0 420 112"
                            className="w-full h-[112px] overflow-visible"
                            role="img"
                            aria-label={`${activePillar.short} ${timeframe} backtest vs Nifty 50`}
                          >
                            <defs>
                              <linearGradient id="heroBasketFill" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="0%" stopColor="#192811" stopOpacity="0.16" />
                                <stop offset="100%" stopColor="#192811" stopOpacity="0" />
                              </linearGradient>
                            </defs>
                            {heroChart.areaPath && (
                              <path d={heroChart.areaPath} fill="url(#heroBasketFill)" />
                            )}
                            {heroChart.benchPath && (
                              <path
                                d={heroChart.benchPath}
                                fill="none"
                                stroke="#C58B4B"
                                strokeWidth="1.75"
                                strokeDasharray="4 4"
                              />
                            )}
                            {heroChart.basketPath && (
                              <path
                                d={heroChart.basketPath}
                                fill="none"
                                stroke="#192811"
                                strokeWidth="2.5"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                              />
                            )}
                          </svg>
                        ) : (
                          <div className="h-[112px] rounded-[8px] bg-[#F5FCEB]/60 flex items-center justify-center text-[12px] text-[#5B6B54]">
                            {basketsLoading ? "Loading Bhavcopy simulation…" : "Backtest unavailable for selected window"}
                          </div>
                        )}
                        <div className="flex items-center justify-between text-[11px] text-[#5B6B54] mt-1">
                          <span>{liveWin?.chart?.dates?.[0] ?? ""}</span>
                          <span className="flex items-center gap-3">
                            <span className="inline-flex items-center gap-1">
                              <span className="w-2.5 h-0.5 bg-[#192811] inline-block" /> {activePillar.short}
                            </span>
                            <span className="inline-flex items-center gap-1">
                              <span className="w-2.5 h-0.5 bg-[#C58B4B] inline-block" /> Nifty 50
                            </span>
                          </span>
                          <span>{liveWin?.chart?.dates?.[liveWin.chart.dates.length - 1] ?? ""}</span>
                        </div>
                      </div>

                      {/* Real Top Sector Allocation Strip */}
                      <div className="mt-4 pt-3.5 border-t border-[#16230F]/10 space-y-2">
                        <div className="flex items-center justify-between text-[12px] font-medium text-[#5B6B54]">
                          <span>Top sector weights</span>
                          <span className="truncate max-w-[55%]">
                            {liveSpec?.rebalance_rules?.trigger || "Quarterly / drift check"}
                          </span>
                        </div>
                        <div className="grid grid-cols-3 gap-2.5">
                          {(topSectors.length > 0 ? topSectors : [{ sector: "Loading…", weight_pct: 0 }, { sector: "—", weight_pct: 0 }, { sector: "—", weight_pct: 0 }]).map((sec, idx) => (
                            <div key={`${sec.sector}-${idx}`} className="bg-[#F5FCEB] rounded-[8px] px-3 py-2">
                              <div className="text-[11px] font-medium text-[#5B6B54] truncate">
                                {sec.sector}
                              </div>
                              <div className="text-[15px] font-semibold text-[#16230F] mt-0.5">
                                {sec.weight_pct > 0 ? `${sec.weight_pct.toFixed(1)}%` : "—"}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </>
                  )}
                </div>
              </div>

              {/* Execution & Rebalance Card — Clickable to launch exact Pipeline */}
              <button
                type="button"
                onClick={() => openPillarPipeline(activePillar.key)}
                ref={rightCardRef as unknown as React.RefObject<HTMLButtonElement>}
                className="w-full text-left bg-[#192811] hover:bg-[#223618] text-[#F5FCEB] rounded-[12px] px-5 sm:px-6 py-4 flex items-center justify-between gap-4 shadow-[0_14px_38px_rgba(22,35,15,0.12)] transition-colors cursor-pointer"
              >
                <div className="min-w-0">
                  <div className="text-[14px] sm:text-[15px] font-semibold truncate">
                    {activePillar.rightTitle}
                  </div>
                  <div className="text-[12px] text-[#B8E970]/85 mt-0.5 flex items-center gap-1.5">
                    <span>
                      {isOneOfOne
                        ? "Start 7-Question Personalized Assessment →"
                        : `Inspect ${activePillar.short} sectors, rebalance rules & pricing →`}
                    </span>
                  </div>
                </div>
                <div
                  ref={liveAmountRef}
                  className="text-[18px] sm:text-[22px] font-semibold tracking-[-0.02em] text-[#B8E970] tabular-nums whitespace-nowrap shrink-0 flex items-center gap-1.5"
                >
                  {isOneOfOne ? (
                    <>
                      <span>Start</span>
                      <ArrowRight className="w-5 h-5" />
                    </>
                  ) : liveWin?.cagr_pct != null ? (
                    <span>{liveWin.cagr_pct.toFixed(1)}% CAGR</span>
                  ) : (
                    <ArrowRight className="w-5 h-5" />
                  )}
                </div>
              </button>
            </div>
          </div>
        </section>

        {/* Univest-style Preview 3 Free Ideas Modal */}
        <BasketPipelineModal
          basketId={activePipelineBasket}
          onClose={() => setActivePipelineBasket(null)}
        />
        {previewIdeasOpen && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="3 Curated Basket Ideas"
            data-lenis-prevent
            onWheel={(e) => e.stopPropagation()}
            onClick={(e) => {
              if (e.target === e.currentTarget) setPreviewIdeasOpen(false);
            }}
            className="fixed inset-0 z-50 bg-[#16230F]/50 backdrop-blur-sm overflow-y-auto overscroll-contain flex items-center justify-center p-4"
          >
            <div className="bg-[#FFFFFF] border border-[#16230F]/15 rounded-[16px] max-w-lg w-full p-6 shadow-2xl max-h-[88vh] overflow-y-auto overscroll-contain">
              <div className="flex items-center justify-between">
                <h3 className="font-display text-2xl font-semibold text-[#16230F]">
                  3 Curated Baskets
                </h3>
                <button
                  type="button"
                  onClick={() => setPreviewIdeasOpen(false)}
                  aria-label="Close preview"
                  className="w-9 h-9 rounded-full border border-[#16230F]/15 flex items-center justify-center text-[#16230F] cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              <div className="mt-4 space-y-3 text-[13px]">
                {(["SHIELD", "CORE", "EDGE"] as const).map((bid, i) => {
                  const spec = liveBaskets[bid];
                  const cagr = spec?.backtest_windows?.["3Y"]?.cagr_pct;
                  const cleanTitle = bid === "SHIELD" ? "Shield" : bid === "EDGE" ? "Edge" : "Core";
                  return (
                    <button
                      key={bid}
                      type="button"
                      onClick={() => {
                        setPreviewIdeasOpen(false);
                        setActivePipelineBasket(bid);
                      }}
                      className="w-full text-left p-3.5 rounded-[10px] bg-[#F5FCEB] hover:bg-[#E7F4D3] border border-[#16230F]/10 transition-colors cursor-pointer"
                    >
                      <div className="flex items-center justify-between font-semibold text-[#16230F]">
                        <span>
                          {i + 1}. {cleanTitle}
                          {cagr != null ? ` · ${cagr.toFixed(1)}% 3Y CAGR` : ""}
                        </span>
                        <ArrowRight className="w-4 h-4 shrink-0" />
                      </div>
                      <div className="text-[#4E5C48] mt-1">
                        {spec?.rebalance_rules?.trigger || "Quarterly drift rebalance"}
                        {spec?.hints?.[0] ? ` · ${spec.hints[0]}` : ""}
                      </div>
                    </button>
                  );
                })}
              </div>
              <div className="mt-5 flex items-center justify-between gap-3">
                <span className="text-[11px] text-[#5B6B54]">Simulated on historical NSE/BSE Bhavcopy data after Indian frictions.</span>
                <a
                  href="/app"
                  className="bg-[#192811] text-[#F5FCEB] text-[13px] font-semibold px-4 py-2.5 rounded-[8px] whitespace-nowrap"
                >
                  Open App →
                </a>
              </div>
            </div>
          </div>
        )}

        {/* Capitalmind-style Fraud & Scam Warning Modal */}
        {fraudNoticeOpen && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Fraud and Scam Notice"
            data-lenis-prevent
            onWheel={(e) => e.stopPropagation()}
            onClick={(e) => {
              if (e.target === e.currentTarget) setFraudNoticeOpen(false);
            }}
            className="fixed inset-0 z-50 bg-[#16230F]/50 backdrop-blur-sm overflow-y-auto overscroll-contain flex items-center justify-center p-4"
          >
            <div className="bg-[#FFFFFF] border border-[#16230F]/15 rounded-[16px] max-w-md w-full p-6 shadow-2xl">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-[#9B4D1A] font-semibold text-[13px]">
                  <AlertTriangle className="w-4 h-4" />
                  <span>Investor Fraud Warning</span>
                </div>
                <button
                  type="button"
                  onClick={() => setFraudNoticeOpen(false)}
                  aria-label="Close warning"
                  className="w-9 h-9 rounded-full border border-[#16230F]/15 flex items-center justify-center text-[#16230F] cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              <p className="mt-3 text-[13px] leading-relaxed text-[#2D3B26]">
                SikkaWealth never asks you to transfer funds into personal bank accounts, WhatsApp/Telegram groups, or unofficial UPI IDs. Your equity and ETFs always stay in your own Demat account.
              </p>
              <button
                type="button"
                onClick={() => setFraudNoticeOpen(false)}
                className="mt-4 w-full bg-[#192811] text-[#F5FCEB] text-[13px] font-semibold py-2.5 rounded-[8px] cursor-pointer"
              >
                I understand
              </button>
            </div>
          </div>
        )}
      </div>

      {/* 4B. Goldsand Continuous Sentence Scroll */}
      <ManifestoScroll />

      {/* 4C. Spade Dark-Green Sticky Left/Right Scroll Stage: Sec 112A Tax-Loss Harvesting */}
      <section
        ref={manifestoBlockRef}
        data-testid="dark-green-infinite-section"
        className="mx-5 sm:mx-8 my-4 rounded-[14px] bg-[#192811] relative overflow-x-clip flex flex-col justify-between"
      >
        <div className="relative lg:min-h-[260vh] pb-16 lg:pb-0">
          {/* Sticky Center Headline */}
          <div className="py-14 sm:py-20 lg:py-0 lg:h-screen lg:sticky lg:top-0 flex flex-col items-center justify-center px-6 z-10 pointer-events-none">
            <p className="max-w-2xl text-center font-display text-[clamp(2rem,4.2vw,3.4rem)] font-medium tracking-[-0.035em] leading-[1.1]">
              <span className="text-[#FFFFFF]">
                Keep more of every rupee{" "}
              </span>
              <span className="text-[#B8E970]">
                through tax-lot harvesting.
              </span>
            </p>
            <div className="w-40 h-[2px] bg-white/10 mt-8 overflow-hidden">
              <div
                ref={progressLineRef}
                className="w-full h-full bg-[#B8E970]"
              />
            </div>
          </div>

          {/* Alternating Left & Right Architectural Blocks */}
          <div className="px-6 flex flex-col items-center gap-6 lg:block">
            {SCROLL_STAGE_BLOCKS.map((block) => (
              <div
                key={block.num}
                data-stage-side={block.side}
                className={`w-full max-w-[320px] lg:w-[290px] xl:w-[320px] lg:absolute ${block.posClass} z-20 rounded-[8px] p-5 text-left shadow-[0_20px_50px_rgba(0,0,0,0.3)] ${
                  block.highlight
                    ? "bg-[#B8E970] text-[#16230F] border border-[#B8E970]"
                    : "bg-[#213318]/92 backdrop-blur-sm border border-[#B8E970]/20 text-[#F5FCEB]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  {block.highlight ? (
                    <span className="bg-[#16230F] text-[#B8E970] px-2 py-0.5 rounded-[3px] text-[10px] font-semibold tracking-[0.04em] tabular-nums">
                      {block.num}
                    </span>
                  ) : (
                    <span className="text-[11px] font-medium text-[#8FA882] tabular-nums">
                      {block.num}
                    </span>
                  )}
                  <span
                    className={`text-[12px] font-semibold tabular-nums ${
                      block.highlight ? "text-[#16230F]" : "text-[#B8E970]"
                    }`}
                  >
                    {block.metric}
                  </span>
                </div>

                <h4
                  className={`mt-2.5 text-[14px] font-semibold ${
                    block.highlight ? "text-[#16230F]" : "text-[#FFFFFF]"
                  }`}
                >
                  {block.title}
                </h4>

                <p
                  className={`mt-2 text-[13px] leading-[1.5] ${
                    block.highlight ? "text-[#16230F]/90" : "text-[#D4E2CC]"
                  }`}
                >
                  {block.body}
                </p>

                <div
                  className={`mt-4 pt-3 border-t text-[11px] font-medium tabular-nums ${
                    block.highlight
                      ? "border-[#16230F]/15 text-[#16230F]/80"
                      : "border-white/10 text-[#9DB391]"
                  }`}
                >
                  {block.footer}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Seamless Bottom Infinite Marquee Strip */}
        <div className="relative z-20 border-t border-white/10 py-4 overflow-hidden">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-y-0 left-0 w-16 sm:w-28 z-10 bg-gradient-to-r from-[#192811] to-transparent"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-y-0 right-0 w-16 sm:w-28 z-10 bg-gradient-to-l from-[#192811] to-transparent"
          />

          <div
            data-testid="infinite-marquee-track"
            className="flex w-max gap-8 animate-[spadeMarquee_28s_linear_infinite] hover:[animation-play-state:paused] motion-reduce:animate-none"
          >
            {[0, 1].map((dupIdx) => (
              <div key={dupIdx} className="flex items-center gap-8 shrink-0">
                {INFINITE_MARQUEE_ITEMS.map((label) => (
                  <div
                    key={`${dupIdx}-${label}`}
                    className="flex items-center gap-2.5 text-[11px] font-medium tracking-[0.08em] uppercase text-[#DCE8D3] tabular-nums whitespace-nowrap"
                  >
                    <span className="w-1.5 h-1.5 rounded-full bg-[#B8E970] shrink-0" />
                    <span>{label}</span>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}

export default HeroSection;
