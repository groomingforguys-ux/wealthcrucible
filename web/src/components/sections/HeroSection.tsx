"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, Menu, ShieldCheck, X } from "lucide-react";
import SikkaLogo from "@/components/SikkaLogo";
import {
  SIKKA_V1_FALLBACK_BASKETS,
  SIKKA_V1_FALLBACK_FUNNEL,
} from "@/data/sikkaV1";
import {
  fetchSikkaV1Baskets,
  fetchSikkaV1Funnel,
  type SikkaV1Basket,
  type SikkaV1BasketId,
  type SikkaV1FunnelResponse,
} from "@/lib/sikkaV1Api";

const BASKET_ORDER: SikkaV1BasketId[] = ["aggressive", "balanced", "conservative"];

const NAV_ITEMS = [
  { label: "Baskets", href: "#baskets" },
  { label: "Method", href: "#method" },
  { label: "App", href: "/app" },
  { label: "FAQ", href: "#faq" },
] as const;

export function HeroSection() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeId, setActiveId] = useState<SikkaV1BasketId>("balanced");
  const [baskets, setBaskets] = useState<SikkaV1Basket[]>(
    SIKKA_V1_FALLBACK_BASKETS.baskets
  );
  const [funnel, setFunnel] = useState<SikkaV1FunnelResponse>(
    SIKKA_V1_FALLBACK_FUNNEL
  );
  const [fraudNoticeOpen, setFraudNoticeOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchSikkaV1Baskets(), fetchSikkaV1Funnel()])
      .then(([basketPayload, funnelPayload]) => {
        if (cancelled) return;
        setBaskets(basketPayload.baskets);
        setFunnel(funnelPayload);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!mobileMenuOpen && !fraudNoticeOpen) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [fraudNoticeOpen, mobileMenuOpen]);

  const active =
    baskets.find((basket) => basket.id === activeId) ?? baskets[1] ?? baskets[0];

  return (
    <div className="bg-[#F7F7F2] text-[#182418] overflow-x-clip">
      <header className="fixed top-0 left-0 right-0 z-40 border-b border-[#182418]/10 bg-[#F7F7F2]/95 backdrop-blur-md">
        <div className="mx-auto flex h-[68px] max-w-[1240px] items-center justify-between gap-4 px-6">
          <a href="#" aria-label="Sikka Wealth home" className="min-h-11">
            <SikkaLogo size={28} showWordmark />
          </a>

          <nav className="hidden items-center gap-7 md:flex" aria-label="Primary navigation">
            {NAV_ITEMS.map((item) => (
              <a
                key={item.label}
                href={item.href}
                className="text-[13px] font-medium text-[#526052] transition-colors hover:text-[#182418]"
              >
                {item.label}
              </a>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <a
              href="/app"
              className="hidden rounded-full bg-[#182418] px-5 py-2.5 text-[13px] font-semibold text-[#F5FCEB] transition-transform hover:bg-[#243A24] active:scale-[0.98] sm:inline-flex"
            >
              Open app
            </a>
            <button
              type="button"
              aria-label={mobileMenuOpen ? "Close navigation" : "Open navigation"}
              aria-expanded={mobileMenuOpen}
              onClick={() => setMobileMenuOpen((open) => !open)}
              className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#182418]/15 md:hidden"
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </header>

      {mobileMenuOpen ? (
        <div className="fixed inset-0 z-30 bg-[#F7F7F2] pt-[84px] md:hidden">
          <nav className="flex flex-col px-6 py-8" aria-label="Mobile navigation">
            {NAV_ITEMS.map((item) => (
              <a
                key={item.label}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className="border-b border-[#182418]/10 py-5 font-display text-3xl tracking-[-0.03em]"
              >
                {item.label}
              </a>
            ))}
          </nav>
        </div>
      ) : null}

      <main className="pt-[68px]">
        <section className="relative min-h-[calc(100svh-68px)] overflow-hidden border-b border-[#182418]/10">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-y-0 right-[-18%] w-[68%] opacity-[0.16]"
            style={{
              backgroundImage:
                "radial-gradient(circle at 50% 50%, #C68B4B 0 1px, transparent 1px)",
              backgroundSize: "22px 22px",
              maskImage: "linear-gradient(to right, transparent, black 32%, black 68%, transparent)",
            }}
          />

          <div className="relative mx-auto grid min-h-[calc(100svh-68px)] max-w-[1240px] items-center gap-14 px-6 py-20 lg:grid-cols-12 lg:py-28">
            <div className="lg:col-span-7">
              <div className="max-w-[720px]">
                <h1 className="font-display text-[clamp(3.2rem,7.4vw,6.9rem)] font-medium leading-[0.91] tracking-[-0.04em] text-balance">
                  Wealth, chosen with discipline.
                </h1>
                <p className="mt-8 max-w-[62ch] text-base leading-relaxed text-[#526052] sm:text-lg">
                  Three carefully built mutual-fund and InvIT baskets for Indian
                  investors. Every idea passes seven evidence gates, enters only
                  for a defined role, and is rebalanced by written rules—not
                  headlines.
                </p>

                <div className="mt-9 flex flex-wrap items-center gap-3">
                  <a
                    href="/app"
                    className="inline-flex min-h-12 items-center gap-2 rounded-full bg-[#182418] px-6 text-sm font-semibold text-[#F5FCEB] transition-transform hover:bg-[#243A24] active:scale-[0.98]"
                  >
                    Find your mandate
                    <ArrowRight className="h-4 w-4" />
                  </a>
                  <a
                    href="#baskets"
                    className="inline-flex min-h-12 items-center rounded-full border border-[#182418]/20 px-6 text-sm font-semibold transition-colors hover:bg-white active:scale-[0.98]"
                  >
                    Explore the baskets
                  </a>
                </div>

                <button
                  type="button"
                  onClick={() => setFraudNoticeOpen(true)}
                  className="mt-7 inline-flex items-center gap-2 text-xs text-[#6B756B] underline decoration-[#182418]/20 underline-offset-4 hover:text-[#182418]"
                >
                  <AlertTriangle className="h-3.5 w-3.5" />
                  Verify before you invest
                </button>
              </div>
            </div>

            <div className="lg:col-span-5">
              <div className="border border-[#182418]/15 bg-[#FFFFFF]/70 p-5 sm:p-7">
                <div className="flex items-center justify-between gap-4 border-b border-[#182418]/12 pb-5">
                  <div>
                    <div className="text-xs text-[#6B756B]">Curated V1 mandate</div>
                    <div className="mt-1 font-display text-2xl font-medium">
                      {active?.name ?? "Balanced"}
                    </div>
                  </div>
                  <ShieldCheck className="h-5 w-5 text-[#0D9468]" />
                </div>

                <div className="mt-5 grid grid-cols-3 gap-1 rounded-full bg-[#F0F0E9] p-1" role="tablist" aria-label="Choose a V1 mandate">
                  {BASKET_ORDER.map((id) => {
                    const basket = baskets.find((item) => item.id === id);
                    const selected = id === activeId;
                    return (
                      <button
                        key={id}
                        type="button"
                        role="tab"
                        aria-selected={selected}
                        onClick={() => setActiveId(id)}
                        className={`min-h-10 rounded-full px-2 text-xs font-semibold transition-colors active:scale-[0.98] ${
                          selected
                            ? "bg-[#182418] text-[#F5FCEB]"
                            : "text-[#526052] hover:text-[#182418]"
                        }`}
                      >
                        {basket?.name ?? id}
                      </button>
                    );
                  })}
                </div>

                {active ? (
                  <div className="mt-7">
                    <p className="font-display text-xl leading-snug tracking-[-0.02em]">
                      {active.purpose}
                    </p>
                    <dl className="mt-7 divide-y divide-[#182418]/10 border-y border-[#182418]/12">
                      <div className="flex items-center justify-between gap-5 py-4">
                        <dt className="text-sm text-[#6B756B]">Equity target</dt>
                        <dd className="font-semibold tabular-nums">~{active.equity_target_pct}%</dd>
                      </div>
                      <div className="flex items-center justify-between gap-5 py-4">
                        <dt className="text-sm text-[#6B756B]">Holding horizon</dt>
                        <dd className="text-right text-sm font-semibold">{active.typical_holding_period_label}</dd>
                      </div>
                      <div className="flex items-center justify-between gap-5 py-4">
                        <dt className="text-sm text-[#6B756B]">Research funnel</dt>
                        <dd className="font-semibold tabular-nums">
                          {funnel.display_counts[0]} → {funnel.display_counts[5]}
                        </dd>
                      </div>
                    </dl>
                    <a
                      href="#baskets"
                      className="mt-6 inline-flex items-center gap-2 text-sm font-semibold underline decoration-[#182418]/20 underline-offset-4 hover:decoration-[#182418]"
                    >
                      Inspect the sleeve architecture
                      <ArrowRight className="h-4 w-4" />
                    </a>
                  </div>
                ) : null}
              </div>
            </div>
          </div>
        </section>

        <section id="method" className="border-b border-[#182418]/10 bg-[#FFFFFF]">
          <div className="mx-auto grid max-w-[1240px] gap-10 px-6 py-16 lg:grid-cols-[0.8fr_1.2fr] lg:items-center">
            <div>
              <h2 className="font-display text-3xl font-medium tracking-[-0.03em] sm:text-4xl">
                The method is the product.
              </h2>
              <p className="mt-4 max-w-[52ch] text-sm leading-relaxed text-[#526052] sm:text-base">
                A broad universe becomes a shortlist only after mechanical
                eligibility, holdings-based factor profiling, out-of-sample
                modelling, and a recorded fundamental review.
              </p>
            </div>
            <ol className="grid grid-cols-2 gap-px overflow-hidden border border-[#182418]/10 bg-[#182418]/10 sm:grid-cols-4">
              {funnel.counts.map((count, index) => (
                <li key={funnel.labels[index]} className="bg-[#FFFFFF] p-5">
                  <div className="font-display text-2xl font-medium tabular-nums">
                    {funnel.display_counts[index]}
                  </div>
                  <div className="mt-1 text-xs text-[#6B756B]">{funnel.labels[index]}</div>
                </li>
              ))}
            </ol>
          </div>
        </section>
      </main>

      {fraudNoticeOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#16230F]/60 p-4">
          <button
            type="button"
            aria-label="Close fraud notice"
            onClick={() => setFraudNoticeOpen(false)}
            className="fixed inset-0 cursor-default"
          />
          <div className="relative z-10 w-full max-w-md border border-[#182418]/15 bg-[#F7F7F2] p-7 shadow-2xl">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#9B4D1A]">
              <AlertTriangle className="h-4 w-4" />
              Verify every communication
            </div>
            <p className="mt-4 text-sm leading-relaxed text-[#526052]">
              Sikka Wealth will never ask for your OTP, PIN, or Demat password.
              Confirm adviser identity, scheme details, and fees directly through
              the official app or your registered broker.
            </p>
            <button
              type="button"
              onClick={() => setFraudNoticeOpen(false)}
              className="mt-6 min-h-11 w-full rounded-full bg-[#182418] px-5 text-sm font-semibold text-[#F5FCEB] active:scale-[0.98]"
            >
              I understand
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export default HeroSection;
