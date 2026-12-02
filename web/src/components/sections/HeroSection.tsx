"use client";

import { useEffect, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { useGSAP } from "@gsap/react";
import { Menu, X } from "lucide-react";
import { ManifestoScroll } from "@/components/ManifestoScroll";
import type { CoinEntranceState } from "@/components/SpadeRupeeCoin3D";
import { gsap, registerGsap } from "@/lib/gsap";

const HERO_PILLARS = [
  {
    key: "CORE",
    short: "CORE",
    id: "SIKKA-CORE-2026",
    labels: ["CORE EQUITY", "SOVEREIGN GOLD", "SHORT DEBT"] as const,
    weights: [55, 25, 20] as const,
    footer: "REBALANCE: ±3.5% DRIFT · SEC 112A",
    rightTitle: "Auto-Rebalance · CORE",
    amount: 18400,
  },
  {
    key: "SHIELD",
    short: "SHIELD",
    id: "SIKKA-SHIELD-2026",
    labels: ["SHORT DEBT", "LOW-VOL EQUITY", "SOVEREIGN GOLD"] as const,
    weights: [45, 30, 25] as const,
    footer: "REBALANCE: QUARTERLY · MAX DD -6.5%",
    rightTitle: "Drift Check · SHIELD",
    amount: 11200,
  },
  {
    key: "EDGE",
    short: "EDGE",
    id: "SIKKA-EDGE-2026",
    labels: ["MOMENTUM", "BREAKOUT", "LIQUID CASH"] as const,
    weights: [65, 25, 10] as const,
    footer: "REBALANCE: REGIME SHIFT · 2FA CONSENT",
    rightTitle: "Rotation · EDGE",
    amount: 24600,
  },
  {
    key: "1OF1",
    short: "1-of-1",
    id: "SIKKA-PERS-1OF1",
    labels: ["CUSTOM EQUITY", "SOVEREIGN GOLD", "SHORT DEBT"] as const,
    weights: [60, 20, 20] as const,
    footer: "REBALANCE: ±2.5% DRIFT · SEC 112A",
    rightTitle: "Custom Rebalance · 1-of-1",
    amount: 16850,
  },
] as const;

const SpadeRupeeCoin3D = dynamic(
  () => import("@/components/SpadeRupeeCoin3D"),
  { ssr: false }
);

const NAV_ITEMS = [
  { label: "Baskets", href: "#baskets" },
  { label: "Personalized", href: "#studio" },
  { label: "Custody", href: "#advantage" },
  { label: "Simulator", href: "#studio" },
  { label: "FAQ", href: "#faq" },
] as const;

const BROKERS_AND_DEPOSITORIES = [
  "ZERODHA",
  "DHAN",
  "ANGEL ONE",
  "UPSTOX",
  "NSE",
  "BSE",
  "CDSL",
  "NSDL",
] as const;

const INFINITE_MARQUEE_ITEMS = [
  "SIKKA SHIELD · 11.2%",
  "SIKKA CORE · 18.4%",
  "SIKKA EDGE · 24.6%",
  "1-OF-1 PERSONALIZED REBALANCER",
  "DIRECT DEMAT · CDSL & NSDL",
  "ZERO EXIT LOAD",
] as const;

const SCROLL_STAGE_BLOCKS = [
  {
    side: "left" as const,
    posClass: "lg:top-[18%] lg:left-6 xl:left-12",
    num: "01",
    tag: "SIKKA SHIELD · STATIC BASKET 01",
    metric: "+11.2% Target CAGR",
    body: "Low-volatility debt, gold & large-cap basket built to protect downside with automatic quarterly drift checks.",
    footer: "MAX DRAWDOWN GUARDRAIL · -6.5%",
    highlight: false,
  },
  {
    side: "right" as const,
    posClass: "lg:top-[38%] lg:right-6 xl:right-12",
    num: "02",
    tag: "SIKKA CORE · STATIC BASKET 02",
    metric: "+18.4% Target CAGR",
    body: "High-ROCE Indian compounders engineered for steady long-term wealth creation—held directly in your Demat.",
    footer: "REBALANCE CADENCE · QUARTERLY / ±3.5% DRIFT",
    highlight: false,
  },
  {
    side: "left" as const,
    posClass: "lg:top-[58%] lg:left-6 xl:left-12",
    num: "03",
    tag: "SIKKA EDGE · STATIC BASKET 03",
    metric: "+24.6% Target CAGR",
    body: "Rules-based momentum rotation that captures market leaders and exits laggards automatically on regime shifts.",
    footer: "EXECUTION · 1-TAP BROKER 2FA CONSENT",
    highlight: false,
  },
  {
    side: "right" as const,
    posClass: "lg:top-[76%] lg:right-6 xl:right-12",
    num: "04 · 1-OF-1",
    tag: "PERSONALIZED ENGINE · CORE USP",
    metric: "Custom Rebalancer",
    body: "Don't fit a template? Answer 5 questions on horizon, risk & capital—we build and rebalance a portfolio exclusively around your life.",
    footer: "TAX-LOT AWARE · SEC 112A ₹1.25L HARVEST",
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
  const beatSpinRef = useRef<number>(0);
  const coinEntranceRef = useRef<CoinEntranceState>({
    y: -0.9,
    scale: 1,
    rotY: -1.15,
  });

  const [pillarIdx, setPillarIdx] = useState<number>(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);
  const [heroInView, setHeroInView] = useState<boolean>(true);
  const [cardsHovered, setCardsHovered] = useState<boolean>(false);
  const [liveAmount, setLiveAmount] = useState<number>(8200);
  const [displayWeights, setDisplayWeights] = useState<[number, number, number]>([55, 25, 20]);
  const liveAmountValRef = useRef<number>(8200);
  const weightsValRef = useRef<[number, number, number]>([55, 25, 20]);
  const hasMountedCycleRef = useRef<boolean>(false);

  const activePillar = HERO_PILLARS[pillarIdx] ?? HERO_PILLARS[0];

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

  // Smooth transition on pillar change (coin impulse spin + card crossfade + eased numbers)
  useEffect(() => {
    if (!hasMountedCycleRef.current) {
      hasMountedCycleRef.current = true;
      return;
    }

    const target = HERO_PILLARS[pillarIdx] ?? HERO_PILLARS[0];
    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced) {
      liveAmountValRef.current = target.amount;
      weightsValRef.current = [...target.weights];
      setLiveAmount(target.amount);
      setDisplayWeights([...target.weights]);
      return;
    }

    // 1. Coin full 360-deg turn so it always lands cleanly back at its 3/4 front-facing ₹ angle
    gsap.to(beatSpinRef, {
      current: beatSpinRef.current + Math.PI * 2,
      duration: 1.05,
      ease: "expo.out",
      overwrite: "auto",
    });

    // 2. Left cards calm micro-crossfade (power3.out, 4px vertical shift)
    [leftCard1ContentRef.current, leftCard2ContentRef.current].forEach((el) => {
      if (!el) return;
      gsap.fromTo(
        el,
        { y: 4, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.3, ease: "power3.out", clearProps: "transform,opacity" }
      );
    });

    // 3. Smoothly ease ₹ amount and % weights
    const startAmt = liveAmountValRef.current;
    const endAmt = target.amount;
    const startW = [...weightsValRef.current] as [number, number, number];
    const endW = [...target.weights] as [number, number, number];
    const startTime = performance.now();
    const durationMs = 520;
    let rafId = 0;

    const tick = (now: number) => {
      const t = Math.min(1, (now - startTime) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      const nextAmt = Math.round(startAmt + (endAmt - startAmt) * eased);
      const nextW: [number, number, number] = [
        Math.round(startW[0] + (endW[0] - startW[0]) * eased),
        Math.round(startW[1] + (endW[1] - startW[1]) * eased),
        Math.round(startW[2] + (endW[2] - startW[2]) * eased),
      ];
      liveAmountValRef.current = nextAmt;
      weightsValRef.current = nextW;
      setLiveAmount(nextAmt);
      setDisplayWeights(nextW);

      if (t < 1) {
        rafId = requestAnimationFrame(tick);
      } else {
        liveAmountValRef.current = endAmt;
        weightsValRef.current = endW;
        setLiveAmount(endAmt);
        setDisplayWeights(endW);
      }
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [pillarIdx]);

  useGSAP(
    () => {
      registerGsap();

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;

      if (prefersReducedMotion) {
        if (headlineRef.current) gsap.set(headlineRef.current, { autoAlpha: 1 });
        coinEntranceRef.current = { y: 0, scale: 1, rotY: -0.58 };
        setLiveAmount(18400);
        return;
      }

      let cancelled = false;
      let masterTl: gsap.core.Timeline | null = null;
      let tickRaf = 0;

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

        // 0.18s — 3D ₹ Coin restrained quarter-turn into 3/4 resting pose (expo.out)
        masterTl.to(
          coinEntranceRef.current,
          {
            y: 0,
            scale: 1,
            rotY: -0.58,
            duration: 1.1,
            ease: "expo.out",
          },
          0.18
        );

        // 0.42s, 0.52s, 0.48s — Flanking cards vertical curtain wipes (expo.out, zero rotation/bounce)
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

        if (rightCardRef.current) {
          masterTl.call(
            () => {
              const startVal = 8200;
              const endVal = 18400;
              const durationMs = 750;
              const startTime = performance.now();
              const tick = (now: number) => {
                const t = Math.min(1, (now - startTime) / durationMs);
                const eased = 1 - Math.pow(1 - t, 3);
                const val = Math.round(startVal + (endVal - startVal) * eased);
                liveAmountValRef.current = val;
                setLiveAmount(val);
                if (t < 1) {
                  tickRaf = requestAnimationFrame(tick);
                } else {
                  liveAmountValRef.current = endVal;
                  setLiveAmount(endVal);
                }
              };
              tickRaf = requestAnimationFrame(tick);
            },
            [],
            0.48
          );
        }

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
        cancelAnimationFrame(tickRaf);
        masterTl?.kill();
      };
    },
    { scope: rootRef }
  );

  return (
    <div ref={rootRef} className="bg-[#FFFFFF] text-[#16230F] overflow-x-clip font-sans">
      {/* 1. Slim Announcement Bar */}
      <a
        href="#studio"
        className="w-full bg-[#192811] text-[#F5FCEB] text-[11px] tracking-[0.08em] uppercase py-2 px-4 flex items-center justify-center gap-2.5 hover:bg-[#1F3315] transition-colors"
      >
        <span className="bg-[#B8E970] text-[#192811] font-semibold px-1.5 py-0.5 rounded-[3px] text-[10px] leading-none">
          NEW
        </span>
        <span>INTRODUCING SIKKA PERSONALIZED REBALANCER &gt;</span>
      </a>

      {/* 2. Spade-Style White Navbar + Mobile Drawer */}
      <header className="relative bg-[#FFFFFF] h-[68px] px-4 sm:px-8 flex items-center justify-between gap-2">
        <a
          href="#"
          className="font-display font-semibold tracking-[-0.03em] text-[18px] sm:text-[19px] text-[#16230F] inline-flex items-center min-h-[44px] gap-0.5"
        >
          <span>SIKKAWEALTH</span>
          <span className="text-[#8C9A2E] text-[13px] leading-none font-bold">*</span>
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
            href="#studio"
            className="bg-[#F4F6F0] hover:bg-[#EAEFE2] border border-[#16230F]/12 text-[#16230F] text-[11px] sm:text-[13px] font-medium px-2.5 sm:px-4 min-h-[40px] inline-flex items-center justify-center rounded-[6px] transition-colors whitespace-nowrap"
          >
            Get early access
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

        {/* Inner Rounded Pistachio Hero Canvas */}
        <section
          ref={heroStageRef}
          className="bg-[#F5FCEB] rounded-[12px] px-4 sm:px-6 pt-8 sm:pt-12 pb-8 relative overflow-hidden flex flex-col items-center justify-between"
        >
          {/* Giant Centered 2-Line Headline — Print-Register Semantic Word Reveal */}
          <h1
            ref={headlineRef}
            className="opacity-0 font-display text-[clamp(2.75rem,5.4vw,4.75rem)] font-medium tracking-[-0.04em] leading-[1.03] text-[#16230F] text-center max-w-4xl relative z-10"
          >
            <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative mr-[0.24em]">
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
            <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative mr-[0.24em]">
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
              <span
                data-pr-ink="amp"
                className="inline-block text-[#5F7A1E]"
              >
                &amp;
              </span>
            </span>
            <br />
            <span className="inline-block overflow-hidden align-bottom pb-[0.08em] -mb-[0.08em] relative mr-[0.24em]">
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

          {/* Centerpiece: 3D Architectural Rupee Coin + Staggered Flanking Data Cards */}
          <div className="relative w-full max-w-[960px] min-h-[280px] h-auto md:h-[325px] mt-3 md:mt-2 flex flex-col md:flex-row items-center justify-center gap-4 md:gap-0">
            {/* Left Flanking Technical Cards */}
            <div
              onMouseEnter={() => setCardsHovered(true)}
              onMouseLeave={() => setCardsHovered(false)}
              className="hidden md:flex flex-col gap-2.5 w-[245px] absolute left-2 lg:left-6 top-1/2 -translate-y-1/2 z-20"
            >
              <div
                ref={leftCard1Ref}
                className="bg-[#F5FCEB]/92 backdrop-blur-sm border border-[#16230F]/55 rounded-[4px] p-3.5 text-[11px] leading-[1.45] text-[#16230F] tabular-nums"
              >
                <div ref={leftCard1ContentRef}>
                  <div className="font-semibold tracking-[0.04em]">
                    • PORTFOLIO ENGINE
                  </div>
                  <div className="mt-0.5 text-[#2D3B26]">{activePillar.id}</div>
                </div>
              </div>

              <div
                ref={leftCard2Ref}
                className="bg-[#F5FCEB]/92 backdrop-blur-sm border border-[#16230F]/55 rounded-[4px] p-3.5 text-[11px] leading-[1.45] text-[#16230F] tabular-nums"
              >
                <div ref={leftCard2ContentRef}>
                  <div className="font-semibold tracking-[0.04em]">
                    • TARGET ALLOCATION
                  </div>
                  <div className="mt-1">
                    {activePillar.labels[0]} · {displayWeights[0]}%
                  </div>
                  <div>
                    {activePillar.labels[1]} · {displayWeights[1]}%
                  </div>
                  <div>
                    {activePillar.labels[2]} · {displayWeights[2]}%
                  </div>
                  <div className="mt-1 text-[#4E5C48]">{activePillar.footer}</div>
                </div>
              </div>

              {/* 4 Interactive Pillar Switcher Dots/Pills */}
              <div className="flex items-center gap-1.5 pt-0.5">
                {HERO_PILLARS.map((p, idx) => {
                  const active = idx === pillarIdx;
                  return (
                    <button
                      key={p.key}
                      type="button"
                      onClick={() => setPillarIdx(idx)}
                      className={`px-2 py-0.5 rounded-[3px] text-[10px] font-medium tracking-[0.02em] transition-colors cursor-pointer ${
                        active
                          ? "bg-[#192811] text-[#B8E970]"
                          : "bg-[#16230F]/[0.07] text-[#3B4C32] hover:bg-[#16230F]/15"
                      }`}
                    >
                      {p.short}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Center Architectural 3D Line-Art Rupee Coin */}
            <div
              data-testid="hero-coin-3d"
              className="w-[230px] h-[230px] sm:w-[280px] sm:h-[280px] md:w-[320px] md:h-[320px] relative z-10"
            >
              <SpadeRupeeCoin3D
                scrollSpinRef={scrollSpinRef}
                entranceRef={coinEntranceRef}
                beatSpinRef={beatSpinRef}
              />
            </div>

            {/* Right Flanking Floating Execution Card */}
            <div
              ref={rightCardRef}
              onMouseEnter={() => setCardsHovered(true)}
              onMouseLeave={() => setCardsHovered(false)}
              className="w-full max-w-[335px] md:w-auto md:min-w-[335px] md:absolute md:right-2 lg:right-6 md:top-1/2 md:-translate-y-1/2 z-20 bg-[#FFFFFF] rounded-[10px] border border-[#16230F]/[0.08] shadow-[0_14px_38px_rgba(22,35,15,0.08)] px-4 py-3.5 flex items-center justify-between gap-3 sm:gap-4"
            >
              <div className="flex items-center gap-2.5 sm:gap-3 min-w-0">
                <div className="w-[34px] h-[34px] rounded-[7px] bg-[#192811] text-[#B8E970] flex items-center justify-center shrink-0">
                  <svg
                    width="16"
                    height="16"
                    viewBox="0 0 16 16"
                    fill="none"
                    aria-hidden="true"
                  >
                    <circle
                      cx="8"
                      cy="8"
                      r="5.5"
                      stroke="currentColor"
                      strokeWidth="1.5"
                    />
                    <circle cx="8" cy="8" r="2" fill="currentColor" />
                  </svg>
                </div>
                <div className="min-w-0">
                  <div className="text-[12px] sm:text-[13px] font-medium text-[#16230F] truncate">
                    {activePillar.rightTitle}
                  </div>
                  <div className="text-[11px] text-[#5B6B54] tabular-nums whitespace-nowrap">
                    2026-12-02 09:30:14
                  </div>
                </div>
              </div>

              <div
                ref={liveAmountRef}
                className="text-[16px] sm:text-[18px] font-semibold tracking-[-0.02em] text-[#16230F] tabular-nums whitespace-nowrap shrink-0"
              >
                +₹{liveAmount.toLocaleString("en-IN")}
              </div>
            </div>

            {/* Mobile-only Compact Pillar Card & Switcher */}
            <div className="flex md:hidden flex-col gap-2.5 w-full max-w-[335px]">
              <div className="bg-[#F5FCEB]/92 border border-[#16230F]/55 rounded-[4px] p-3 text-[11px] leading-[1.45] text-[#16230F] tabular-nums">
                <div className="flex items-center justify-between font-semibold tracking-[0.04em]">
                  <span>• TARGET ALLOCATION</span>
                  <span className="text-[#4E5C48]">{activePillar.id}</span>
                </div>
                <div className="mt-1 text-[#2D3B26]">
                  {activePillar.labels[0]} {displayWeights[0]}% · {activePillar.labels[1]} {displayWeights[1]}% · {activePillar.labels[2]} {displayWeights[2]}%
                </div>
              </div>
              <div className="grid grid-cols-4 gap-1.5">
                {HERO_PILLARS.map((p, idx) => {
                  const active = idx === pillarIdx;
                  return (
                    <button
                      key={`mob-${p.key}`}
                      type="button"
                      onClick={() => setPillarIdx(idx)}
                      className={`min-h-[40px] px-2 rounded-[4px] text-[11px] font-medium transition-colors cursor-pointer ${
                        active
                          ? "bg-[#192811] text-[#B8E970]"
                          : "bg-[#16230F]/[0.07] text-[#3B4C32]"
                      }`}
                    >
                      {p.short}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Below-Coin Summary & Dark Olive CTA */}
          <div className="flex flex-col items-center relative z-10">
            <p
              ref={subtitleRef}
              className="max-w-md mx-auto text-center text-[15px] text-[#2D3B26] leading-[1.55] mt-4 md:mt-3"
            >
              SikkaWealth turns disciplined asset allocation into 3
              auto-rebalanced baskets—and 1-of-1 personalized portfolios
              executed directly in your Demat.
            </p>
            <a
              ref={ctaRef}
              href="#studio"
              className="mt-4 bg-[#1A2912] hover:bg-[#253B1A] text-[#F5FCEB] text-[13px] font-medium px-6 min-h-[44px] inline-flex items-center justify-center rounded-[6px] transition-colors"
            >
              Build my portfolio
            </a>
          </div>
        </section>
      </div>

      {/* 4A. Direct Demat Broker Strip */}
      <section className="bg-[#FFFFFF] py-14 px-6 text-center">
        <p className="text-[13px] text-[#4E5C48] mb-8">
          Direct Demat execution &amp; custody across India&apos;s leading
          brokers and depositories
        </p>
        <div className="max-w-4xl mx-auto flex flex-wrap items-center justify-center gap-x-6 sm:gap-x-12 gap-y-4 text-[15px] sm:text-[18px] font-semibold tracking-[-0.02em] text-[#16230F]/85">
          {BROKERS_AND_DEPOSITORIES.map((name) => (
            <span key={name}>{name}</span>
          ))}
        </div>
      </section>

      {/* 4B. Goldsand Continuous Sentence Scroll */}
      <ManifestoScroll />

      {/* 4C. Spade Dark-Green Sticky Left/Right Scroll Stage */}
      <section
        ref={manifestoBlockRef}
        data-testid="dark-green-infinite-section"
        className="mx-5 sm:mx-8 my-4 rounded-[14px] bg-[#192811] relative overflow-x-clip flex flex-col justify-between"
      >
        <div className="relative lg:min-h-[260vh] pb-16 lg:pb-0">
          {/* Sticky Center Headline */}
          <div className="py-14 sm:py-20 lg:py-0 lg:h-screen lg:sticky lg:top-0 flex flex-col items-center justify-center px-6 z-10 pointer-events-none">
            <span className="border border-[#B8E970]/25 bg-[#223519] text-[#B8E970] text-[11px] uppercase tracking-[0.12em] px-3 py-1 rounded-[4px] mb-6">
              THE SIKKA ARCHITECTURE
            </span>
            <p className="max-w-2xl text-center font-display text-[clamp(2rem,4.2vw,3.4rem)] font-medium tracking-[-0.035em] leading-[1.1]">
              <span className="text-[#FFFFFF]">
                Three disciplined baskets.{" "}
              </span>
              <span className="text-[#B8E970]">
                One personalized engine.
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
                key={block.tag}
                data-stage-side={block.side}
                className={`w-full max-w-[320px] lg:w-[290px] xl:w-[320px] lg:absolute ${block.posClass} z-20 rounded-[8px] p-5 text-left shadow-[0_20px_50px_rgba(0,0,0,0.3)] ${
                  block.highlight
                    ? "bg-[#B8E970] text-[#16230F] border border-[#B8E970]"
                    : "bg-[#213318]/92 backdrop-blur-sm border border-[#B8E970]/20 text-[#F5FCEB]"
                }`}
              >
                <div className="text-[10px] font-semibold tracking-[0.08em] uppercase opacity-75">
                  {block.tag}
                </div>

                <div className="mt-2.5 flex items-center justify-between gap-2">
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

                <p
                  className={`mt-3 text-[13px] leading-[1.5] ${
                    block.highlight ? "text-[#16230F]/90" : "text-[#D4E2CC]"
                  }`}
                >
                  {block.body}
                </p>

                <div
                  className={`mt-4 pt-3 border-t text-[10px] font-medium tracking-[0.06em] uppercase tabular-nums ${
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
