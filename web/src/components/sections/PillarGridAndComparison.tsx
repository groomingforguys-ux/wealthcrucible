"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, Check, SlidersHorizontal } from "lucide-react";
import BasketPipelineModal from "@/components/pipeline/BasketPipelineModal";
import { BorderBeam, SpotlightCard } from "@/components/ui/Primitives";
import type { BasketId } from "@/data/baskets";
import { fetchPublicBaskets, type PublicBasketId, type PublicBasketSpec } from "@/lib/sikkaApi";
import { Flip, gsap, registerGsap } from "@/lib/gsap";

const BASKET_TABS: { id: BasketId; apiKey: PublicBasketId; short: string; title: string; role: string; fallbackRule: string }[] = [
  { id: "core", apiKey: "CORE", short: "Stocks + ETFs", title: "Stocks + ETFs", role: "Direct Demat Equity", fallbackRule: "Quarterly / ±3.5% drift" },
  { id: "shield", apiKey: "SHIELD", short: "Direct MFs", title: "Direct Mutual Funds", role: "Zero-Commission 9-Sleeve", fallbackRule: "Cash-flow & drift check" },
];

const ORBIT_BADGES = [
  { label: "EQUITY", posClass: "top-0 left-1/2 -translate-x-1/2 -translate-y-1/2" },
  { label: "GOLD", posClass: "right-0 top-1/2 translate-x-1/2 -translate-y-1/2" },
  { label: "DEBT", posClass: "bottom-0 left-1/2 -translate-x-1/2 translate-y-1/2" },
  { label: "DEMAT", posClass: "left-0 top-1/2 -translate-x-1/2 -translate-y-1/2" },
];

const CARD3_CURVE_PATH =
  "M 4,58 C 12,56 16,52 22,53 C 28,54 32,57 38,54 C 44,51 50,45 56,47 C 62,49 66,51 72,46 C 78,41 84,38 90,40 C 96,42 100,45 106,39 C 112,33 118,28 124,30 C 130,32 134,35 140,29 C 146,23 152,20 158,22 C 164,24 168,26 174,20 C 180,14 186,15 192,16 C 198,17 204,11 210,9 C 216,7 224,8 232,6";

type UspStateKey = "questions" | "ready" | "active";
const USP_STATES: UspStateKey[] = ["questions", "ready", "active"];

function formatInrWhole(val: number): string {
  return `₹${Math.round(val).toLocaleString("en-IN")}`;
}

export function PillarGridAndComparison() {
  const sectionRef = useRef<HTMLDivElement>(null);
  const gridRef = useRef<HTMLDivElement>(null);
  const flipPillRef = useRef<HTMLSpanElement>(null);
  const flipStateRef = useRef<Flip.FlipState | null>(null);
  const card3Ref = useRef<HTMLDivElement>(null);
  const card3PathRef = useRef<SVGPathElement>(null);
  const card3RowsRef = useRef<HTMLDivElement>(null);
  const ringsRef = useRef<(HTMLDivElement | null)[]>([]);
  const orbitRingRef = useRef<HTMLDivElement>(null);
  const orbitItemRefs = useRef<(HTMLDivElement | null)[]>([]);
  const barsContainerRef = useRef<HTMLDivElement>(null);

  const [activeBasket, setActiveBasket] = useState<BasketId>("core");
  const [pipelineBasket, setPipelineBasket] = useState<PublicBasketId | null>(null);
  const [basketPaused, setBasketPaused] = useState<boolean>(false);
  const [uspStateIdx, setUspStateIdx] = useState<number>(0);
  const [uspPaused, setUspPaused] = useState<boolean>(false);
  const [card3Value, setCard3Value] = useState<number>(1864200);
  const [liveBaskets, setLiveBaskets] = useState<Record<string, PublicBasketSpec>>({});
  const card3AnimatedRef = useRef<boolean>(false);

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

  const selectBasketWithFlip = (nextId: BasketId) => {
    if (nextId === activeBasket) return;
    registerGsap();
    if (
      flipPillRef.current &&
      typeof window !== "undefined" &&
      !window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      flipStateRef.current = Flip.getState(flipPillRef.current);
    }
    setActiveBasket(nextId);
  };

  useLayoutEffect(() => {
    const state = flipStateRef.current;
    if (!state || !flipPillRef.current) return;
    flipStateRef.current = null;
    Flip.from(state, {
      targets: flipPillRef.current,
      duration: 0.35,
      ease: "power3.out",
      scale: true,
    });
  }, [activeBasket]);

  // Card 1: Auto-cycle SHIELD -> CORE -> EDGE every 3.5s (pause on hover)
  useEffect(() => {
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReducedMotion || basketPaused) return;

    const order: BasketId[] = ["core", "shield"];
    const timer = window.setInterval(() => {
      const nextIdx = (order.indexOf(activeBasket) + 1) % order.length;
      selectBasketWithFlip(order[nextIdx]);
    }, 3500);

    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [basketPaused, activeBasket]);

  // Card 2: Smooth loop across USP states every 2.8s
  useEffect(() => {
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReducedMotion || uspPaused) return;

    const timer = window.setInterval(() => {
      setUspStateIdx((prev) => (prev + 1) % USP_STATES.length);
    }, 2800);

    return () => window.clearInterval(timer);
  }, [uspPaused]);

  // GSAP ScrollTrigger & orbital animations
  useEffect(() => {
    registerGsap();

    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReducedMotion) return;

    let rafId = 0;

    const ctx = gsap.context(() => {
      // 2x2 Pillar Grid Counter-Parallax on desktop
      const mm = gsap.matchMedia();
      mm.add("(min-width: 768px)", () => {
        if (!gridRef.current) return;
        const leftCards = gridRef.current.querySelectorAll<HTMLElement>(
          '[data-pillar-col="left"]'
        );
        const rightCards = gridRef.current.querySelectorAll<HTMLElement>(
          '[data-pillar-col="right"]'
        );

        leftCards.forEach((card) => {
          gsap.fromTo(
            card,
            { y: 32 },
            {
              y: -32,
              ease: "none",
              scrollTrigger: {
                trigger: gridRef.current,
                start: "top bottom",
                end: "bottom top",
                scrub: 1,
              },
            }
          );
        });

        rightCards.forEach((card) => {
          gsap.fromTo(
            card,
            { y: 52 },
            {
              y: -20,
              ease: "none",
              scrollTrigger: {
                trigger: gridRef.current,
                start: "top bottom",
                end: "bottom top",
                scrub: 1,
              },
            }
          );
        });
      });

      // Card 3: DrawSVGPlugin scrubbed on scroll + ₹18,64,200 smooth count-up
      if (card3Ref.current && card3PathRef.current) {
        gsap.fromTo(
          card3PathRef.current,
          { drawSVG: "0%" },
          {
            drawSVG: "100%",
            ease: "none",
            scrollTrigger: {
              trigger: card3Ref.current,
              start: "top 85%",
              end: "center 48%",
              scrub: 0.8,
              onEnter: () => {
                if (card3AnimatedRef.current) return;
                card3AnimatedRef.current = true;
                const fromVal = 1420000;
                const toVal = 1864200;
                const duration = 1150;
                const startTime = performance.now();
                const tick = (now: number) => {
                  const t = Math.min(1, (now - startTime) / duration);
                  const eased = 1 - Math.pow(1 - t, 3);
                  setCard3Value(fromVal + (toVal - fromVal) * eased);
                  if (t < 1) {
                    rafId = requestAnimationFrame(tick);
                  } else {
                    setCard3Value(toVal);
                  }
                };
                rafId = requestAnimationFrame(tick);
              },
            },
          }
        );
      }

      if (card3Ref.current && card3RowsRef.current) {
        gsap.fromTo(
          card3RowsRef.current,
          { y: 12, opacity: 0 },
          {
            y: 0,
            opacity: 1,
            duration: 0.65,
            delay: 0.2,
            ease: "power3.out",
            scrollTrigger: {
              trigger: card3Ref.current,
              start: "top 82%",
              once: true,
            },
          }
        );
      }

      // Card 4: Staggered outward pulse waves + smooth orbital rotation with counter-rotating badges
      const validRings = ringsRef.current.filter(Boolean) as HTMLDivElement[];
      if (validRings.length > 0) {
        gsap.to(validRings, {
          scale: 1.09,
          opacity: 0.28,
          duration: 2.6,
          stagger: 0.32,
          repeat: -1,
          yoyo: true,
          ease: "sine.inOut",
        });
      }

      if (orbitRingRef.current) {
        gsap.to(orbitRingRef.current, {
          rotation: 360,
          repeat: -1,
          ease: "none",
          duration: 28,
        });
      }

      const validOrbitItems = orbitItemRefs.current.filter(
        Boolean
      ) as HTMLDivElement[];
      if (validOrbitItems.length > 0) {
        gsap.to(validOrbitItems, {
          rotation: -360,
          repeat: -1,
          ease: "none",
          duration: 28,
        });
      }

      // Section 4: Rising 3-Bar Comparison + settling top badges
      if (barsContainerRef.current) {
        const bars =
          barsContainerRef.current.querySelectorAll<HTMLElement>("[data-comp-bar]");
        const badges =
          barsContainerRef.current.querySelectorAll<HTMLElement>(
            "[data-comp-badge]"
          );

        if (bars.length > 0) {
          gsap.fromTo(
            bars,
            { scaleY: 0, transformOrigin: "bottom" },
            {
              scaleY: 1,
              duration: 1.0,
              stagger: 0.14,
              ease: "power4.out",
              scrollTrigger: {
                trigger: barsContainerRef.current,
                start: "top 80%",
                once: true,
              },
            }
          );
        }

        if (badges.length > 0) {
          gsap.fromTo(
            badges,
            { y: 12, opacity: 0 },
            {
              y: 0,
              opacity: 1,
              duration: 0.6,
              delay: 0.25,
              stagger: 0.14,
              ease: "power3.out",
              scrollTrigger: {
                trigger: barsContainerRef.current,
                start: "top 80%",
                once: true,
              },
            }
          );
        }
      }
    }, sectionRef);

    return () => {
      cancelAnimationFrame(rafId);
      ctx.revert();
    };
  }, []);

  const currentTab =
    BASKET_TABS.find((t) => t.id === activeBasket) ?? BASKET_TABS[0];
  const liveSpec = liveBaskets[currentTab.apiKey];
  const live5YCagr = liveSpec?.backtest_windows?.["5Y"]?.cagr_pct;
  const cagrDisplay = live5YCagr != null ? `${live5YCagr.toFixed(1)}%` : "—";
  const core5YCagr = liveBaskets["CORE"]?.backtest_windows?.["5Y"]?.cagr_pct;
  const edge5YCagr = liveBaskets["EDGE"]?.backtest_windows?.["5Y"]?.cagr_pct;
  const directRangeLabel =
    core5YCagr != null && edge5YCagr != null
      ? `${core5YCagr.toFixed(1)}%–${edge5YCagr.toFixed(1)}%`
      : "Bhavcopy 5Y";
  const uspState = USP_STATES[uspStateIdx];

  return (
    <div ref={sectionRef} className="w-full overflow-x-clip">
      {/* SECTION 3 — 2x2 Soft-Surface Interactive Pillar Grid */}
      <section id="baskets" className="max-w-5xl mx-auto px-6 py-24">
        <div
          ref={gridRef}
          className="grid grid-cols-1 md:grid-cols-2 gap-x-10 gap-y-16"
        >
          {/* Card 1 — 3 Curated Baskets (GSAP Flip Keypad) */}
          <div data-pillar-col="left">
            <SpotlightCard
              spotlightColor="rgba(223, 242, 100, 0.16)"
              className="!rounded-[28px] !border-none !bg-[#F7F7F2]"
            >
              <div
                className="h-[340px] relative overflow-hidden flex items-center justify-center p-6"
                onMouseEnter={() => setBasketPaused(true)}
                onMouseLeave={() => setBasketPaused(false)}
              >
              <div className="w-full max-w-[304px] rounded-2xl bg-white border border-[#182418]/10 p-5 shadow-[0_14px_40px_rgba(24,36,24,0.06)] flex flex-col justify-between min-h-[244px]">
                <div className="flex items-center justify-between text-[11px] font-sans">
                  <span className="font-medium text-[#182418]">
                    {currentTab.title}
                  </span>
                  <span className="text-[#6B756B]">{currentTab.role}</span>
                </div>

                <div className="my-5 flex flex-col items-center justify-center">
                  <div
                    className="flex items-baseline justify-center font-sans text-4xl sm:text-[42px] font-normal tracking-[-0.035em] text-[#182418] tabular-nums h-[48px] overflow-hidden"
                    aria-label={`${cagrDisplay} 5Y Bhavcopy CAGR`}
                  >
                    {cagrDisplay.split("").map((char, idx) => (
                      <span
                        key={idx}
                        className="relative inline-flex justify-center overflow-hidden"
                      >
                        <AnimatePresence mode="popLayout" initial={false}>
                          <motion.span
                            key={`${activeBasket}-${idx}-${char}`}
                            initial={{ y: 18, opacity: 0 }}
                            animate={{ y: 0, opacity: 1 }}
                            exit={{ y: -18, opacity: 0 }}
                            transition={{
                              type: "spring",
                              stiffness: 340,
                              damping: 26,
                              delay: idx * 0.035,
                            }}
                            className="inline-block"
                          >
                            {char}
                          </motion.span>
                        </AnimatePresence>
                      </span>
                    ))}
                  </div>
                  <span className="mt-1 font-sans text-[11px] font-medium text-[#16A34A]">
                    5Y Bhavcopy CAGR · {liveSpec?.rebalance_rules?.trigger || currentTab.fallbackRule}
                  </span>
                </div>

                {/* GSAP Flip Keypad-Style Switcher */}
                <div className="grid grid-cols-2 gap-1.5 rounded-xl bg-[#F7F7F2] p-1.5 font-sans">
                  {BASKET_TABS.map((tab) => {
                    const selected = tab.id === activeBasket;
                    return (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => {
                          setBasketPaused(true);
                          selectBasketWithFlip(tab.id);
                        }}
                        className={`relative rounded-lg min-h-[40px] py-2 px-2 text-[11px] font-medium tabular-nums transition-colors cursor-pointer ${
                          selected
                            ? "text-[#DFF264]"
                            : "text-[#526052] hover:text-[#182418]"
                        }`}
                      >
                        {selected && (
                          <span
                            ref={flipPillRef}
                            data-flip-id="pillar-basket-pill"
                            className="absolute inset-0 rounded-lg bg-[#182418]"
                          />
                        )}
                        <span className="relative z-10">{tab.short}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
            </SpotlightCard>

            <h3 className="font-sans text-xl font-normal tracking-[-0.025em] text-[#182418] mt-5">
              Two personalized portfolios, built for you
            </h3>
            <p className="font-sans text-sm text-[#6B756B] mt-1.5 leading-relaxed">
              Choose Stocks + ETFs in your own Demat or zero-commission Direct
              Mutual Funds—both tailored to your risk and rebalanced
              automatically.
            </p>
            <button
              type="button"
              onClick={() => {
                window.dispatchEvent(
                  new CustomEvent("sikka:start-personalized", {
                    detail: {
                      mode: currentTab.id === "shield" ? "mutual_funds" : "equity",
                    },
                  })
                );
                document
                  .getElementById("studio")
                  ?.scrollIntoView({ behavior: "smooth" });
              }}
              className="mt-3 inline-flex items-center gap-1.5 text-sm font-semibold text-[#182418] underline underline-offset-4 hover:text-[#3A5622] cursor-pointer"
            >
              <span>Build {currentTab.title}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          {/* Card 2 — Personalized Portfolio Maker (Core USP) */}
          <div data-pillar-col="right">
            <SpotlightCard
              spotlightColor="rgba(223, 242, 100, 0.16)"
              className="!rounded-[28px] !border-none !bg-[#F7F7F2]"
            >
              <button
                type="button"
                aria-label="Cycle personalized portfolio preview state"
                className="w-full h-[340px] relative overflow-hidden flex items-center justify-center p-6 cursor-pointer text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                onMouseEnter={() => setUspPaused(true)}
                onMouseLeave={() => setUspPaused(false)}
                onClick={() => {
                  setUspPaused(true);
                  document.getElementById("studio")?.scrollIntoView({ behavior: "smooth" });
                  window.dispatchEvent(new CustomEvent("sikka:start-personalized"));
                }}
              >
              <div className="w-full max-w-[300px] flex flex-col items-center justify-center text-center min-h-[180px] font-sans">
                <div className="w-full min-w-[260px] min-h-[120px] flex items-center justify-center">
                  <AnimatePresence mode="wait">
                    {uspState === "questions" && (
                      <motion.div
                        key="state-questions"
                        initial={{ opacity: 0, y: 6 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -6 }}
                        transition={{ duration: 0.25, ease: "easeOut" }}
                        className="flex flex-col items-center gap-3"
                      >
                        <span className="relative inline-flex items-center gap-2 rounded-full bg-[#182418] text-white px-6 py-3 text-sm font-medium shadow-[0_14px_32px_rgba(24,36,24,0.18)] whitespace-nowrap">
                          <BorderBeam durationSeconds={6} />
                          <SlidersHorizontal className="w-4 h-4 text-[#DFF264] shrink-0" aria-hidden="true" />
                          <span>Answer 7 Questions</span>
                        </span>
                        <span className="text-xs text-[#6B756B]">
                          Horizon, capital, risk &amp; Sec 112A calibration
                        </span>
                      </motion.div>
                    )}

                    {uspState === "ready" && (
                      <motion.div
                        key="state-ready"
                        initial={{ opacity: 0, y: 6 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -6 }}
                        transition={{ duration: 0.25, ease: "easeOut" }}
                        className="relative rounded-2xl bg-white border border-[#182418]/10 px-6 py-5 shadow-[0_12px_32px_rgba(24,36,24,0.06)] flex flex-col items-center gap-2.5"
                      >
                        <BorderBeam durationSeconds={6} />
                        <span className="font-sans text-3xl font-normal tracking-[-0.03em] text-[#182418] tabular-nums whitespace-nowrap">
                          ₹15,00,000
                        </span>
                        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#166534] whitespace-nowrap">
                          <Check className="w-3.5 h-3.5 shrink-0" />
                          Custom Rebalance Ready
                        </span>
                      </motion.div>
                    )}

                    {uspState === "active" && (
                      <motion.div
                        key="state-active"
                        initial={{ opacity: 0, y: 6 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -6 }}
                        transition={{ duration: 0.25, ease: "easeOut" }}
                        className="relative flex flex-col items-center gap-3"
                      >
                        <span className="relative inline-flex items-center gap-2 rounded-[8px] bg-[#FFFFFF] text-[#166534] border border-[#166534]/20 px-4 py-2 text-xs font-semibold shadow-sm whitespace-nowrap">
                          <BorderBeam durationSeconds={5} />
                          <svg
                            viewBox="0 0 16 16"
                            className="w-3.5 h-3.5 text-[#166534] shrink-0"
                            fill="none"
                          >
                            <motion.path
                              d="M3.5 8.5L6.5 11.5L12.5 4.5"
                              stroke="currentColor"
                              strokeWidth="1.8"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              initial={{ pathLength: 0 }}
                              animate={{ pathLength: 1 }}
                              transition={{ duration: 0.45, ease: "easeOut" }}
                            />
                          </svg>
                          <span>1-of-1 Portfolio Active</span>
                        </span>
                        <span className="text-xs font-medium text-[#526052] tabular-nums">
                          65% Equities · 15% Gold · 20% Debt
                        </span>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

                <div className="mt-6 flex items-center gap-1.5">
                  {USP_STATES.map((st, idx) => (
                    <span
                      key={st}
                      className={`h-1.5 rounded-full transition-colors duration-300 ${
                        idx === uspStateIdx
                          ? "w-5 bg-[#182418]"
                          : "w-1.5 bg-[#182418]/20"
                      }`}
                    />
                  ))}
                </div>
              </div>
            </button>
            </SpotlightCard>

            <h3 className="font-sans text-xl font-normal tracking-[-0.025em] text-[#182418] mt-5">
              Built around you, rebalanced for you
            </h3>
            <p className="font-sans text-sm text-[#6B756B] mt-1.5 leading-relaxed">
              Don&apos;t fit a template? Our 7-question engine constructs a
              1-of-1 portfolio with custom rebalancing and exclusion rules.
            </p>
          </div>

          {/* Card 3 — Automated Drift & Tax-Aware Rebalancing (DrawSVGPlugin) */}
          <div ref={card3Ref} data-pillar-col="left">
            <SpotlightCard
              spotlightColor="rgba(223, 242, 100, 0.16)"
              className="!rounded-[28px] !border-none !bg-[#F7F7F2]"
            >
              <div className="h-[340px] relative overflow-hidden flex items-end justify-center px-6 pt-6">
              <div className="w-full max-w-[292px] rounded-t-[36px] border-t-[6px] border-x-[6px] border-[#182418] bg-white pt-5 px-4 sm:px-5 pb-10 shadow-[0_20px_50px_rgba(24,36,24,0.1)] font-sans">
                <p className="text-[11px] font-medium text-[#6B756B]">
                  Direct Demat Value
                </p>
                <div className="mt-1 flex items-baseline justify-between gap-2">
                  <span className="text-2xl font-normal tracking-[-0.03em] text-[#182418] tabular-nums">
                    {formatInrWhole(card3Value)}
                  </span>
                  <span className="text-[11px] font-medium text-[#16A34A] tabular-nums">
                    {core5YCagr != null ? `+${core5YCagr.toFixed(1)}% 5Y` : "5Y Backtest"}
                  </span>
                </div>

                {/* Curved Green Area Chart Scrubbed via GSAP DrawSVGPlugin */}
                <div className="mt-3">
                  <svg
                    viewBox="0 0 240 68"
                    className="w-full h-[68px] overflow-visible"
                    aria-label="Portfolio growth curve"
                  >
                    <defs>
                      <linearGradient
                        id="pillarCard3Green"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#16A34A"
                          stopOpacity="0.22"
                        />
                        <stop
                          offset="100%"
                          stopColor="#16A34A"
                          stopOpacity="0.0"
                        />
                      </linearGradient>
                    </defs>
                    <path
                      d={`${CARD3_CURVE_PATH} L 232,66 L 4,66 Z`}
                      fill="url(#pillarCard3Green)"
                    />
                    <path
                      ref={card3PathRef}
                      data-testid="card3-chart-path"
                      d={CARD3_CURVE_PATH}
                      fill="none"
                      stroke="#16A34A"
                      strokeWidth="2.2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                    <circle
                      cx="232"
                      cy="6"
                      r="7"
                      fill="#16A34A"
                      fillOpacity="0.2"
                      className="motion-reduce:hidden animate-ping"
                      style={{ transformOrigin: "232px 6px" }}
                    />
                    <circle
                      cx="232"
                      cy="6"
                      r="3.5"
                      fill="#16A34A"
                      stroke="#FFFFFF"
                      strokeWidth="1.5"
                    />
                  </svg>
                </div>

                {/* Auto-Rebalance Rows */}
                <div ref={card3RowsRef} className="mt-3 space-y-2">
                  <div className="rounded-xl bg-[#F7F7F2] px-3 py-2 flex items-center justify-between text-[10px]">
                    <span className="font-medium text-[#182418] truncate">
                      Auto-Rebalance · Stocks + ETFs
                    </span>
                    <span className="font-semibold text-[#16A34A] tabular-nums shrink-0">
                      ±3.5% Drift
                    </span>
                  </div>
                  <div className="rounded-xl bg-[#DCFCE7] px-3 py-1.5 flex items-center justify-between text-[10px]">
                    <span className="font-medium text-[#166534] truncate">
                      Sec 112A Tax-Lot Check
                    </span>
                    <Check className="w-3 h-3 shrink-0 text-[#166534]" />
                  </div>
                </div>
              </div>

              <div className="pointer-events-none absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-[#F7F7F2] via-[#F7F7F2]/80 to-transparent" />
              </div>
            </SpotlightCard>

            <h3 className="font-sans text-xl font-normal tracking-[-0.025em] text-[#182418] mt-5">
              Disciplined rebalancing, zero guesswork
            </h3>
            <p className="font-sans text-sm text-[#6B756B] mt-1.5 leading-relaxed">
              Stay aligned to your target weights across market cycles with
              1-tap broker approval and zero exit loads.
            </p>
          </div>

          {/* Card 4 — Institutional-Grade Direct Demat Security (Orbital Rings + Counter-Rotating Pills) */}
          <div data-pillar-col="right">
            <SpotlightCard
              spotlightColor="rgba(223, 242, 100, 0.16)"
              className="!rounded-[28px] !border-none !bg-[#F7F7F2]"
            >
              <div className="h-[340px] relative overflow-hidden flex items-center justify-center font-sans">
              {/* 4 Concentric Olive-Gold Pulsing Rings */}
              {[268, 212, 158, 106].map((size, idx) => (
                <div
                  key={size}
                  ref={(el) => {
                    ringsRef.current[idx] = el;
                  }}
                  className="pointer-events-none absolute rounded-full border border-[#8C9A2E]/35"
                  style={{
                    width: `${size}px`,
                    height: `${size}px`,
                  }}
                />
              ))}

              {/* Smooth Orbital Ring Rotating 360deg with Counter-Rotating Micro-Pills */}
              <div
                ref={orbitRingRef}
                className="pointer-events-none absolute w-[212px] h-[212px] rounded-full"
              >
                {ORBIT_BADGES.map((item, idx) => (
                  <div
                    key={item.label}
                    className={`absolute ${item.posClass}`}
                  >
                    <div
                      ref={(el) => {
                        orbitItemRefs.current[idx] = el;
                      }}
                      className="rounded-[6px] bg-white shadow-sm border border-[#182418]/10 px-2.5 py-1 text-[10px] font-medium text-[#182418]"
                    >
                      {item.label}
                    </div>
                  </div>
                ))}
              </div>

              {/* Centered Metallic Brushed-Gold/Olive Shield SVG (48x48) */}
              <div className="relative z-10 flex items-center justify-center">
                <svg
                  width="48"
                  height="48"
                  viewBox="0 0 48 48"
                  fill="none"
                  aria-label="Institutional Demat Custody Shield"
                  className="drop-shadow-[0_12px_24px_rgba(24,36,24,0.18)]"
                >
                  <defs>
                    <linearGradient
                      id="sikkaShieldMetal"
                      x1="6"
                      y1="4"
                      x2="42"
                      y2="44"
                      gradientUnits="userSpaceOnUse"
                    >
                      <stop offset="0%" stopColor="#DDE5C6" />
                      <stop offset="45%" stopColor="#8C9A2E" />
                      <stop offset="100%" stopColor="#182418" />
                    </linearGradient>
                    <linearGradient
                      id="sikkaShieldInner"
                      x1="12"
                      y1="8"
                      x2="36"
                      y2="38"
                      gradientUnits="userSpaceOnUse"
                    >
                      <stop offset="0%" stopColor="#263B26" />
                      <stop offset="100%" stopColor="#182418" />
                    </linearGradient>
                  </defs>
                  <path
                    d="M24 3.5L7.5 10.2V22.4C7.5 32.8 14.6 41.6 24 44.5C33.4 41.6 40.5 32.8 40.5 22.4V10.2L24 3.5Z"
                    fill="url(#sikkaShieldMetal)"
                  />
                  <path
                    d="M24 6.5L10.5 12V22.2C10.5 31 16.4 38.4 24 41.1C31.6 38.4 37.5 31 37.5 22.2V12L24 6.5Z"
                    fill="url(#sikkaShieldInner)"
                    stroke="#DFF264"
                    strokeOpacity="0.45"
                    strokeWidth="1"
                  />
                  <path
                    d="M17.5 24.2L21.8 28.5L30.8 19.5"
                    stroke="#DFF264"
                    strokeWidth="2.4"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </div>
              </div>
            </SpotlightCard>

            <h3 className="font-sans text-xl font-normal tracking-[-0.025em] text-[#182418] mt-5">
              Institutional-grade Demat custody
            </h3>
            <p className="font-sans text-sm text-[#6B756B] mt-1.5 leading-relaxed">
              Your shares and ETFs remain directly in your own Demat account—never pooled or held by us.
            </p>
          </div>
        </div>
      </section>

      <BasketPipelineModal
        basketId={pipelineBasket}
        onClose={() => setPipelineBasket(null)}
      />

      {/* SECTION 4 — Animated 3-Bar Comparison */}
      <section className="max-w-5xl mx-auto px-6 py-28">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-end">
          {/* Left Copy */}
          <div className="lg:col-span-4 self-start">
            <h2 className="font-display text-3xl md:text-4xl font-medium tracking-[-0.03em] leading-[1.08] text-[#182418]">
              Compound more with SikkaWealth.
            </h2>
            <p className="font-sans text-sm md:text-base text-[#6B756B] mt-4 leading-relaxed">
              Traditional funds compound fees before they compound your wealth.
              Direct Demat ownership plus automated rebalancing keeps more
              returns in your account.
            </p>
          </div>

          {/* Right Rising 3 Bars */}
          <div className="lg:col-span-8 font-sans">
            <div
              ref={barsContainerRef}
              className="grid grid-cols-3 items-end gap-4 sm:gap-6"
            >
              {/* Bar 1: Bank Deposits */}
              <div className="flex flex-col items-center">
                <div
                  data-comp-badge
                  data-testid="bar-pill-fd"
                  className="mb-2 self-center text-[11px] font-semibold text-[#6B756B] whitespace-nowrap"
                >
                  FD / Cash
                </div>
                <div
                  data-comp-bar
                  className="w-full h-[76px] rounded-2xl bg-[#F1F3EE] p-3.5 sm:p-4 flex items-end border border-[#182418]/[0.06]"
                >
                  <span className="text-base sm:text-lg font-normal tracking-[-0.03em] text-[#182418] tabular-nums whitespace-nowrap">
                    6.5%
                  </span>
                </div>
                <p className="w-full mt-3 text-xs sm:text-sm font-medium text-[#182418] text-center sm:text-left">
                  Bank Deposits
                </p>
              </div>

              {/* Bar 2: Regular Mutual Funds */}
              <div className="flex flex-col items-center">
                <div
                  data-comp-badge
                  data-testid="bar-pill-mf"
                  className="mb-2 self-center text-[11px] font-semibold text-[#526052] whitespace-nowrap"
                >
                  1.5% TER Drag
                </div>
                <div
                  data-comp-bar
                  className="w-full h-[168px] rounded-2xl bg-[#E5E8E0] p-3.5 sm:p-4 flex items-end border border-[#182418]/[0.06]"
                >
                  <span className="text-xl sm:text-2xl font-normal tracking-[-0.03em] text-[#182418] tabular-nums whitespace-nowrap">
                    12.4%
                  </span>
                </div>
                <p className="w-full mt-3 text-xs sm:text-sm font-medium text-[#182418] text-center sm:text-left">
                  Regular Mutual Funds
                </p>
              </div>

              {/* Bar 3: SikkaWealth Direct */}
              <div className="flex flex-col items-center">
                <div
                  data-comp-badge
                  className="mb-3 self-center inline-flex items-center justify-center gap-1.5 rounded-full bg-[#182418] px-3 py-1 text-[10px] font-semibold text-[#DFF264] shadow-sm whitespace-nowrap"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#DFF264]" />
                  <span>Sikka Direct</span>
                </div>
                <div
                  data-comp-bar
                  className="group relative overflow-hidden w-full h-[310px] rounded-2xl bg-gradient-to-b from-[#182418] to-[#264226] p-4 sm:p-5 flex items-end text-white shadow-[0_24px_60px_rgba(24,36,24,0.16)]"
                >
                  <span
                    aria-hidden="true"
                    className="pointer-events-none absolute inset-0 -translate-x-full group-hover:translate-x-full transition-transform duration-700 ease-out bg-gradient-to-r from-transparent via-[#DFF264]/20 to-transparent skew-x-[-18deg]"
                  />
                  <div className="relative z-10 flex items-center gap-1.5 sm:gap-2 min-w-0">
                    <span className="w-2 h-2 rounded-full bg-[#DFF264] shrink-0" />
                    <span className="text-xs sm:text-lg font-normal tracking-[-0.03em] text-white tabular-nums whitespace-nowrap">
                      {directRangeLabel}
                    </span>
                  </div>
                </div>
                <p className="w-full mt-3 text-xs sm:text-sm font-medium text-[#182418] text-center sm:text-left">
                  SikkaWealth Direct
                </p>
              </div>
            </div>

            <p className="mt-4 text-[11px] text-[#6B756B] text-right">
              *5Y historical NSE/BSE simulation net of Indian fees and taxes;
              market returns are not guaranteed.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}

export default PillarGridAndComparison;
