"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, Layers, ShieldCheck, SlidersHorizontal, TrendingUp } from "lucide-react";
import { fetchThreeBaskets } from "@/lib/threeBasketsApi";
import type { BasketCategory, RegulatoryMode, ThreeBasketSummary } from "@/types/threeBaskets";

const CATEGORY_TABS: Array<{ id: "ALL" | BasketCategory; label: string }> = [
  { id: "ALL", label: "All 3 Baskets" },
  { id: "EQUITY", label: "Equity" },
  { id: "MULTI_ASSET", label: "Multi-Asset" },
  { id: "MF", label: "Mutual Funds" },
];

const REG_BADGE: Record<RegulatoryMode, { label: string; tone: string }> = {
  RA_MODEL: { label: "SEBI RA Model • Direct Demat", tone: "bg-[#F5FCEB] text-[#192811] border-[#192811]/15" },
  RIA_DIRECT: { label: "SEBI RIA Advisory • Direct", tone: "bg-[#ECFDF5] text-[#065F46] border-[#0D9468]/25" },
  MFD_REGULAR: { label: "AMFI MFD • Regular Plan", tone: "bg-[#F7F7F2] text-[#4E5C48] border-[#192811]/15" },
};

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString("en-IN")}`;
}

export default function BasketsShowcasePage() {
  const [baskets, setBaskets] = useState<ThreeBasketSummary[]>([]);
  const [activeTab, setActiveTab] = useState<"ALL" | BasketCategory>("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchThreeBaskets()
      .then((items) => {
        if (!active) return;
        setBaskets(items);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load baskets");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    if (activeTab === "ALL") return baskets;
    return baskets.filter((b) => b.category === activeTab);
  }, [baskets, activeTab]);

  return (
    <main className="min-h-screen bg-[#FFFFFF] text-[#182418]">
      <header className="border-b border-[#192811]/10 bg-[#F7F7F2]/70 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div>
            <Link href="/" className="text-xs font-semibold uppercase tracking-[0.18em] text-[#4E5C48] hover:text-[#182418]">
              ← Sikka Wealth
            </Link>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#182418] sm:text-3xl">
              The 3-Basket Architecture
            </h1>
            <p className="mt-1 max-w-2xl text-sm text-[#4E5C48]">
              Equity, Multi-Asset, and Mutual Fund portfolios powered by one unified schema, TRI-adjusted analytics, and India-aware tax &amp; lot-sizing.
            </p>
          </div>
          <Link
            href="/ops/baskets"
            className="inline-flex items-center gap-2 rounded-full border border-[#192811]/20 bg-[#FFFFFF] px-4 py-2 text-xs font-medium text-[#182418] transition active:scale-[0.98] hover:bg-[#F4F6F0]"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Ops Terminal
          </Link>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-6 py-10">
        <div className="flex flex-wrap items-center gap-2">
          {CATEGORY_TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`rounded-full px-4 py-2 text-xs font-medium transition active:scale-[0.98] ${
                  active
                    ? "bg-[#182418] text-[#F5FCEB]"
                    : "border border-[#192811]/15 bg-[#F7F7F2] text-[#4E5C48] hover:text-[#182418]"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>

        {loading && (
          <div className="mt-10 grid gap-6 md:grid-cols-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-64 animate-pulse rounded-2xl border border-[#192811]/10 bg-[#F7F7F2]" />
            ))}
          </div>
        )}

        {error && (
          <div className="mt-8 rounded-2xl border border-red-300 bg-red-50 p-5 text-sm text-red-800">
            {error}
          </div>
        )}

        {!loading && !error && (
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            {filtered.map((basket) => {
              const reg = REG_BADGE[basket.regulatory_mode];
              const sleeveRollup: Record<string, number> = {};
              for (const c of basket.active_version.constituents) {
                sleeveRollup[c.sleeve] = (sleeveRollup[c.sleeve] ?? 0) + c.target_weight_bps;
              }
              return (
                <article
                  key={basket.id}
                  className="flex flex-col justify-between rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6 shadow-xs transition hover:border-[#192811]/30"
                >
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-medium ${reg.tone}`}>
                        <ShieldCheck className="h-3.5 w-3.5" />
                        {reg.label}
                      </span>
                      <span className="rounded-full bg-[#F7F7F2] px-2.5 py-1 text-[11px] font-medium text-[#4E5C48]">
                        {basket.execution_rail === "DEMAT_EXCHANGE" ? "NSE Demat" : "RTA / AMFI"} • v{basket.active_version.version_number}
                      </span>
                    </div>

                    <h2 className="mt-4 text-xl font-semibold text-[#182418]">{basket.name}</h2>
                    <p className="mt-2 text-sm leading-relaxed text-[#4E5C48]">{basket.description}</p>

                    <div className="mt-5 grid grid-cols-3 gap-3 rounded-xl bg-[#F7F7F2] p-3.5 text-xs">
                      <div>
                        <div className="text-[#6B756B]">Min Ticket</div>
                        <div className="mt-0.5 font-semibold text-[#182418] tabular-nums">
                          {formatINR(basket.min_investment_inr)}
                        </div>
                      </div>
                      <div>
                        <div className="text-[#6B756B]">Cadence</div>
                        <div className="mt-0.5 font-semibold text-[#182418]">{basket.rebalance_cadence}</div>
                      </div>
                      <div>
                        <div className="text-[#6B756B]">Drift Band</div>
                        <div className="mt-0.5 font-semibold text-[#182418] tabular-nums">
                          ±{(basket.rebalance_drift_bps / 100).toFixed(1)}%
                        </div>
                      </div>
                    </div>

                    <div className="mt-4">
                      <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-[#6B756B]">
                        <Layers className="h-3.5 w-3.5" />
                        Sleeve Breakdown ({basket.active_version.constituents.length} instruments)
                      </div>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {Object.entries(sleeveRollup).map(([sleeve, bps]) => (
                          <span
                            key={sleeve}
                            className="rounded-lg border border-[#192811]/10 bg-[#F4F6F0] px-2.5 py-1 text-[11px] text-[#182418] tabular-nums"
                          >
                            {sleeve.replace(/_/g, " ")} {(bps / 100).toFixed(0)}%
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 flex items-center justify-between border-t border-[#192811]/10 pt-4">
                    <div className="flex items-center gap-1.5 text-xs text-[#0D9468]">
                      <TrendingUp className="h-4 w-4" />
                      <span>TRI-adjusted backtest &amp; SIP simulator</span>
                    </div>
                    <Link
                      href={`/baskets/${basket.slug}`}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#F5FCEB] transition active:scale-[0.98] hover:bg-[#243A24]"
                    >
                      Explore Basket
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}
