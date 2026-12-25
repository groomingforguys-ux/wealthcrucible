"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useGSAP } from "@gsap/react";
import Lenis from "lenis";
import { ArrowRight, CheckCircle2, RefreshCw } from "lucide-react";
import { SikkaLogo } from "@/components/SikkaLogo";
import { FreePortfolioXray } from "@/components/FreePortfolioXray";
import { gsap, registerGsap, ScrollTrigger } from "@/lib/gsap";
import {
  ANDROID_APP_URL,
  computeDriftAwareSipSplit,
  IOS_APP_URL,
  MFD_ARN,
  MFD_BASKETS,
  MFD_NAME,
  MFD_ROLE_LABEL,
  type MfdBasketSpec,
} from "@/lib/mfdConfig";

type BasketId = MfdBasketSpec["id"];

const RING_RADIUS = 58;
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;

const BASKET_SPLITS: Record<
  BasketId,
  { equity: number; debt: number; hybrid: number; driftOverweight: number }
> = {
  conservative: { equity: 20, debt: 55, hybrid: 25, driftOverweight: 28 },
  moderate: { equity: 60, debt: 20, hybrid: 20, driftOverweight: 69 },
  aggressive: { equity: 85, debt: 15, hybrid: 0, driftOverweight: 92 },
};

const CHAPTERS = [
  {
    index: "01",
    title: "Check what you already own",
    body: "Upload your CAS PDF to spot fund overlap and duplicate folios. Processed in memory—nothing is saved.",
  },
  {
    index: "02",
    title: "₹0 fee to you",
    body: "You pay zero platform or advisory fee. AMCs pay a transparent trail commission on Regular Growth plans.",
    linkLabel: "Read commission disclosures",
    linkHref: "/disclosures/",
  },
  {
    index: "03",
    title: "Three clear baskets",
    body: "Answer 7 quick questions to match with Conservative, Moderate, or Aggressive mutual funds.",
  },
  {
    index: "04",
    title: "You approve every rebalance",
    body: "When weights drift, we send a clear summary. Nothing moves without your tap.",
  },
] as const;

function StoreButtons({ darkSurface = false }: { darkSurface?: boolean }) {
  const baseClass = darkSurface
    ? "border-white/20 bg-white/10 text-[#FFFFFF] hover:bg-white/18"
    : "border-[#182418]/18 bg-[#FFFFFF] text-[#182418] hover:bg-[#F7F7F2]";

  const renderBadge = (
    platform: "ios" | "android",
    href: string,
    title: string,
    label: string,
    isLive: boolean
  ) => {
    const content = (
      <>
        {platform === "ios" ? (
          <svg
            width="15"
            height="15"
            viewBox="0 0 24 24"
            fill="currentColor"
            aria-hidden="true"
            className="shrink-0"
          >
            <path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.96 6.38c.67-.81 1.12-1.94.99-3.08-.96.04-2.13.64-2.82 1.45-.61.71-1.15 1.87-1.01 2.97 1.07.08 2.17-.54 2.84-1.34" />
          </svg>
        ) : (
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="currentColor"
            aria-hidden="true"
            className="shrink-0"
          >
            <path d="M3.609 1.814L13.792 12 3.61 22.186a1.97 1.97 0 01-.61-1.446V3.26c0-.564.234-1.073.609-1.446zm11.24 11.24l2.973 2.973-12.566 7.13a1.99 1.99 0 01-.72.226l10.313-10.33zm3.95-2.062c.915.52.915 1.496 0 2.016l-2.208 1.253-2.66-2.66 2.66-2.66 2.208 1.251zM4.536.617l12.566 7.13-2.973 2.973L3.816.843c.23-.075.475-.113.72-.226z" />
          </svg>
        )}
        <span className="text-xs font-semibold leading-none">{label}</span>
      </>
    );

    if (isLive) {
      return (
        <a
          key={platform}
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          title={title}
          className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 transition-all active:scale-[0.98] ${baseClass}`}
        >
          {content}
        </a>
      );
    }

    return (
      <Link
        key={platform}
        href="/onboarding/"
        title={title}
        className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 transition-all active:scale-[0.98] ${baseClass}`}
      >
        {content}
      </Link>
    );
  };

  return (
    <div className="flex flex-wrap items-center gap-2.5">
      {renderBadge(
        "ios",
        IOS_APP_URL,
        IOS_APP_URL ? "Download on the App Store" : "Coming to iOS",
        IOS_APP_URL ? "App Store" : "App Store · Coming to iOS",
        Boolean(IOS_APP_URL)
      )}
      {renderBadge(
        "android",
        ANDROID_APP_URL,
        ANDROID_APP_URL ? "Get it on Google Play" : "Coming to Android",
        ANDROID_APP_URL ? "Google Play" : "Google Play · Coming to Android",
        Boolean(ANDROID_APP_URL)
      )}
    </div>
  );
}

function StageVisual({ activeChapter }: { activeChapter: number }) {
  const curveRef = useRef<SVGPathElement>(null);

  useEffect(() => {
    if (activeChapter !== 3 || !curveRef.current) return;
    registerGsap();
    const mm = gsap.matchMedia();
    mm.add("(prefers-reduced-motion: no-preference)", () => {
      if (!curveRef.current) return;
      gsap.fromTo(
        curveRef.current,
        { drawSVG: "0%" },
        { drawSVG: "100%", duration: 1.05, ease: "power2.out" }
      );
    });
    return () => mm.revert();
  }, [activeChapter]);

  return (
    <div className="relative overflow-hidden rounded-3xl border border-[#182418]/15 bg-[#182418] p-7 text-white sm:p-8">
      {/* Subtle architectural hairline grid */}
      <svg
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.07]"
      >
        <defs>
          <pattern
            id="mfd-stage-grid"
            width="36"
            height="36"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 36 0 L 0 0 0 36"
              fill="none"
              stroke="#FFFFFF"
              strokeWidth="0.75"
            />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#mfd-stage-grid)" />
      </svg>

      <div className="relative z-10 min-h-[300px] flex flex-col justify-between gap-6">
        <div className="flex items-center justify-between border-b border-white/12 pb-4">
          <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#DFF264] tabular-nums">
            Chapter {CHAPTERS[activeChapter].index} / 04
          </span>
          <span className="text-[11px] text-[#9AA69A]">Regular Growth MFD</span>
        </div>

        {/* Scene 01: Overlap & Duplicate Folio Bars */}
        {activeChapter === 0 && (
          <div className="space-y-5 my-auto">
            <p className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#FFFFFF]">
              In-memory CAS scan
            </p>
            <div className="space-y-3.5">
              {[
                { label: "Top-10 stock overlap", value: "68%", width: "68%", color: "#C68B4B" },
                { label: "Duplicate AMC folios", value: "2 found", width: "44%", color: "#DFF264" },
                { label: "Single-scheme weight", value: "30.5%", width: "56%", color: "#9AA69A" },
              ].map((row) => (
                <div key={row.label} className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-[#D4DAD2]">{row.label}</span>
                    <span className="font-mono font-medium text-white tabular-nums">
                      {row.value}
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-white/10">
                    <div
                      className="h-full rounded-full transition-all duration-700"
                      style={{ width: row.width, backgroundColor: row.color }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <p className="text-xs text-[#9AA69A]">
              PDF &amp; password processed transiently in memory—never persisted.
            </p>
          </div>
        )}

        {/* Scene 02: ₹0 Client Fee Breakdown */}
        {activeChapter === 1 && (
          <div className="space-y-5 my-auto">
            <div className="flex items-baseline justify-between border-b border-white/12 pb-4">
              <div>
                <p className="text-xs text-[#9AA69A]">Client Advisory Fee</p>
                <p className="mt-1 font-display text-5xl font-semibold text-[#DFF264] tabular-nums">
                  ₹0
                </p>
              </div>
              <span className="text-right text-xs text-[#D4DAD2]">
                Regular Growth Plans
              </span>
            </div>
            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between py-1">
                <span className="text-[#D4DAD2]">Platform / onboarding fee</span>
                <span className="font-mono text-white tabular-nums">₹0</span>
              </div>
              <div className="flex justify-between py-1 border-t border-white/8">
                <span className="text-[#D4DAD2]">Annual distribution fee to client</span>
                <span className="font-mono text-white tabular-nums">₹0</span>
              </div>
              <div className="flex justify-between py-1 border-t border-white/8">
                <span className="text-[#D4DAD2]">Distributor compensation</span>
                <span className="font-medium text-[#DFF264]">AMC trail commission</span>
              </div>
            </div>
          </div>
        )}

        {/* Scene 03: Three-Segment Basket Bars */}
        {activeChapter === 2 && (
          <div className="space-y-4 my-auto">
            <p className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#FFFFFF]">
              Matched by suitability
            </p>
            {MFD_BASKETS.map((b) => {
              const split = BASKET_SPLITS[b.id];
              return (
                <div key={b.id} className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="font-medium text-white">{b.name}</span>
                    <span className="font-mono text-[#D4DAD2] tabular-nums">
                      {split.equity}% Eq · {split.debt}% Debt
                      {split.hybrid > 0 ? ` · ${split.hybrid}% Hyb` : ""}
                    </span>
                  </div>
                  <div className="flex h-3 w-full overflow-hidden rounded-full bg-white/10 gap-0.5">
                    <div
                      style={{ width: `${split.equity}%`, backgroundColor: "#DFF264" }}
                      className="h-full"
                    />
                    <div
                      style={{ width: `${split.debt}%`, backgroundColor: "#C68B4B" }}
                      className="h-full"
                    />
                    {split.hybrid > 0 && (
                      <div
                        style={{ width: `${split.hybrid}%`, backgroundColor: "#7E917D" }}
                        className="h-full"
                      />
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Scene 04: DrawSVG Drift-Band Curve + Approval Card */}
        {activeChapter === 3 && (
          <div className="space-y-4 my-auto">
            <p className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#FFFFFF]">
              Rebalance back to band
            </p>
            <svg
              viewBox="0 0 320 120"
              className="w-full h-28 overflow-visible"
              aria-hidden="true"
            >
              {/* Target band */}
              <rect
                x="0"
                y="42"
                width="320"
                height="36"
                rx="6"
                fill="#DFF264"
                fillOpacity="0.08"
              />
              <line
                x1="0"
                y1="60"
                x2="320"
                y2="60"
                stroke="#9AA69A"
                strokeWidth="1"
                strokeDasharray="4 4"
              />
              <path
                ref={curveRef}
                d="M 8 62 C 62 58, 95 20, 152 18 C 194 16, 212 62, 245 60 C 272 59, 294 60, 312 60"
                fill="none"
                stroke="#DFF264"
                strokeWidth="2.75"
                strokeLinecap="round"
              />
              <circle cx="152" cy="18" r="4" fill="#C68B4B" />
              <circle cx="312" cy="60" r="4" fill="#DFF264" />
            </svg>
            <div className="flex items-center justify-between rounded-2xl border border-white/12 bg-white/[0.06] px-4 py-3 text-xs">
              <div>
                <p className="font-semibold text-white">Drift alert: +5.4% equity</p>
                <p className="text-[#9AA69A]">Waiting for client approval</p>
              </div>
              <span className="rounded-full bg-[#DFF264] px-3 py-1 text-[11px] font-semibold text-[#182418]">
                Approve
              </span>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}

export function MfdHomePortal() {
  const rootRef = useRef<HTMLDivElement>(null);
  const heroCardRef = useRef<HTMLDivElement>(null);
  const [heroBasketId, setHeroBasketId] = useState<BasketId>("moderate");
  const [simulateRebalanced, setSimulateRebalanced] = useState(false);
  const [activeChapter, setActiveChapter] = useState(0);

  const heroBasket =
    MFD_BASKETS.find((b) => b.id === heroBasketId) || MFD_BASKETS[1];
  const heroSplit = BASKET_SPLITS[heroBasketId];
  const previewSip = computeDriftAwareSipSplit({
    monthlySipInr: 25000,
    targetSplit: {
      Equity: heroSplit.equity,
      Debt: heroSplit.debt + heroSplit.hybrid,
      Hybrid: 0,
    },
    actualSplit: {
      Equity: Math.min(95, heroSplit.equity + 8),
      Debt: Math.max(5, heroSplit.debt + heroSplit.hybrid - 8),
      Hybrid: 0,
    },
  });
  const activeEqSip = simulateRebalanced
    ? heroBasketId === "moderate"
      ? 8500
      : previewSip.routedInr.Equity
    : previewSip.standardInr.Equity;
  const activeDebtSip = simulateRebalanced
    ? heroBasketId === "moderate"
      ? 16500
      : previewSip.routedInr.Debt
    : previewSip.standardInr.Debt;
  const activeEqShare = Math.round((activeEqSip / 25000) * 100);

  // SVG ring dash calculations
  const equityLen = (heroSplit.equity / 100) * RING_CIRCUMFERENCE;
  const debtLen = (heroSplit.debt / 100) * RING_CIRCUMFERENCE;
  const hybridLen = (heroSplit.hybrid / 100) * RING_CIRCUMFERENCE;

  // Lenis smooth scroll synced with GSAP ScrollTrigger
  useEffect(() => {
    if (typeof window === "undefined") return;
    const prefersReduced = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReduced) return;

    registerGsap();
    const lenis = new Lenis({
      duration: 1.05,
      smoothWheel: true,
    });

    lenis.on("scroll", ScrollTrigger.update);
    const tick = (time: number) => {
      lenis.raf(time * 1000);
    };
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);
    ScrollTrigger.refresh();

    return () => {
      gsap.ticker.remove(tick);
      lenis.destroy();
    };
  }, []);

  useGSAP(
    () => {
      registerGsap();
      const mm = gsap.matchMedia();

      mm.add("(prefers-reduced-motion: no-preference)", () => {
        // 1. Top 2px scroll-progress hairline
        gsap.fromTo(
          ".mfd-scroll-bar",
          { scaleX: 0 },
          {
            scaleX: 1,
            ease: "none",
            scrollTrigger: {
              trigger: rootRef.current,
              start: "top top",
              end: "bottom bottom",
              scrub: true,
            },
          }
        );

        // 2. Hero line-masked entrance
        gsap.from(".hero-mask-line", {
          yPercent: 105,
          duration: 0.85,
          ease: "power3.out",
          stagger: 0.08,
          clearProps: "transform",
        });

        gsap.from(".hero-fade-in", {
          y: 18,
          opacity: 0,
          duration: 0.7,
          delay: 0.2,
          ease: "power2.out",
          stagger: 0.08,
          clearProps: "opacity,transform",
        });

        // 3. Sticky chapter ScrollTriggers
        CHAPTERS.forEach((_, idx) => {
          ScrollTrigger.create({
            trigger: `[data-chapter="${idx}"]`,
            start: "top 58%",
            end: "bottom 42%",
            onEnter: () => setActiveChapter(idx),
            onEnterBack: () => setActiveChapter(idx),
          });
        });

        // 4. Baskets staggered rise + horizontal stacked bars
        gsap.from(".basket-card", {
          y: 30,
          opacity: 0,
          duration: 0.72,
          stagger: 0.1,
          ease: "power2.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: "#baskets",
            start: "top 75%",
            once: true,
          },
        });

        gsap.from(".basket-alloc-bar", {
          scaleX: 0,
          transformOrigin: "left center",
          duration: 0.8,
          stagger: 0.08,
          ease: "power3.out",
          scrollTrigger: {
            trigger: "#baskets",
            start: "top 70%",
            once: true,
          },
        });

        // 5. X-Ray section entrance
        gsap.from(".xray-reveal", {
          y: 26,
          opacity: 0,
          duration: 0.75,
          stagger: 0.1,
          ease: "power2.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: "#xray",
            start: "top 78%",
            once: true,
          },
        });

        // 6. Trust bento stagger + closing dark band scale reveal
        gsap.from(".trust-card", {
          y: 26,
          opacity: 0,
          duration: 0.7,
          stagger: 0.09,
          ease: "power2.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: "#trust",
            start: "top 78%",
            once: true,
          },
        });

        gsap.from(".closing-band", {
          scale: 0.985,
          y: 20,
          opacity: 0,
          duration: 0.8,
          ease: "power2.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: ".closing-band",
            start: "top 85%",
            once: true,
          },
        });
      });

      return () => mm.revert();
    },
    { scope: rootRef }
  );

  const handleCardMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const el = heroCardRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    gsap.to(el, {
      rotateY: x * 7,
      rotateX: -y * 7,
      transformPerspective: 1000,
      duration: 0.35,
      ease: "power2.out",
    });
  };

  const handleCardMouseLeave = () => {
    const el = heroCardRef.current;
    if (!el) return;
    gsap.to(el, {
      rotateY: 0,
      rotateX: 0,
      duration: 0.55,
      ease: "power3.out",
    });
  };

  const handlePreviewInStage = (id: BasketId) => {
    setHeroBasketId(id);
    setSimulateRebalanced(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div
      ref={rootRef}
      className="min-h-screen bg-[#FFFFFF] text-[#182418] selection:bg-[#DFF264] selection:text-[#182418]"
    >
      {/* 2px scroll-progress hairline */}
      <div
        aria-hidden="true"
        className="fixed inset-x-0 top-0 z-50 h-[2px] bg-[#182418]/10"
      >
        <div className="mfd-scroll-bar h-full origin-left bg-[#182418]" />
      </div>

      {/* Selectable AMFI MFD Identity Strip */}
      <div className="border-b border-[#182418]/10 bg-[#182418] text-[#D4DAD2]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-5 py-2 text-[11px] sm:px-8">
          <span className="font-medium text-[#F5FCEB] select-text">
            {MFD_NAME} · {MFD_ROLE_LABEL}
            {MFD_ARN ? ` · ${MFD_ARN}` : ""}
          </span>
          <Link
            href="/disclosures/"
            className="text-[#DFF264] underline underline-offset-2 hover:text-white"
          >
            AMFI &amp; Commission Disclosures
          </Link>
        </div>
      </div>

      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-[#182418]/10 bg-[#FFFFFF]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <Link href="/" aria-label="Sikka Wealth Home">
            <SikkaLogo />
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-[#4E5C48] md:flex">
            <a href="#baskets" className="transition-colors hover:text-[#182418]">
              Mutual Fund Baskets
            </a>
            <a href="#how-it-works" className="transition-colors hover:text-[#182418]">
              How it works
            </a>
            <a href="#xray" className="transition-colors hover:text-[#182418]">
              Portfolio Check
            </a>
            <Link
              href="/disclosures/"
              className="transition-colors hover:text-[#182418]"
            >
              Disclosures
            </Link>
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              href="/app/"
              className="hidden rounded-full border border-[#182418]/15 px-4 py-2 text-xs font-medium text-[#182418] transition-all hover:bg-[#F7F7F2] active:scale-[0.98] sm:inline-flex"
            >
              Client Desk
            </Link>
            <Link
              href="/onboarding/"
              className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98]"
            >
              <span>Take Risk Profile</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero: Masked Typography + Interactive 3D-Tilt Basket Stage */}
        <section className="border-b border-[#182418]/8 bg-[#F5FCEB]">
          <div className="mx-auto grid max-w-6xl grid-cols-1 gap-10 px-5 py-14 sm:px-8 sm:py-20 lg:grid-cols-12 lg:items-center">
            <div className="space-y-6 lg:col-span-7">
              <h1 className="font-display text-4xl font-semibold leading-[1.06] tracking-[-0.03em] text-[#182418] sm:text-6xl">
                <span className="block overflow-hidden">
                  <span className="hero-mask-line block">
                    Three mutual fund baskets.
                  </span>
                </span>
                <span className="block overflow-hidden">
                  <span className="hero-mask-line block">
                    Matched to your risk.
                  </span>
                </span>
              </h1>

              <p className="hero-fade-in max-w-[58ch] text-base leading-relaxed text-[#4E5C48] sm:text-lg">
                Conservative, Moderate, or Aggressive Regular Growth mutual funds — ₹0 client fee.
              </p>

              <div className="hero-fade-in flex flex-wrap items-center gap-3 pt-1">
                <a
                  href="#xray"
                  className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-6 py-3.5 text-sm font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98]"
                >
                  <span>Check My Portfolio</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </a>
                <Link
                  href="/onboarding/"
                  className="inline-flex items-center gap-2 rounded-full border border-[#182418]/18 bg-[#FFFFFF] px-6 py-3.5 text-sm font-semibold text-[#182418] transition-all hover:bg-[#F7F7F2] active:scale-[0.98]"
                >
                  Match My Basket
                </Link>
              </div>

              <div className="hero-fade-in pt-1">
                <StoreButtons />
              </div>
            </div>

            {/* Interactive 3D-Tilt Stage Card */}
            <div className="hero-fade-in lg:col-span-5">
              <div
                ref={heroCardRef}
                onMouseMove={handleCardMouseMove}
                onMouseLeave={handleCardMouseLeave}
                className="rounded-3xl border border-[#182418]/20 bg-[#182418] p-6 text-white shadow-[0_24px_60px_-24px_rgba(24,36,24,0.35)] will-change-transform space-y-5"
              >
                {/* Segmented Basket Switcher */}
                <div className="grid grid-cols-3 gap-1 rounded-full bg-white/[0.07] p-1">
                  {MFD_BASKETS.map((b) => {
                    const active = b.id === heroBasketId;
                    return (
                      <button
                        key={b.id}
                        type="button"
                        onClick={() => {
                          setHeroBasketId(b.id);
                          setSimulateRebalanced(false);
                        }}
                        className={`rounded-full px-2 py-2 text-xs font-semibold transition-colors cursor-pointer ${
                          active
                            ? "bg-[#DFF264] text-[#182418]"
                            : "text-[#CFD7CE] hover:text-white"
                        }`}
                      >
                        {b.name}
                      </button>
                    );
                  })}
                </div>

                {/* Animated SVG Allocation Ring + Split */}
                <div className="flex items-center gap-5">
                  <div className="relative h-36 w-36 shrink-0">
                    <svg
                      viewBox="0 0 144 144"
                      className="h-full w-full -rotate-90"
                      aria-hidden="true"
                    >
                      <circle
                        cx="72"
                        cy="72"
                        r={RING_RADIUS}
                        fill="none"
                        stroke="rgba(255,255,255,0.1)"
                        strokeWidth="14"
                      />
                      <circle
                        cx="72"
                        cy="72"
                        r={RING_RADIUS}
                        fill="none"
                        stroke="#DFF264"
                        strokeWidth="14"
                        strokeDasharray={`${equityLen} ${RING_CIRCUMFERENCE}`}
                        strokeDashoffset={0}
                        className="transition-all duration-700 ease-out"
                      />
                      <circle
                        cx="72"
                        cy="72"
                        r={RING_RADIUS}
                        fill="none"
                        stroke="#C68B4B"
                        strokeWidth="14"
                        strokeDasharray={`${debtLen} ${RING_CIRCUMFERENCE}`}
                        strokeDashoffset={-equityLen}
                        className="transition-all duration-700 ease-out"
                      />
                      {heroSplit.hybrid > 0 && (
                        <circle
                          cx="72"
                          cy="72"
                          r={RING_RADIUS}
                          fill="none"
                          stroke="#7E917D"
                          strokeWidth="14"
                          strokeDasharray={`${hybridLen} ${RING_CIRCUMFERENCE}`}
                          strokeDashoffset={-(equityLen + debtLen)}
                          className="transition-all duration-700 ease-out"
                        />
                      )}
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                      <span className="font-display text-2xl font-semibold text-white tabular-nums">
                        {heroSplit.equity}%
                      </span>
                      <span className="text-[10px] text-[#9AA69A]">Equity</span>
                    </div>
                  </div>

                  <div className="flex-1 space-y-2.5 text-xs">
                    <p className="font-display text-xl font-semibold text-white">
                      {heroBasket.name}
                    </p>
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 text-[#D4DAD2]">
                        <span className="h-2 w-2 rounded-full bg-[#DFF264]" />
                        Equity MFs
                      </span>
                      <span className="font-mono font-medium tabular-nums">
                        {heroSplit.equity}%
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 text-[#D4DAD2]">
                        <span className="h-2 w-2 rounded-full bg-[#C68B4B]" />
                        Debt MFs
                      </span>
                      <span className="font-mono font-medium tabular-nums">
                        {heroSplit.debt}%
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 text-[#D4DAD2]">
                        <span className="h-2 w-2 rounded-full bg-[#7E917D]" />
                        Hybrid / Arb
                      </span>
                      <span className="font-mono font-medium tabular-nums">
                        {heroSplit.hybrid}%
                      </span>
                    </div>
                  </div>
                </div>

                {/* Drift-Aware SIP Preview Toggle */}
                <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-4 space-y-2.5">
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-white">
                      Drift-Aware SIP Preview
                    </span>
                    <span className="font-mono text-[11px] font-medium text-[#DFF264] tabular-nums">
                      ₹25,000/mo · +8% Eq drift
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs font-mono tabular-nums">
                    <span className="text-[#D4DAD2]">
                      Eq ₹{activeEqSip.toLocaleString("en-IN")}
                    </span>
                    <span className="text-[#D4DAD2]">
                      Debt ₹{activeDebtSip.toLocaleString("en-IN")}
                    </span>
                  </div>
                  <div className="flex h-2 w-full overflow-hidden rounded-full bg-white/10">
                    <div
                      className="h-full transition-all duration-700 ease-out"
                      style={{
                        width: `${activeEqShare}%`,
                        backgroundColor: simulateRebalanced ? "#DFF264" : "#C68B4B",
                      }}
                    />
                    <div
                      className="h-full transition-all duration-700 ease-out bg-white/25"
                      style={{ width: `${100 - activeEqShare}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between gap-2 pt-0.5">
                    <button
                      type="button"
                      onClick={() => setSimulateRebalanced((prev) => !prev)}
                      className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-white/18 transition-colors cursor-pointer"
                    >
                      <RefreshCw className="h-3 w-3" aria-hidden="true" />
                      <span>
                        {simulateRebalanced
                          ? "Show Standard SIP"
                          : "Apply Drift-Aware SIP"}
                      </span>
                    </button>
                    <span className="text-[11px] font-medium text-[#DFF264]">
                      Client Approval Required
                    </span>
                  </div>
                </div>

                <p className="border-t border-white/10 pt-3 text-[11px] text-[#B8C2B7]">
                  ₹0 Client Advisory Fee · Regular Growth Plans · Your Own PAN
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Three Curated Mutual Fund Baskets */}
        <section id="baskets" className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-24">
          <div className="flex flex-col justify-between gap-4 border-b border-[#182418]/10 pb-6 md:flex-row md:items-end">
            <div className="space-y-2">
              <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                Three Mutual Fund Baskets
              </h2>
              <p className="max-w-[60ch] text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                Regular Growth mutual funds, matched to your risk and reviewed
                for drift.
              </p>
            </div>
            <Link
              href="/onboarding/"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
            >
              <span>Take the 7-question risk profile</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-5 lg:grid-cols-3">
            {MFD_BASKETS.map((basket) => {
              const isFeatured = basket.id === "moderate";
              const split = BASKET_SPLITS[basket.id];
              return (
                <article
                  key={basket.id}
                  className={`basket-card flex flex-col justify-between rounded-3xl border p-6 sm:p-7 ${
                    isFeatured
                      ? "border-[#182418] bg-[#182418] text-white"
                      : "border-[#182418]/12 bg-[#F7F7F2] text-[#182418]"
                  }`}
                >
                  <div className="space-y-5">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h3
                          className={`font-display text-2xl font-semibold tracking-[-0.02em] ${
                            isFeatured ? "text-[#FFFFFF]" : "text-[#182418]"
                          }`}
                        >
                          {basket.name}
                        </h3>
                        <p
                          className={`mt-1 text-xs font-medium ${
                            isFeatured ? "text-[#DFF264]" : "text-[#C68B4B]"
                          }`}
                        >
                          {basket.planLabel}
                        </p>
                      </div>
                      <span
                        className={`text-xs font-medium tabular-nums ${
                          isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                        }`}
                      >
                        {basket.horizon}
                      </span>
                    </div>

                    {/* Proportional horizontal stacked allocation bar */}
                    <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-black/10 gap-0.5">
                      <div
                        className="basket-alloc-bar h-full"
                        style={{
                          width: `${split.equity}%`,
                          backgroundColor: isFeatured ? "#DFF264" : "#182418",
                        }}
                      />
                      <div
                        className="basket-alloc-bar h-full"
                        style={{
                          width: `${split.debt}%`,
                          backgroundColor: "#C68B4B",
                        }}
                      />
                      {split.hybrid > 0 && (
                        <div
                          className="basket-alloc-bar h-full"
                          style={{
                            width: `${split.hybrid}%`,
                            backgroundColor: isFeatured ? "#7E917D" : "#8E9C8D",
                          }}
                        />
                      )}
                    </div>

                    <p
                      className={`text-sm leading-relaxed ${
                        isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                      }`}
                    >
                      {basket.description}
                    </p>

                    <div
                      className={`space-y-2.5 border-t pt-4 ${
                        isFeatured ? "border-white/15" : "border-[#182418]/10"
                      }`}
                    >
                      {basket.allocation.map((item) => (
                        <div
                          key={item.label}
                          className="flex items-center justify-between gap-3 text-xs"
                        >
                          <span
                            className={
                              isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                            }
                          >
                            {item.label}
                          </span>
                          <span className="font-semibold tabular-nums">
                            {item.pct}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div
                    className={`mt-6 flex items-center justify-between gap-3 border-t pt-4 ${
                      isFeatured ? "border-white/15" : "border-[#182418]/10"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => handlePreviewInStage(basket.id)}
                      className={`text-xs font-medium underline underline-offset-4 cursor-pointer ${
                        isFeatured
                          ? "text-[#D4DAD2] hover:text-white"
                          : "text-[#4E5C48] hover:text-[#182418]"
                      }`}
                    >
                      Preview in stage
                    </button>
                    <Link
                      href="/onboarding/"
                      className={`inline-flex items-center gap-1 text-xs font-semibold underline underline-offset-4 ${
                        isFeatured
                          ? "text-[#DFF264] hover:text-white"
                          : "text-[#182418] hover:text-[#4E5C48]"
                      }`}
                    >
                      <span>Check fit</span>
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        {/* Sticky Split-Screen Scroll-Driven Narrative */}
        <section
          id="how-it-works"
          className="border-y border-[#182418]/10 bg-[#F7F7F2] py-16 sm:py-24"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <div className="mb-12 max-w-2xl space-y-2">
              <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                How Sikka works
              </h2>
              <p className="text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                Simple, transparent, and always in your name.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-start">
              {/* Left Scroll Chapters */}
              <div className="space-y-8 lg:col-span-6">
                {CHAPTERS.map((ch, idx) => {
                  const isActive = activeChapter === idx;
                  return (
                    <div
                      key={ch.index}
                      data-chapter={idx}
                      onClick={() => setActiveChapter(idx)}
                      className={`cursor-pointer border-l-2 py-8 pl-6 transition-colors duration-300 lg:min-h-[38vh] lg:flex lg:flex-col lg:justify-center ${
                        isActive
                          ? "border-[#182418] text-[#182418]"
                          : "border-[#182418]/15 text-[#6B756B]"
                      }`}
                    >
                      <span className="font-mono text-xs font-medium text-[#C68B4B] tabular-nums">
                        {ch.index}
                      </span>
                      <h3
                        className={`mt-2 font-display text-2xl font-semibold tracking-[-0.02em] sm:text-3xl ${
                          isActive ? "text-[#182418]" : "text-[#4E5C48]"
                        }`}
                      >
                        {ch.title}
                      </h3>
                      <p className="mt-3 max-w-[52ch] text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                        {ch.body}
                      </p>
                      {"linkHref" in ch && (
                        <Link
                          href={ch.linkHref}
                          className="mt-4 inline-flex w-fit items-center gap-1.5 text-xs font-semibold text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
                        >
                          <span>{ch.linkLabel}</span>
                          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                        </Link>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Right Sticky Architectural Stage */}
              <div className="lg:sticky lg:top-24 lg:col-span-6">
                <StageVisual activeChapter={activeChapter} />
              </div>
            </div>
          </div>
        </section>

        {/* Mutual Fund Portfolio Check (MFD Mode) */}
        <section id="xray" className="py-16 sm:py-24">
          <div className="mx-auto max-w-5xl px-5 sm:px-8 space-y-8">
            <div className="xray-reveal space-y-2">
              <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                Mutual Fund Portfolio Check
              </h2>
              <p className="max-w-[65ch] text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                Upload your CAMS, KFintech, or MFCentral CAS PDF to check
                overlap, duplicate folios, and asset mix. Never stored.
              </p>
            </div>

            <div className="xray-reveal rounded-3xl border border-[#182418]/12 bg-[#FFFFFF] p-5 sm:p-8 shadow-sm">
              <FreePortfolioXray mode="mfd" />
            </div>
          </div>
        </section>

        {/* Asymmetric Trust Bento */}
        <section
          id="trust"
          className="border-t border-[#182418]/10 bg-[#F7F7F2] py-16 sm:py-24"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8 space-y-10">
            <div className="max-w-2xl space-y-2">
              <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                Your money stays in your name
              </h2>
              <p className="text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                Clear custody, transparent fees, and full control over every move.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
              <div className="trust-card lg:col-span-7 rounded-3xl bg-[#182418] p-7 text-white flex flex-col justify-between gap-6">
                <svg
                  width="36"
                  height="36"
                  viewBox="0 0 36 36"
                  fill="none"
                  aria-hidden="true"
                >
                  <rect x="4" y="6" width="28" height="24" rx="5" stroke="#DFF264" strokeWidth="1.8" />
                  <path d="M11 18l5 5 9-9" stroke="#DFF264" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <div className="space-y-2">
                  <h3 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#FFFFFF]">
                    Held directly in your PAN &amp; AMC folios
                  </h3>
                  <p className="max-w-[55ch] text-sm leading-relaxed text-[#CFD7CE]">
                    Every unit is allotted directly in your name—Sikka never holds your funds.
                  </p>
                </div>
              </div>

              <div className="trust-card lg:col-span-5 rounded-3xl border border-[#182418]/12 bg-[#FFFFFF] p-7 flex flex-col justify-between gap-6">
                <svg
                  width="36"
                  height="36"
                  viewBox="0 0 36 36"
                  fill="none"
                  aria-hidden="true"
                >
                  <circle cx="18" cy="18" r="13" stroke="#C68B4B" strokeWidth="1.8" />
                  <path d="M18 11v14M13 15h10M13 21h10" stroke="#182418" strokeWidth="1.7" strokeLinecap="round" />
                </svg>
                <div className="space-y-2">
                  <h3 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#182418]">
                    ₹0 client fee
                  </h3>
                  <p className="text-sm leading-relaxed text-[#4E5C48]">
                    AMCs pay a disclosed trail commission on Regular Growth plans.{" "}
                    <Link
                      href="/disclosures/"
                      className="font-semibold text-[#182418] underline underline-offset-4"
                    >
                      Disclosures
                    </Link>
                    .
                  </p>
                </div>
              </div>

              <div className="trust-card lg:col-span-5 rounded-3xl border border-[#182418]/12 bg-[#FFFFFF] p-7 flex flex-col justify-between gap-6">
                <svg
                  width="36"
                  height="36"
                  viewBox="0 0 36 36"
                  fill="none"
                  aria-hidden="true"
                >
                  <path d="M7 18a11 11 0 1018.8-7.8L29 7v7h-7" stroke="#182418" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <div className="space-y-2">
                  <h3 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#182418]">
                    You approve every rebalance
                  </h3>
                  <p className="text-sm leading-relaxed text-[#4E5C48]">
                    Zero automatic switches and zero lock-ins.
                  </p>
                </div>
              </div>

              <div className="trust-card lg:col-span-7 rounded-3xl border border-[#182418]/12 bg-[#F5FCEB] p-7 flex flex-col justify-between gap-6">
                <svg
                  width="36"
                  height="36"
                  viewBox="0 0 36 36"
                  fill="none"
                  aria-hidden="true"
                >
                  <rect x="7" y="4" width="22" height="28" rx="4" stroke="#182418" strokeWidth="1.8" />
                  <path d="M12 12h12M12 18h12M12 24h7" stroke="#C68B4B" strokeWidth="1.8" strokeLinecap="round" />
                </svg>
                <div className="space-y-2">
                  <h3 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[#182418]">
                    In-memory CAS analysis
                  </h3>
                  <p className="max-w-[55ch] text-sm leading-relaxed text-[#4E5C48]">
                    Uploaded PDFs and passwords are never saved on our servers.
                  </p>
                </div>
              </div>
            </div>

            {/* Closing Dark Band */}
            <div className="closing-band mt-10 flex flex-col gap-6 rounded-3xl bg-[#182418] p-8 text-white sm:p-10">
              <div className="flex flex-wrap items-center justify-between gap-6">
                <div className="space-y-2">
                  <p className="inline-flex items-center gap-2 font-display text-2xl font-semibold text-[#FFFFFF] sm:text-3xl">
                    <CheckCircle2 className="h-6 w-6 text-[#DFF264]" aria-hidden="true" />
                    <span>Find your mutual fund basket</span>
                  </p>
                  <p className="text-sm text-[#CFD7CE]">
                    7 quick questions. Takes under 2 minutes. ₹0 client fee.
                  </p>
                </div>
                <Link
                  href="/onboarding/"
                  className="inline-flex items-center gap-2 rounded-full bg-[#DFF264] px-6 py-3.5 text-sm font-semibold text-[#182418] transition-all hover:bg-[#eaf889] active:scale-[0.98]"
                >
                  <span>Match My Basket</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
              <StoreButtons darkSurface />
            </div>
          </div>
        </section>
      </main>

      {/* AMFI-Compliant Footer */}
      <footer className="border-t border-white/10 bg-[#182418] text-[#D4DAD2]">
        <div className="mx-auto max-w-6xl space-y-8 px-5 py-12 sm:px-8">
          <div className="flex flex-col justify-between gap-6 md:flex-row md:items-start">
            <div className="space-y-2.5">
              <SikkaLogo darkSurface />
              <p className="text-xs leading-relaxed text-[#9AA69A] select-text">
                {MFD_NAME} · {MFD_ROLE_LABEL}
                {MFD_ARN ? ` · ${MFD_ARN}` : ""}
              </p>
              <p className="text-xs text-[#D4DAD2]">
                ₹0 client advisory fee. Distributed under Regular Plans.
              </p>
            </div>

            <div className="flex flex-wrap gap-6 text-xs font-medium text-[#D4DAD2]">
              <Link href="/onboarding/" className="hover:text-[#DFF264]">
                Risk Profile
              </Link>
              <a href="#baskets" className="hover:text-[#DFF264]">
                Mutual Fund Baskets
              </a>
              <a href="#xray" className="hover:text-[#DFF264]">
                Portfolio Check
              </a>
              <Link href="/disclosures/" className="hover:text-[#DFF264]">
                Commission &amp; AMFI Disclosures
              </Link>
              <Link href="/privacy/" className="hover:text-[#DFF264]">
                Privacy Policy
              </Link>
            </div>
          </div>

          <p className="border-t border-white/12 pt-6 text-[11px] leading-relaxed text-[#9AA69A]">
            Mutual Fund investments are subject to market risks, read all scheme
            related documents carefully. {MFD_NAME} acts as an {MFD_ROLE_LABEL}
            {MFD_ARN ? ` (${MFD_ARN})` : ""}
            and distributes Mutual Fund schemes under Regular Growth plans with ₹0
            client advisory fee. Trail commissions are paid by Asset Management
            Companies (AMCs) as per applicable scheme offer documents. Past
            performance is not indicative of future results.
          </p>
        </div>
      </footer>
    </div>
  );
}
