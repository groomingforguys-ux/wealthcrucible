"use client";

import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  ChevronDown,
  LockOpen,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { gsap, registerGsap, SplitText } from "@/lib/gsap";

interface CustodyPillar {
  title: string;
  description: string;
  icon: "demat" | "consent" | "exit";
}

const CUSTODY_PILLARS: CustodyPillar[] = [
  {
    title: "Your Demat, Your Name",
    description:
      "Shares and ETFs sit directly in your CDSL or NSDL Demat account. SikkaWealth never pools or touches your funds.",
    icon: "demat",
  },
  {
    title: "Explicit 2FA Consent",
    description:
      "Every rebalance order requires your one-tap broker approval. Nothing executes without your 2FA confirmation.",
    icon: "consent",
  },
  {
    title: "Zero Exit Loads or Lock-Ins",
    description:
      "Pause rebalancing, modify your target allocation, or exit any basket or custom portfolio anytime without penalty.",
    icon: "exit",
  },
];

interface FaqItem {
  id: string;
  question: string;
  answer: string;
}

const FAQ_ITEMS: FaqItem[] = [
  {
    id: "baskets-vs-personalized",
    question:
      "How do the 3 curated baskets differ from the Personalized Engine?",
    answer:
      "Sikka SHIELD (11.2% target CAGR), CORE (18.4%), and EDGE (24.6%) are pre-built institutional model portfolios with standardized quarterly drift checks. The Personalized Engine in the studio calibrates a 1-of-1 equity, gold, and debt mix to your exact capital, time horizon, and risk comfort—with custom drift bands and Section 112A tax-lot awareness.",
  },
  {
    id: "broker-support",
    question: "Which brokers and Demat accounts are supported?",
    answer:
      "SikkaWealth connects seamlessly with leading Indian brokers including Zerodha, Dhan, Angel One, and Upstox. Your equities and ETFs are held directly in your existing CDSL or NSDL Demat account with no new custody account required.",
  },
  {
    id: "rebalancing-frequency",
    question: "How often do portfolios rebalance, and do I approve every trade?",
    answer:
      "Curated baskets run quarterly drift checks (or trigger when an asset sleeve drifts beyond ±3.5%), while personalized portfolios follow your custom drift band (such as ±2.5% tax-lot aware). Every rebalance sends a transparent order preview—trades execute only after you approve with your broker's 2FA.",
  },
  {
    id: "demat-custody",
    question: "Can SikkaWealth ever withdraw funds or move shares without me?",
    answer:
      "No. SikkaWealth is 100% non-custodial. We do not hold client money, cannot initiate fund withdrawals, and cannot place orders without your explicit 2FA broker authorization.",
  },
  {
    id: "lock-in-tax",
    question: "Are there lock-in periods, and how does Section 112A harvesting work?",
    answer:
      "There are zero lock-in periods and zero exit loads. Because you own individual lots in your Demat account rather than pooled mutual fund units, you can systematically harvest up to ₹1,25,000 of long-term capital gains tax-free each financial year under Section 112A to step up your cost basis.",
  },
];

function PillarIcon({ kind }: { kind: CustodyPillar["icon"] }) {
  if (kind === "demat") {
    return <ShieldCheck className="h-5 w-5 text-[#DFF264]" />;
  }
  if (kind === "consent") {
    return <UserCheck className="h-5 w-5 text-[#DFF264]" />;
  }
  return <LockOpen className="h-5 w-5 text-[#DFF264]" />;
}

export default function CalculatorAndFaq() {
  const [openFaqId, setOpenFaqId] = useState<string>(FAQ_ITEMS[0].id);

  const advantageHeadingRef = useRef<HTMLHeadingElement | null>(null);
  const pillarsGridRef = useRef<HTMLDivElement | null>(null);
  const faqHeadingRef = useRef<HTMLHeadingElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    registerGsap();
    let cancelled = false;
    let ctx: gsap.Context | null = null;

    const initMotion = () => {
      if (cancelled) return;
      ctx = gsap.context(() => {
        const headings = [
          advantageHeadingRef.current,
          faqHeadingRef.current,
        ].filter((el): el is HTMLHeadingElement => el !== null);

        headings.forEach((heading) => {
          const split = new SplitText(heading, {
            type: "lines",
            mask: "lines",
          });
          gsap.from(split.lines, {
            yPercent: 105,
            duration: 0.8,
            stagger: 0.08,
            ease: "power4.out",
            scrollTrigger: {
              trigger: heading,
              start: "top 85%",
              once: true,
            },
          });
        });

        if (pillarsGridRef.current) {
          const cards = pillarsGridRef.current.children;
          gsap.from(cards, {
            y: 28,
            opacity: 0,
            duration: 0.7,
            stagger: 0.1,
            ease: "power3.out",
            scrollTrigger: {
              trigger: pillarsGridRef.current,
              start: "top 82%",
              once: true,
            },
          });
        }
      });
    };

    if (document.fonts?.ready) {
      document.fonts.ready.then(initMotion);
    } else {
      initMotion();
    }

    return () => {
      cancelled = true;
      ctx?.revert();
    };
  }, []);

  const toggleFaq = (id: string) => {
    setOpenFaqId((prev) => (prev === id ? "" : id));
  };

  return (
    <footer
      id="faq"
      className="bg-[#182418] text-white py-24 border-t border-white/10 overflow-x-clip"
    >
      <div className="max-w-[1380px] mx-auto px-6 md:px-12">
        {/* 3-Pillar Custody Guarantee Strip */}
        <div id="advantage" className="pb-20 border-b border-white/10">
          <div className="max-w-2xl">
            <span className="inline-flex items-center rounded-full border border-white/15 bg-[#223222] px-3.5 py-1.5 text-xs font-medium text-[#B4C0B4]">
              Direct Demat Advantage
            </span>
            <h2
              ref={advantageHeadingRef}
              className="font-display mt-5 text-3xl sm:text-4xl font-bold tracking-[-0.03em] leading-[1.08] text-white"
            >
              Built on non-custodial Demat ownership.
            </h2>
          </div>

          <div
            ref={pillarsGridRef}
            className="mt-10 grid gap-6 md:grid-cols-3"
          >
            {CUSTODY_PILLARS.map((pillar) => (
              <div
                key={pillar.title}
                className="rounded-2xl border border-white/10 bg-[#223222] p-7 flex flex-col justify-between"
              >
                <div>
                  <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#182418] border border-white/10">
                    <PillarIcon kind={pillar.icon} />
                  </div>
                  <h3 className="font-display mt-5 text-lg font-bold tracking-[-0.02em] text-white">
                    {pillar.title}
                  </h3>
                  <p className="font-sans mt-2.5 text-sm leading-relaxed text-[#B4C0B4]">
                    {pillar.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Clean Accordion FAQ */}
        <div className="pt-20 grid gap-12 lg:grid-cols-12 lg:gap-16">
          <div className="lg:col-span-5">
            <span className="inline-flex items-center rounded-full border border-white/15 bg-[#223222] px-3.5 py-1.5 text-xs font-medium text-[#B4C0B4]">
              Custody, Consent &amp; Clarity
            </span>
            <h2
              ref={faqHeadingRef}
              className="font-display mt-5 text-3xl sm:text-4xl font-bold tracking-[-0.03em] leading-[1.08] text-white"
            >
              Questions, answered plainly.
            </h2>
            <p className="font-sans mt-4 text-base text-[#B4C0B4] leading-relaxed max-w-md">
              Understand how the 3 curated baskets, Personalized Engine, and
              explicit 2FA broker execution work together.
            </p>

            <div className="mt-8">
              <a
                href="#studio"
                className="group inline-flex items-center gap-2 rounded-full bg-[#DFF264] px-5 py-2.5 text-sm font-medium text-[#182418] transition-all duration-200 hover:bg-[#e8f686] active:scale-[0.98]"
              >
                <span>Build My Portfolio</span>
                <span
                  aria-hidden="true"
                  className="relative inline-flex h-4 w-4 overflow-hidden"
                >
                  <ArrowRight className="h-4 w-4 transition-transform duration-300 ease-out group-hover:translate-x-full" />
                  <ArrowRight className="absolute inset-0 h-4 w-4 -translate-x-full transition-transform duration-300 ease-out group-hover:translate-x-0" />
                </span>
              </a>
            </div>
          </div>

          <div className="lg:col-span-7">
            <div className="divide-y divide-white/10 border-y border-white/10">
              {FAQ_ITEMS.map((item) => {
                const isOpen = openFaqId === item.id;
                return (
                  <div key={item.id} className="py-5">
                    <button
                      type="button"
                      onClick={() => toggleFaq(item.id)}
                      aria-expanded={isOpen}
                      aria-controls={`faq-panel-${item.id}`}
                      className="flex w-full items-start justify-between gap-4 text-left focus:outline-none group"
                    >
                      <span className="font-display text-base sm:text-lg font-medium text-white group-hover:text-[#DFF264] transition-colors">
                        {item.question}
                      </span>
                      <ChevronDown
                        className={`mt-1 h-5 w-5 shrink-0 text-[#B4C0B4] transition-transform duration-200 ${
                          isOpen ? "rotate-180 text-[#DFF264]" : ""
                        }`}
                      />
                    </button>
                    {isOpen && (
                      <div
                        id={`faq-panel-${item.id}`}
                        className="mt-3 pr-8 text-sm sm:text-base leading-relaxed text-[#B4C0B4]"
                      >
                        {item.answer}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Minimal, Honest Footer */}
        <div className="mt-20 border-t border-white/10 pt-12">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3">
              <svg
                width="26"
                height="26"
                viewBox="0 0 28 28"
                fill="none"
                aria-hidden="true"
                className="shrink-0"
              >
                <rect
                  x="2"
                  y="2"
                  width="24"
                  height="24"
                  rx="7"
                  stroke="#DFF264"
                  strokeWidth="1.75"
                />
                <path
                  d="M9 19L19 9M12 9H19V16"
                  stroke="#FFFFFF"
                  strokeWidth="1.75"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <div>
                <p className="font-display text-lg font-bold tracking-[-0.02em] text-white">
                  SikkaWealth
                </p>
                <p className="text-xs text-[#B4C0B4]">
                  Direct Demat Portfolio Architecture &amp; Personalized
                  Rebalancing
                </p>
              </div>
            </div>

            <nav
              aria-label="Footer navigation"
              className="flex flex-wrap items-center gap-6 text-sm text-[#B4C0B4]"
            >
              <a
                href="#baskets"
                className="hover:text-[#DFF264] transition-colors"
              >
                3 Baskets
              </a>
              <a
                href="#studio"
                className="hover:text-[#DFF264] transition-colors"
              >
                Personalized Engine
              </a>
              <a
                href="#advantage"
                className="hover:text-[#DFF264] transition-colors"
              >
                Demat Advantage
              </a>
              <a
                href="#faq"
                className="hover:text-[#DFF264] transition-colors"
              >
                FAQ
              </a>
            </nav>
          </div>

          <div className="mt-8 space-y-3 rounded-xl border border-white/10 bg-[#223222] p-6 text-xs leading-relaxed text-[#B4C0B4]">
            <p className="font-medium text-white">
              SEBI &amp; Market Risk Disclosures
            </p>
            <p>
              Investments in the securities market are subject to market risks.
              Read all related documents carefully before investing. Target
              CAGRs, historical drawdown guardrails, and backtest curves are
              illustrative and do not guarantee future performance or capital
              protection.
            </p>
            <p>
              Direct Demat fee and Section 112A (₹1,25,000 annual LTCG
              exemption) tax savings estimates are mathematical illustrations
              based on stated assumptions. Actual tax liability depends on your
              tax slab, holding periods, realized gains, and applicable Income
              Tax Act rules.
            </p>
            <p>
              Demat custody and trade execution are provided directly by your
              SEBI-registered broker and depository participant (CDSL/NSDL).
              SikkaWealth does not pool client funds or execute orders without
              your explicit 2FA approval.
            </p>
          </div>

          <div className="mt-8 flex flex-wrap items-center justify-between gap-4 text-xs text-[#B4C0B4]">
            <span>© 2026 SikkaWealth. All rights reserved.</span>
            <span>Direct Demat Custody · CDSL &amp; NSDL</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
