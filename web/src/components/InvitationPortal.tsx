"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useGSAP } from "@gsap/react";
import SikkaLogo from "@/components/SikkaLogo";
import { GoogleInviteButton } from "@/components/GoogleInviteButton";
import { FreePortfolioXray } from "@/components/FreePortfolioXray";
import { gsap, registerGsap, ScrollTrigger } from "@/lib/gsap";

type BasketKey = "mutual-funds" | "multi-asset" | "equity";

interface BasketSegment {
  label: string;
  pct: number;
  color: string;
  lightColor: string;
}

interface BasketData {
  id: BasketKey;
  title: string;
  tagline: string;
  mix: string;
  horizon: string;
  summary: string;
  segments: BasketSegment[];
  highlights: string[];
  dark?: boolean;
}

const BASKETS: BasketData[] = [
  {
    id: "mutual-funds",
    title: "Mutual Funds",
    tagline: "Direct Growth MF Core",
    mix: "Zero-Commission Direct Mutual Funds",
    horizon: "3–5+ yrs",
    summary:
      "Personalized Direct Growth mutual fund portfolios combining core flexi-cap compounders, focused growth, and stability sleeves—with zero hidden distributor trails.",
    segments: [
      {
        label: "Core Flexi-Cap Funds",
        pct: 55,
        color: "#182418",
        lightColor: "#182418",
      },
      {
        label: "Satellite Small-Cap",
        pct: 25,
        color: "#5F7A1E",
        lightColor: "#8C9A2E",
      },
      {
        label: "Arbitrage & Stability",
        pct: 20,
        color: "#6B756B",
        lightColor: "#8E998E",
      },
    ],
    highlights: [
      "100% Direct Growth plans — ₹0 distributor commissions",
      "Tailored Aggressive, Balanced & Conservative mixes",
      "Eliminates fund overlap & tracks exit-load windows",
    ],
  },
  {
    id: "multi-asset",
    title: "Multi-Asset",
    tagline: "All-weather personalised portfolio",
    mix: "Equity · Gold & Silver · REITs & Arbitrage",
    horizon: "3–7+ yrs",
    dark: true,
    summary:
      "Designed to compound steadily through every market cycle by blending equity growth with precious metals, listed REITs/InvITs, and low-volatility arbitrage income.",
    segments: [
      {
        label: "Diversified Equity",
        pct: 50,
        color: "#DFF264",
        lightColor: "#182418",
      },
      {
        label: "Gold, Silver & REITs",
        pct: 35,
        color: "#C68B4B",
        lightColor: "#C68B4B",
      },
      {
        label: "Arbitrage & Income",
        pct: 15,
        color: "#9AA69A",
        lightColor: "#6B756B",
      },
    ],
    highlights: [
      "50% diversified equity for long-term wealth creation",
      "35% gold, silver & REITs to cushion equity drawdowns",
      "15% arbitrage & debt cushion for smooth liquidity",
    ],
  },
  {
    id: "equity",
    title: "Equity",
    tagline: "Direct stocks in your Demat",
    mix: "High-Conviction Indian Equities · Whole Shares",
    horizon: "5+ yrs",
    summary:
      "Focused direct equity portfolios of quality Indian compounders held directly as whole shares in your own Demat account—built around your existing holdings and sector exposure.",
    segments: [
      {
        label: "Quality Large-Cap Core",
        pct: 60,
        color: "#182418",
        lightColor: "#182418",
      },
      {
        label: "Mid-Cap Compounders",
        pct: 25,
        color: "#C68B4B",
        lightColor: "#C68B4B",
      },
      {
        label: "Tactical Growth Leaders",
        pct: 15,
        color: "#6B756B",
        lightColor: "#8E998E",
      },
    ],
    highlights: [
      "Direct NSE equity ownership in your personal Demat",
      "Factors in your existing stocks & employer ESOPs",
      "Disciplined quarterly drift checks & tax-lot hygiene",
    ],
  },
];

const CHAPTERS = [
  {
    num: "01",
    title: "One clear view of everything you already own.",
    desc: "Most portfolios quietly accumulate six to ten mutual funds that buy the exact same stocks. Sikka maps your entire portfolio in plain English so you see overlap and hidden fees immediately.",
    metricLabel: "Typical overlap spotted",
    metricValue: "Up to 60%",
  },
  {
    num: "02",
    title: "Zero distributor commissions. Direct plans only.",
    desc: "Regular mutual fund plans silently deduct roughly 1% every year in hidden distributor trails. Over ten years, that drag costs lakhs. Sikka recommends zero-commission Direct plans exclusively.",
    metricLabel: "Distributor kickbacks",
    metricValue: "₹0 forever",
  },
  {
    num: "03",
    title: "Three core asset pillars, blended around your life.",
    desc: "No confusing menu of 500 products. We personalize across Mutual Funds, Direct Equity, and Multi-Asset portfolios—shaped around your goals, timeline, and existing holdings.",
    metricLabel: "Personalised pillars",
    metricValue: "MF · Equity · Multi-Asset",
  },
  {
    num: "04",
    title: "We stage the rebalance. You approve in one tap.",
    desc: "Whenever market moves push your mix off target, we prepare the exact steps for you. Your money stays in your own account, and nothing ever executes without your tap.",
    metricLabel: "Client custody & control",
    metricValue: "100% yours",
  },
];

const TRUST_BENTO = [
  {
    id: "ownership",
    span: "lg:col-span-7",
    title: "Your money stays in your own name",
    desc: "Sikka never pools or holds client funds. Every mutual fund unit and share sits directly in your own Demat and Direct Mutual Fund accounts under your own PAN.",
    dark: true,
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M12 3L4 6.5V12C4 16.9 7.4 20.4 12 21.5C16.6 20.4 20 16.9 20 12V6.5L12 3Z"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
        <path
          d="M9 12.2L11.1 14.3L15.3 9.9"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    id: "zero-comm",
    span: "lg:col-span-5",
    title: "Zero commissions. Zero product pushing.",
    desc: "We never take distributor cuts or kickbacks from fund houses. Every recommendation uses zero-commission Direct plans.",
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.6" />
        <path
          d="M9 9.5H15M9 13H15M12 9.5C13.5 9.5 14 11.2 12.5 12.6L9.5 15.5H14.5"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    id: "approval",
    span: "lg:col-span-5",
    title: "You approve every single move",
    desc: "Nothing is bought or sold behind your back, and there are no lock-ins. Your portfolio stays liquid and 100% under your control.",
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect
          x="4"
          y="5"
          width="16"
          height="14"
          rx="3"
          stroke="currentColor"
          strokeWidth="1.6"
        />
        <path
          d="M8.5 12.2L10.8 14.5L15.5 9.8"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    id: "clarity",
    span: "lg:col-span-7",
    title: "Plain English, not financial jargon",
    desc: "One calm view of what you own, where your funds overlap, what hidden fees you are paying, and what action makes sense next—with zero relationship-manager pressure.",
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M4 7H20M4 12H15M4 17H11"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <circle cx="18" cy="16" r="2.5" stroke="currentColor" strokeWidth="1.6" />
      </svg>
    ),
  },
];

const FAQS = [
  {
    q: "Why is Sikka Wealth invitation-only right now?",
    a: "We are onboarding early members in small batches so our team can personally walk each investor through their portfolio check-in and app setup.",
  },
  {
    q: "What happens after I continue with Google?",
    a: "Your verified name and Google email go straight to our advisory desk. As soon as your batch opens, we will email you with your personal invite and app access link.",
  },
  {
    q: "Do I have to sell my existing mutual funds or stocks?",
    a: "No. Once invited, we review what you already hold—spotting overlap, hidden regular-plan commissions, and gaps—and build your personalized plan around your existing holdings.",
  },
  {
    q: "Does Sikka ever hold my money or securities?",
    a: "Never. All investments stay directly in your own Demat and Direct Mutual Fund accounts under your own PAN.",
  },
];

const QUICK_AMOUNTS = [10, 25, 50, 100, 200];

function formatInrCompact(amountRupees: number): string {
  if (amountRupees >= 10_000_000) {
    return `₹${(amountRupees / 10_000_000).toFixed(2)} Cr`;
  }
  if (amountRupees >= 100_000) {
    return `₹${(amountRupees / 100_000).toFixed(1)} L`;
  }
  return `₹${Math.round(amountRupees).toLocaleString("en-IN")}`;
}

function StageVisual({ activeIndex }: { activeIndex: number }) {
  return (
    <div className="relative h-[420px] sm:h-[450px] w-full overflow-hidden rounded-[2rem] bg-[#182418] p-7 sm:p-9 text-white shadow-[0_30px_80px_rgba(24,36,24,0.16)]">
      {/* Subtle architectural hairline grid inside dark stage */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-[0.07]"
        style={{
          backgroundImage:
            "linear-gradient(to right, #FFFFFF 1px, transparent 1px), linear-gradient(to bottom, #FFFFFF 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />

      {/* Scene 01: Portfolio Overlap X-Ray */}
      <div
        className={`absolute inset-0 flex flex-col justify-between p-7 sm:p-9 transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
          activeIndex === 0
            ? "opacity-100 translate-y-0 scale-100"
            : "opacity-0 translate-y-6 scale-[0.98] pointer-events-none"
        }`}
      >
        <div className="flex items-center justify-between border-b border-white/10 pb-4">
          <span className="text-xs font-medium text-[#DFF264] tabular-nums">
            01 · Portfolio Check-Up
          </span>
          <span className="text-xs text-[#9AA69A]">6 funds scanned</span>
        </div>

        <div className="space-y-4">
          <p className="text-xl font-semibold tracking-tight sm:text-2xl">
            6 funds. Only 38% true diversification.
          </p>
          <div className="space-y-3 pt-1">
            {[
              { name: "Duplicate Large-Cap Overlap", pct: 62, bar: "bg-[#C68B4B]" },
              { name: "Unique Portfolio Exposure", pct: 38, bar: "bg-[#DFF264]" },
            ].map((row) => (
              <div key={row.name}>
                <div className="flex justify-between text-xs text-[#D4DAD2]">
                  <span>{row.name}</span>
                  <span className="font-semibold text-white tabular-nums">
                    {row.pct}%
                  </span>
                </div>
                <div className="mt-1.5 h-2 w-full rounded-full bg-white/10 overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ${row.bar}`}
                    style={{ width: activeIndex === 0 ? `${row.pct}%` : "0%" }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-xs">
          <span className="text-[#D4DAD2]">Hidden fund overlap flagged</span>
          <span className="font-semibold text-[#DFF264]">Plain-English report</span>
        </div>
      </div>

      {/* Scene 02: Zero-Commission Direct Plans */}
      <div
        className={`absolute inset-0 flex flex-col justify-between p-7 sm:p-9 transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
          activeIndex === 1
            ? "opacity-100 translate-y-0 scale-100"
            : "opacity-0 translate-y-6 scale-[0.98] pointer-events-none"
        }`}
      >
        <div className="flex items-center justify-between border-b border-white/10 pb-4">
          <span className="text-xs font-medium text-[#DFF264] tabular-nums">
            02 · Fee Clarity
          </span>
          <span className="text-xs text-[#9AA69A]">Direct Growth Only</span>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
            <p className="text-xs text-[#9AA69A]">Regular Plan</p>
            <p className="mt-3 text-3xl font-semibold text-[#C68B4B] tabular-nums">
              ~1.0%
            </p>
            <p className="mt-1 text-xs text-[#D4DAD2]">
              Quietly deducted every single year
            </p>
          </div>
          <div className="rounded-2xl border border-[#DFF264]/40 bg-[#243A24] p-5">
            <p className="text-xs text-[#DFF264]">Sikka Direct</p>
            <p className="mt-3 text-3xl font-semibold text-white tabular-nums">
              0.00%
            </p>
            <p className="mt-1 text-xs text-[#F5FCEB]">
              Zero distributor commission
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-xs">
          <span className="text-[#D4DAD2]">Fund house kickbacks</span>
          <span className="font-semibold text-[#DFF264]">Never accepted</span>
        </div>
      </div>

      {/* Scene 03: Personalized 3-Basket Blend */}
      <div
        className={`absolute inset-0 flex flex-col justify-between p-7 sm:p-9 transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
          activeIndex === 2
            ? "opacity-100 translate-y-0 scale-100"
            : "opacity-0 translate-y-6 scale-[0.98] pointer-events-none"
        }`}
      >
        <div className="flex items-center justify-between border-b border-white/10 pb-4">
          <span className="text-xs font-medium text-[#DFF264] tabular-nums">
            03 · Personalized Mix
          </span>
          <span className="text-xs text-[#9AA69A]">Built around your goals</span>
        </div>

        <div className="space-y-4">
          <p className="text-xl font-semibold tracking-tight sm:text-2xl">
            Adapted to your timeline &amp; existing holdings.
          </p>
          <div className="flex h-3.5 w-full overflow-hidden rounded-full bg-white/10">
            <div
              className="h-full bg-[#DFF264] transition-all duration-700"
              style={{ width: activeIndex === 2 ? "50%" : "0%" }}
            />
            <div
              className="h-full bg-[#C68B4B] transition-all duration-700 delay-75"
              style={{ width: activeIndex === 2 ? "35%" : "0%" }}
            />
            <div
              className="h-full bg-[#9AA69A] transition-all duration-700 delay-150"
              style={{ width: activeIndex === 2 ? "15%" : "0%" }}
            />
          </div>
          <div className="grid grid-cols-3 gap-2 pt-1 text-xs">
            <div className="rounded-xl bg-white/[0.05] p-3">
              <span className="block text-[#DFF264] font-semibold tabular-nums">
                50%
              </span>
              <span className="text-[#D4DAD2]">Mutual Funds</span>
            </div>
            <div className="rounded-xl bg-white/[0.05] p-3">
              <span className="block text-[#C68B4B] font-semibold tabular-nums">
                35%
              </span>
              <span className="text-[#D4DAD2]">Multi-Asset</span>
            </div>
            <div className="rounded-xl bg-white/[0.05] p-3">
              <span className="block text-[#D4DAD2] font-semibold tabular-nums">
                15%
              </span>
              <span className="text-[#D4DAD2]">Equity</span>
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-xs">
          <span className="text-[#D4DAD2]">Existing stocks &amp; funds</span>
          <span className="font-semibold text-[#DFF264]">Factored in first</span>
        </div>
      </div>

      {/* Scene 04: 1-Tap Consent & PAN Custody */}
      <div
        className={`absolute inset-0 flex flex-col justify-between p-7 sm:p-9 transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
          activeIndex === 3
            ? "opacity-100 translate-y-0 scale-100"
            : "opacity-0 translate-y-6 scale-[0.98] pointer-events-none"
        }`}
      >
        <div className="flex items-center justify-between border-b border-white/10 pb-4">
          <span className="text-xs font-medium text-[#DFF264] tabular-nums">
            04 · Direct Custody
          </span>
          <span className="text-xs text-[#9AA69A]">Zero Pooled Funds</span>
        </div>

        <div className="space-y-4">
          <div className="rounded-2xl border border-[#DFF264]/30 bg-[#243A24] p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs text-[#D4DAD2]">Rebalance Check-In</span>
              <span className="rounded-full bg-[#DFF264] px-2.5 py-0.5 text-[11px] font-semibold text-[#182418]">
                Awaiting Your Tap
              </span>
            </div>
            <p className="mt-3 text-lg font-semibold text-white">
              Trim overweight equity · Top up gold cushion
            </p>
            <p className="mt-1 text-xs text-[#D4DAD2]">
              Executes only inside your personal Demat &amp; Direct MF folios
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <span className="block text-[#9AA69A]">Auto-trading</span>
              <span className="mt-0.5 block font-semibold text-white">
                Always Off
              </span>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <span className="block text-[#9AA69A]">Lock-in period</span>
              <span className="mt-0.5 block font-semibold text-white">
                None · Liquid
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-xs">
          <span className="text-[#D4DAD2]">Custody owner</span>
          <span className="font-semibold text-[#DFF264]">100% Your PAN</span>
        </div>
      </div>
    </div>
  );
}

export function InvitationPortal() {
  const [selectedBasket, setSelectedBasket] = useState<BasketKey>("multi-asset");
  const [demoApproved, setDemoApproved] = useState<boolean>(false);
  const [checkupTab, setCheckupTab] = useState<"cas" | "estimate">("cas");
  const [portfolioLakhs, setPortfolioLakhs] = useState<number>(25);
  const [activeChapter, setActiveChapter] = useState<number>(0);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [scrolled, setScrolled] = useState<boolean>(false);

  const rootRef = useRef<HTMLDivElement>(null);
  const heroCardRef = useRef<HTMLDivElement>(null);

  const selectedIndex = BASKETS.findIndex((b) => b.id === selectedBasket);
  const activeSpec = BASKETS[selectedIndex] ?? BASKETS[1];

  useEffect(() => {
    setDemoApproved(false);
  }, [selectedBasket]);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 18);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const checkupMath = useMemo(() => {
    const principal = portfolioLakhs * 100_000;
    const direct10Y = principal * Math.pow(1.12, 10);
    const regular10Y = principal * Math.pow(1.11, 10);
    const hiddenDrain = Math.max(0, direct10Y - regular10Y);
    const regularPctWidth = Math.max(
      40,
      Math.round((regular10Y / direct10Y) * 100)
    );
    const sliderProgress = ((portfolioLakhs - 5) / (200 - 5)) * 100;
    return {
      principalLabel: formatInrCompact(principal),
      hiddenDrainLabel: formatInrCompact(hiddenDrain),
      direct10YLabel: formatInrCompact(direct10Y),
      regularPctWidth,
      sliderProgress,
    };
  }, [portfolioLakhs]);

  const ringSegments = useMemo(() => {
    const radius = 56;
    const circumference = 2 * Math.PI * radius;
    let cumulativePct = 0;
    return activeSpec.segments.map((seg) => {
      const dashLen = (seg.pct / 100) * circumference;
      const offset = -((cumulativePct / 100) * circumference);
      cumulativePct += seg.pct;
      return {
        ...seg,
        dashArray: `${Math.max(0, dashLen - 3.5)} ${circumference}`,
        dashOffset: offset,
      };
    });
  }, [activeSpec]);

  useEffect(() => {
    registerGsap();
  }, []);

  useGSAP(
    () => {
      registerGsap();
      const mm = gsap.matchMedia();

      mm.add("(prefers-reduced-motion: no-preference)", () => {
        // 1. Crisp masked hero reveal
        const heroTl = gsap.timeline({ defaults: { ease: "power3.out" } });
        heroTl
          .from(".gsap-hero-mask", {
            yPercent: 105,
            opacity: 0,
            duration: 0.75,
            stagger: 0.1,
          })
          .from(
            ".gsap-hero-fade",
            { y: 18, opacity: 0, duration: 0.55, stagger: 0.07 },
            "-=0.4"
          )
          .from(
            ".gsap-hero-stage",
            { y: 26, opacity: 0, scale: 0.97, duration: 0.75 },
            "-=0.55"
          );

        // 2. Interactive Check-up entrance
        gsap.from(".gsap-checkup-reveal", {
          y: 26,
          opacity: 0,
          duration: 0.65,
          stagger: 0.1,
          ease: "power3.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: "#checkup",
            start: "top 84%",
            once: true,
          },
        });

        // 3. Sticky Split-Screen Chapter Triggers
        const chapterEls = gsap.utils.toArray<HTMLElement>(".gsap-chapter-step");
        chapterEls.forEach((el, idx) => {
          ScrollTrigger.create({
            trigger: el,
            start: "top 55%",
            end: "bottom 45%",
            onEnter: () => setActiveChapter(idx),
            onEnterBack: () => setActiveChapter(idx),
          });
        });

        // 4. 3 Baskets staggered rise + bar fill draw
        gsap.from(".gsap-basket-card", {
          y: 30,
          opacity: 0,
          duration: 0.65,
          stagger: 0.1,
          ease: "power3.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: "#baskets",
            start: "top 82%",
            once: true,
          },
        });

        gsap.from(".gsap-basket-bar", {
          scaleX: 0,
          transformOrigin: "left center",
          duration: 0.85,
          stagger: 0.08,
          ease: "power3.out",
          scrollTrigger: {
            trigger: "#baskets",
            start: "top 78%",
            once: true,
          },
        });

        // 5. Trust Bento staggered reveal
        gsap.from(".gsap-bento-card", {
          y: 26,
          opacity: 0,
          duration: 0.6,
          stagger: 0.08,
          ease: "power3.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: "#trust",
            start: "top 84%",
            once: true,
          },
        });

        // 6. Closing dark card subtle scale-in
        gsap.from(".gsap-closing-band", {
          y: 28,
          scale: 0.985,
          opacity: 0,
          duration: 0.7,
          ease: "power3.out",
          clearProps: "opacity,transform",
          scrollTrigger: {
            trigger: ".gsap-closing-band",
            start: "top 88%",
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

  const handlePreviewBasketFromCard = (id: BasketKey) => {
    setSelectedBasket(id);
    const el = document.getElementById("request-invite");
    el?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div
      ref={rootRef}
      className="min-h-screen bg-[#FFFFFF] text-[#182418] selection:bg-[#DFF264] selection:text-[#182418]"
    >
      {/* Floating Architectural Header */}
      <header
        className={`sticky top-0 z-50 transition-all duration-300 ${
          scrolled
            ? "border-b border-[#182418]/10 bg-[#FFFFFF]/90 backdrop-blur-md shadow-[0_6px_24px_rgba(24,36,24,0.04)]"
            : "border-b border-transparent bg-[#FFFFFF]/80 backdrop-blur-sm"
        }`}
      >
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5 sm:px-8">
          <Link
            href="/"
            className="flex items-center gap-2.5 rounded-md"
            aria-label="Sikka Wealth Home"
          >
            <SikkaLogo />
          </Link>

          <nav
            aria-label="Primary"
            className="hidden md:flex items-center gap-8 text-sm font-medium text-[#4E5C48]"
          >
            <a
              href="#checkup"
              onClick={() => setCheckupTab("cas")}
              className="hover:text-[#182418] transition-colors"
            >
              Free X-Ray
            </a>
            <a
              href="#how-it-works"
              className="hover:text-[#182418] transition-colors"
            >
              How It Works
            </a>
            <a
              href="#baskets"
              className="hover:text-[#182418] transition-colors"
            >
              The 3 Baskets
            </a>
            <a href="#trust" className="hover:text-[#182418] transition-colors">
              Why Trust Us
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              href="/onboarding"
              className="hidden sm:inline-flex items-center justify-center rounded-full border border-[#182418]/15 px-4 py-2 text-sm font-medium text-[#182418] transition-colors hover:bg-[#F7F7F2]"
            >
              Open App
            </Link>
            <a
              href="#request-invite"
              className="inline-flex items-center justify-center rounded-full bg-[#182418] px-5 py-2 text-sm font-semibold text-white transition-[background-color,transform] duration-200 hover:bg-[#243A24] active:scale-[0.97]"
            >
              Request Invitation
            </a>
          </div>
        </div>
      </header>

      <main>
        {/* Hero Section */}
        <section
          id="request-invite"
          className="relative overflow-hidden border-b border-[#182418]/8 bg-gradient-to-b from-[#F5FCEB]/60 via-[#FFFFFF] to-[#FFFFFF]"
        >
          <div className="mx-auto grid max-w-6xl grid-cols-1 gap-12 px-5 py-14 sm:px-8 sm:py-22 lg:grid-cols-12 lg:items-center">
            {/* Left Editorial Column */}
            <div className="lg:col-span-7 space-y-6">
              <h1 className="font-display text-4xl font-semibold tracking-[-0.035em] text-[#182418] sm:text-5xl lg:text-[58px] lg:leading-[1.04]">
                <span className="block overflow-hidden pb-1">
                  <span className="gsap-hero-mask block">
                    Personalized portfolios
                  </span>
                </span>
                <span className="block overflow-hidden pb-1">
                  <span className="gsap-hero-mask block">
                    for your life—
                  </span>
                </span>
                <span className="block overflow-hidden pb-1">
                  <span className="gsap-hero-mask block text-[#4E5C48]">
                    held in your own account.
                  </span>
                </span>
              </h1>

              <p className="gsap-hero-fade max-w-xl text-base leading-relaxed text-[#4E5C48] sm:text-lg">
                You service your car every six months. When did your investments
                last get a real check-up? Sikka builds one clear plan from three
                disciplined baskets—with zero commissions.
              </p>

              <div className="gsap-hero-fade pt-1 space-y-2.5">
                <GoogleInviteButton variant="light" />
                <p className="text-xs text-[#6B756B]">
                  One tap with your Google account—nothing more. Our team will
                  reach out directly when your invite is ready.
                </p>
              </div>

              <div className="gsap-hero-fade grid max-w-lg grid-cols-3 gap-4 border-t border-[#182418]/10 pt-5">
                <div>
                  <p className="text-xl font-semibold tracking-tight text-[#182418] tabular-nums sm:text-2xl">
                    0%
                  </p>
                  <p className="mt-0.5 text-xs text-[#4E5C48]">
                    Hidden commissions
                  </p>
                </div>
                <div>
                  <p className="text-xl font-semibold tracking-tight text-[#182418] tabular-nums sm:text-2xl">
                    100%
                  </p>
                  <p className="mt-0.5 text-xs text-[#4E5C48]">
                    In your own account
                  </p>
                </div>
                <div>
                  <p className="text-xl font-semibold tracking-tight text-[#182418] tabular-nums sm:text-2xl">
                    3
                  </p>
                  <p className="mt-0.5 text-xs text-[#4E5C48]">
                    Core baskets, tailored
                  </p>
                </div>
              </div>
            </div>

            {/* Right Interactive Sikka App Preview */}
            <div className="gsap-hero-stage lg:col-span-5 [perspective:1200px]">
              <div
                ref={heroCardRef}
                onMouseMove={handleCardMouseMove}
                onMouseLeave={handleCardMouseLeave}
                className="relative rounded-[2rem] border border-[#182418]/12 bg-[#F7F7F2]/80 p-2 shadow-[0_28px_70px_rgba(24,36,24,0.09)] [transform-style:preserve-3d]"
              >
                <div className="rounded-[calc(2rem-0.5rem)] bg-white p-6 sm:p-7 [transform-style:preserve-3d]">
                  <div className="flex items-center justify-between border-b border-[#182418]/8 pb-4">
                    <div>
                      <p className="text-base font-semibold text-[#182418]">
                        {activeSpec.title} Portfolio
                      </p>
                      <p className="text-xs text-[#4E5C48]">
                        {activeSpec.tagline}
                      </p>
                    </div>
                    <span className="rounded-full bg-[#F5FCEB] px-3 py-1 text-xs font-semibold text-[#182418] tabular-nums">
                      {activeSpec.horizon}
                    </span>
                  </div>

                  {/* Gliding Segmented Control */}
                  <div
                    role="tablist"
                    aria-label="Preview portfolio basket"
                    className="relative mt-4 grid grid-cols-3 rounded-xl bg-[#F7F7F2] p-1 border border-[#182418]/8"
                  >
                    <div
                      aria-hidden="true"
                      className="pointer-events-none absolute top-1 bottom-1 left-1 w-[calc((100%-0.5rem)/3)] rounded-lg bg-[#182418] shadow-sm transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]"
                      style={{
                        transform: `translateX(${selectedIndex * 100}%)`,
                      }}
                    />
                    {BASKETS.map((b) => {
                      const active = b.id === selectedBasket;
                      return (
                        <button
                          key={b.id}
                          type="button"
                          role="tab"
                          aria-selected={active}
                          onClick={() => setSelectedBasket(b.id)}
                          className={`relative z-10 rounded-lg py-2 text-xs font-medium transition-colors duration-200 cursor-pointer ${
                            active
                              ? "text-[#DFF264] font-semibold"
                              : "text-[#4E5C48] hover:text-[#182418]"
                          }`}
                        >
                          {b.title}
                        </button>
                      );
                    })}
                  </div>

                  {/* Animated SVG Donut Ring + Breakdown */}
                  <div className="mt-6 grid grid-cols-12 items-center gap-4 [transform:translateZ(18px)]">
                    <div className="relative col-span-5 flex items-center justify-center">
                      <svg
                        width="134"
                        height="134"
                        viewBox="0 0 136 136"
                        className="-rotate-90"
                        aria-hidden="true"
                      >
                        <circle
                          cx="68"
                          cy="68"
                          r="56"
                          fill="none"
                          stroke="#F2EFE8"
                          strokeWidth="13"
                        />
                        {ringSegments.map((seg) => (
                          <circle
                            key={seg.label}
                            cx="68"
                            cy="68"
                            r="56"
                            fill="none"
                            stroke={seg.lightColor}
                            strokeWidth="13"
                            strokeLinecap="butt"
                            strokeDasharray={seg.dashArray}
                            strokeDashoffset={seg.dashOffset}
                            className="transition-[stroke-dasharray,stroke-dashoffset] duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]"
                          />
                        ))}
                      </svg>
                      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
                        <span className="text-sm font-semibold text-[#182418] tabular-nums">
                          100%
                        </span>
                        <span className="text-[10px] font-medium text-[#4E5C48]">
                          Direct
                        </span>
                      </div>
                    </div>

                    <div className="col-span-7 space-y-3">
                      {activeSpec.segments.map((seg) => (
                        <div
                          key={seg.label}
                          className="flex items-center justify-between text-xs"
                        >
                          <span className="inline-flex items-center gap-2 text-[#4E5C48]">
                            <span
                              className="h-2.5 w-2.5 rounded-sm transition-colors duration-300"
                              style={{ backgroundColor: seg.lightColor }}
                            />
                            {seg.label}
                          </span>
                          <span className="font-semibold text-[#182418] tabular-nums">
                            {seg.pct}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Interactive 1-Tap Approve Micro-Demo */}
                  <div className="mt-6 flex items-center justify-between rounded-2xl bg-[#F5FCEB] border border-[#182418]/10 px-4 py-3 [transform:translateZ(30px)]">
                    <div>
                      <p className="text-xs font-semibold text-[#182418]">
                        {demoApproved
                          ? "Rebalance Approved"
                          : "1-Tap Rebalance Ready"}
                      </p>
                      <p className="text-[11px] text-[#4E5C48]">
                        {demoApproved
                          ? "Routed to your own account · ₹0 commission"
                          : "Held in your own account · ₹0 commission"}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setDemoApproved((prev) => !prev)}
                      className={`rounded-full px-3.5 py-1.5 text-[11px] font-semibold transition-all duration-200 cursor-pointer active:scale-95 ${
                        demoApproved
                          ? "bg-[#16A34A] text-white"
                          : "bg-[#182418] text-[#DFF264] hover:bg-[#243A24]"
                      }`}
                    >
                      {demoApproved ? "✓ Approved" : "Approve"}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Interactive Portfolio Check-Up */}
        <section
          id="checkup"
          className="border-b border-[#182418]/8 bg-[#F7F7F2]/80 py-18 sm:py-22"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-start">
              <div className="gsap-checkup-reveal lg:col-span-5 space-y-4 lg:pt-2">
                <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  {checkupTab === "cas"
                    ? "Free Portfolio X-Ray. In 60 seconds."
                    : "See what regular plans quietly cost you."}
                </h2>
                <p className="text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                  {checkupTab === "cas"
                    ? "Upload your CAMS, KFintech, NSDL, or CDSL statement to see your exact Regular-plan fee gap, stock overlap, and asset split—read-only and processed strictly in memory."
                    : "Traditional mutual fund distributors deduct a hidden yearly commission from your returns. Drag to your portfolio size to see the 10-year difference."}
                </p>
              </div>

              <div className="gsap-checkup-reveal lg:col-span-7 rounded-[2rem] border border-[#182418]/10 bg-white p-6 sm:p-8 shadow-[0_20px_50px_rgba(24,36,24,0.05)]">
                {/* Gliding Mode Switcher */}
                <div
                  role="tablist"
                  aria-label="Portfolio Check-Up Mode"
                  className="relative mb-6 grid grid-cols-2 rounded-xl border border-[#182418]/8 bg-[#F7F7F2] p-1"
                >
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute top-1 bottom-1 left-1 w-[calc((100%-0.5rem)/2)] rounded-lg bg-[#182418] shadow-sm transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]"
                    style={{
                      transform: `translateX(${checkupTab === "cas" ? 0 : 100}%)`,
                    }}
                  />
                  <button
                    type="button"
                    role="tab"
                    aria-selected={checkupTab === "cas"}
                    onClick={() => setCheckupTab("cas")}
                    className={`relative z-10 rounded-lg py-2 text-xs font-medium transition-colors duration-200 cursor-pointer ${
                      checkupTab === "cas"
                        ? "text-[#DFF264] font-semibold"
                        : "text-[#4E5C48] hover:text-[#182418]"
                    }`}
                  >
                    Upload Your CAS PDF
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={checkupTab === "estimate"}
                    onClick={() => setCheckupTab("estimate")}
                    className={`relative z-10 rounded-lg py-2 text-xs font-medium transition-colors duration-200 cursor-pointer ${
                      checkupTab === "estimate"
                        ? "text-[#DFF264] font-semibold"
                        : "text-[#4E5C48] hover:text-[#182418]"
                    }`}
                  >
                    Quick Estimate
                  </button>
                </div>

                {checkupTab === "cas" ? (
                  <FreePortfolioXray />
                ) : (
                  <div>
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <label
                    htmlFor="portfolio-size-slider"
                    className="text-sm font-medium text-[#4E5C48]"
                  >
                    Your Portfolio Size
                  </label>
                  <span className="font-display text-3xl font-semibold text-[#182418] tabular-nums">
                    {checkupMath.principalLabel}
                  </span>
                </div>

                {/* Quick-pick preset chips */}
                <div className="mt-3 flex flex-wrap gap-2">
                  {QUICK_AMOUNTS.map((amt) => {
                    const active = portfolioLakhs === amt;
                    return (
                      <button
                        key={amt}
                        type="button"
                        onClick={() => setPortfolioLakhs(amt)}
                        className={`rounded-full px-3 py-1 text-xs font-medium transition-all cursor-pointer tabular-nums ${
                          active
                            ? "bg-[#182418] text-[#DFF264]"
                            : "bg-[#F7F7F2] text-[#4E5C48] hover:bg-[#ECEEE7] hover:text-[#182418]"
                        }`}
                      >
                        {amt >= 100 ? `₹${amt / 100} Cr` : `₹${amt} L`}
                      </button>
                    );
                  })}
                </div>

                {/* Custom tactile range track */}
                <div className="relative mt-5 flex items-center">
                  <div className="pointer-events-none h-2 w-full rounded-full bg-[#ECEEE7] overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#182418] transition-all duration-150"
                      style={{ width: `${checkupMath.sliderProgress}%` }}
                    />
                  </div>
                  <input
                    id="portfolio-size-slider"
                    type="range"
                    min={5}
                    max={200}
                    step={5}
                    value={portfolioLakhs}
                    onChange={(e) => setPortfolioLakhs(Number(e.target.value))}
                    className="absolute inset-0 h-full w-full opacity-0 cursor-pointer"
                  />
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute h-5 w-5 -translate-x-1/2 rounded-full border-2 border-[#182418] bg-[#DFF264] shadow-sm transition-all duration-150"
                    style={{ left: `${checkupMath.sliderProgress}%` }}
                  />
                </div>

                <div className="mt-2 flex justify-between text-[11px] text-[#6B756B] tabular-nums">
                  <span>₹5 L</span>
                  <span>₹50 L</span>
                  <span>₹1 Cr</span>
                  <span>₹2 Cr</span>
                </div>

                <div className="mt-6 space-y-4 border-t border-[#182418]/10 pt-5">
                  <div>
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-[#182418]">
                        Sikka Direct Plans (₹0 commission)
                      </span>
                      <span className="font-semibold text-[#182418] tabular-nums">
                        {checkupMath.direct10YLabel}
                      </span>
                    </div>
                    <div className="mt-1.5 h-2.5 w-full rounded-full bg-[#F5FCEB] overflow-hidden">
                      <div className="h-full w-full rounded-full bg-[#182418]" />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-[#4E5C48]">
                        Typical Regular Plans (~1%/yr hidden commission)
                      </span>
                      <span className="font-semibold text-[#C68B4B] tabular-nums">
                        −{checkupMath.hiddenDrainLabel} lost over 10 yrs
                      </span>
                    </div>
                    <div className="mt-1.5 h-2.5 w-full rounded-full bg-[#F7F7F2] overflow-hidden">
                      <div
                        className="h-full w-full origin-left rounded-full bg-[#C68B4B]/80 transition-transform duration-300"
                        style={{
                          transform: `scaleX(${checkupMath.regularPctWidth / 100})`,
                        }}
                      />
                    </div>
                  </div>
                </div>

                <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-t border-[#182418]/10 pt-5">
                  <span className="text-xs font-medium text-[#182418]">
                    Keep{" "}
                    <span className="font-semibold text-[#16A34A] tabular-nums">
                      {checkupMath.hiddenDrainLabel}
                    </span>{" "}
                    more in your own account over 10 years.
                  </span>
                  <button
                    type="button"
                    onClick={() => setCheckupTab("cas")}
                    className="group inline-flex items-center justify-center gap-2.5 rounded-full bg-[#182418] pl-5 pr-2 py-2 text-xs font-semibold text-[#DFF264] transition-all duration-200 hover:bg-[#243A24] active:scale-[0.98] cursor-pointer"
                  >
                    <span>Scan Your Real CAS PDF</span>
                    <span className="flex h-6 w-6 items-center justify-center rounded-full bg-white/10 text-[#DFF264] transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5">
                      ↗
                    </span>
                  </button>
                </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </section>

        {/* Sticky Split-Screen Visual Story (Replaces Horizontal Beige Boxes) */}
        <section
          id="how-it-works"
          className="border-b border-[#182418]/8 bg-[#FFFFFF] py-20 sm:py-24"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
              How Sikka works for you.
            </h2>

            <div className="mt-12 grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-start">
              {/* Left Scrolling Chapters */}
              <div className="lg:col-span-6 space-y-5">
                {CHAPTERS.map((ch, idx) => {
                  const active = activeChapter === idx;
                  return (
                    <button
                      key={ch.num}
                      type="button"
                      onClick={() => setActiveChapter(idx)}
                      className={`gsap-chapter-step w-full text-left rounded-3xl border p-6 sm:p-7 transition-all duration-300 cursor-pointer ${
                        active
                          ? "border-[#182418]/20 bg-[#F5FCEB]/60 shadow-[0_14px_34px_rgba(24,36,24,0.06)] opacity-100"
                          : "border-[#182418]/8 bg-white opacity-60 hover:opacity-90"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span
                          className={`inline-flex h-8 w-8 items-center justify-center rounded-full text-xs font-semibold tabular-nums transition-colors ${
                            active
                              ? "bg-[#182418] text-[#DFF264]"
                              : "bg-[#F7F7F2] text-[#4E5C48]"
                          }`}
                        >
                          {ch.num}
                        </span>
                        <span className="text-xs font-medium text-[#4E5C48] tabular-nums">
                          {ch.metricValue}
                        </span>
                      </div>

                      <h3 className="mt-4 font-display text-xl font-semibold tracking-tight text-[#182418] sm:text-2xl">
                        {ch.title}
                      </h3>
                      <p className="mt-2.5 text-sm leading-relaxed text-[#4E5C48]">
                        {ch.desc}
                      </p>
                    </button>
                  );
                })}
              </div>

              {/* Right Pinned Interactive Stage */}
              <div className="lg:col-span-6 lg:sticky lg:top-24">
                <StageVisual activeIndex={activeChapter} />
                <div className="mt-4 flex items-center justify-center gap-2">
                  {CHAPTERS.map((ch, idx) => (
                    <button
                      key={ch.num}
                      type="button"
                      aria-label={`View step ${ch.num}`}
                      onClick={() => setActiveChapter(idx)}
                      className={`h-1.5 rounded-full transition-all duration-300 cursor-pointer ${
                        activeChapter === idx
                          ? "w-8 bg-[#182418]"
                          : "w-2 bg-[#182418]/20 hover:bg-[#182418]/40"
                      }`}
                    />
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* The 3 Core Baskets */}
        <section id="baskets" className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
          <h2 className="max-w-2xl font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
            Three disciplined portfolios. Personalized around you.
          </h2>

          <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-3">
            {BASKETS.map((basket) => (
              <div
                key={basket.id}
                className={`gsap-basket-card group flex flex-col justify-between rounded-3xl border p-7 transition-all duration-300 hover:-translate-y-1 ${
                  basket.dark
                    ? "bg-[#182418] text-white border-[#182418] shadow-[0_22px_50px_rgba(24,36,24,0.16)] hover:border-[#DFF264]/70"
                    : "bg-[#F7F7F2] text-[#182418] border-[#182418]/10 hover:bg-white hover:shadow-[0_18px_40px_rgba(24,36,24,0.07)] hover:border-[#182418]/25"
                }`}
              >
                <div>
                  <div className="flex items-baseline justify-between gap-2">
                    <h3
                      className={`font-display text-2xl font-semibold ${
                        basket.dark ? "text-white" : "text-[#182418]"
                      }`}
                    >
                      {basket.title}
                    </h3>
                    <span
                      className={`text-xs font-medium tabular-nums ${
                        basket.dark ? "text-[#DFF264]" : "text-[#4E5C48]"
                      }`}
                    >
                      {basket.horizon}
                    </span>
                  </div>

                  <p
                    className={`mt-1.5 text-xs font-medium ${
                      basket.dark ? "text-[#DFF264]" : "text-[#5F7A1E]"
                    }`}
                  >
                    {basket.mix}
                  </p>

                  {/* Animated Allocation Bar */}
                  <div className="mt-5 flex h-2 w-full overflow-hidden rounded-full bg-black/10">
                    {basket.segments.map((seg) => (
                      <div
                        key={seg.label}
                        className="gsap-basket-bar h-full"
                        style={{
                          width: `${seg.pct}%`,
                          backgroundColor: seg.color,
                        }}
                        title={`${seg.label}: ${seg.pct}%`}
                      />
                    ))}
                  </div>

                  <p
                    className={`mt-4 text-sm leading-relaxed ${
                      basket.dark ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                    }`}
                  >
                    {basket.summary}
                  </p>

                  <ul className="mt-6 space-y-2.5 border-t border-current/10 pt-5 text-sm">
                    {basket.highlights.map((item) => (
                      <li key={item} className="flex items-start gap-2.5">
                        <span
                          className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${
                            basket.dark ? "bg-[#DFF264]" : "bg-[#16A34A]"
                          }`}
                        />
                        <span
                          className={
                            basket.dark ? "text-[#F5FCEB]" : "text-[#182418]"
                          }
                        >
                          {item}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-7 flex items-center justify-between border-t border-current/10 pt-4">
                  <button
                    type="button"
                    onClick={() => handlePreviewBasketFromCard(basket.id)}
                    className={`inline-flex items-center gap-1.5 text-sm font-semibold transition-transform duration-200 group-hover:translate-x-0.5 cursor-pointer ${
                      basket.dark ? "text-[#DFF264]" : "text-[#182418]"
                    }`}
                  >
                    Preview &amp; request invite →
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Trust Bento Grid */}
        <section
          id="trust"
          className="border-y border-[#182418]/8 bg-[#F7F7F2]/70 py-20"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <h2 className="max-w-2xl font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
              The process is ours. The investments are yours.
            </h2>

            <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-12">
              {TRUST_BENTO.map((card) => (
                <div
                  key={card.id}
                  className={`gsap-bento-card rounded-3xl border p-7 sm:p-8 transition-all duration-300 hover:-translate-y-0.5 ${card.span} ${
                    card.dark
                      ? "bg-[#182418] text-white border-[#182418] shadow-[0_20px_50px_rgba(24,36,24,0.14)]"
                      : "bg-white text-[#182418] border-[#182418]/10 hover:border-[#182418]/25 hover:shadow-[0_14px_34px_rgba(24,36,24,0.05)]"
                  }`}
                >
                  <div
                    className={`inline-flex h-10 w-10 items-center justify-center rounded-2xl ${
                      card.dark
                        ? "bg-[#243A24] text-[#DFF264]"
                        : "bg-[#F5FCEB] text-[#182418]"
                    }`}
                  >
                    {card.icon}
                  </div>

                  <h3
                    className={`mt-5 font-display text-xl font-semibold ${
                      card.dark ? "text-white" : "text-[#182418]"
                    }`}
                  >
                    {card.title}
                  </h3>
                  <p
                    className={`mt-2.5 max-w-xl text-sm leading-relaxed ${
                      card.dark ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                    }`}
                  >
                    {card.desc}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Smooth Grid-Height FAQ Accordion */}
        <section className="mx-auto max-w-4xl px-5 py-20 sm:px-8">
          <h2 className="text-center font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
            Clear answers, no fine print.
          </h2>

          <div className="mt-10 divide-y divide-[#182418]/10 rounded-3xl border border-[#182418]/10 bg-white">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div key={item.q} className="px-6 py-5">
                  <button
                    type="button"
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center justify-between gap-4 text-left cursor-pointer"
                  >
                    <span className="text-sm font-semibold text-[#182418] sm:text-base">
                      {item.q}
                    </span>
                    <span
                      className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#F7F7F2] text-sm font-semibold text-[#182418] transition-transform duration-300 ${
                        isOpen ? "rotate-45 bg-[#182418] text-[#DFF264]" : ""
                      }`}
                    >
                      +
                    </span>
                  </button>
                  <div
                    className={`grid transition-[grid-template-rows,opacity] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                      isOpen
                        ? "grid-rows-[1fr] opacity-100"
                        : "grid-rows-[0fr] opacity-0"
                    }`}
                  >
                    <div className="overflow-hidden">
                      <p className="pt-3 text-sm leading-relaxed text-[#4E5C48]">
                        {item.a}
                      </p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Closing Invitation Band */}
        <section className="mx-auto max-w-6xl px-5 pb-20 sm:px-8">
          <div className="gsap-closing-band rounded-3xl bg-[#182418] px-7 py-12 text-white shadow-[0_28px_70px_rgba(24,36,24,0.16)] sm:px-12 sm:py-16">
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-7 space-y-3">
                <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  Ready for calmer, clearer investing?
                </h2>
                <p className="max-w-xl text-sm leading-relaxed text-[#D4DAD2] sm:text-base">
                  Request your invitation in one tap with Google. We onboard new
                  members in batches and will email you directly with your
                  personal invite to the Sikka app.
                </p>
              </div>
              <div className="lg:col-span-5 lg:flex lg:justify-end">
                <GoogleInviteButton variant="dark" compact />
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Clean Footer */}
      <footer className="border-t border-[#182418]/10 bg-[#F7F7F2]/60">
        <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-1.5">
              <SikkaLogo />
              <p className="text-xs text-[#6B756B]">
                The process is ours. The investments are yours.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-6 text-xs font-medium text-[#4E5C48]">
              <Link
                href="/disclosures"
                className="hover:text-[#182418] transition-colors"
              >
                Disclosures
              </Link>
              <a
                href="mailto:support@sikkawealth.in"
                className="hover:text-[#182418] transition-colors"
              >
                support@sikkawealth.in
              </a>
            </div>
          </div>

          <div className="mt-6 border-t border-[#182418]/8 pt-5 text-[11px] leading-relaxed text-[#6B756B]">
            <p>
              Sikka Wealth is currently in invitation-only early access.
              Information on this site is for general educational awareness and
              early-access registration only and does not constitute
              personalized investment advice or a solicitation to buy or sell
              any security. Mutual fund and equity investments are subject to
              market risks; please read all scheme-related documents carefully.
            </p>
            <p className="mt-2">
              © {new Date().getFullYear()} Sikka Wealth. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
