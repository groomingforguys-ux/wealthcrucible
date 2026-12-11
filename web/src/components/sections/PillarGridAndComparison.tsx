"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowRight, Check, Info, LockKeyhole, Scale, ShieldCheck } from "lucide-react";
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

const SLEEVE_CLASS: Record<string, string> = {
  core_equity: "bg-[#182418]",
  small_cap_satellite: "bg-[#3B573A]",
  ballast: "bg-[#7C8778]",
  real_assets: "bg-[#C68B4B]",
  diversifier: "bg-[#DFF264]",
  yield: "bg-[#526052]",
};

function cadenceLabel(value: string): string {
  return value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export default function PillarGridAndComparison() {
  const [baskets, setBaskets] = useState<SikkaV1Basket[]>(
    SIKKA_V1_FALLBACK_BASKETS.baskets
  );
  const [funnel, setFunnel] = useState<SikkaV1FunnelResponse>(
    SIKKA_V1_FALLBACK_FUNNEL
  );
  const [activeId, setActiveId] = useState<SikkaV1BasketId>("balanced");
  const [live, setLive] = useState(false);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchSikkaV1Baskets(), fetchSikkaV1Funnel()])
      .then(([basketPayload, funnelPayload]) => {
        if (cancelled) return;
        setBaskets(basketPayload.baskets);
        setFunnel(funnelPayload);
        setLive(true);
      })
      .catch(() => {
        if (!cancelled) setLive(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const active = useMemo(
    () => baskets.find((basket) => basket.id === activeId) ?? baskets[1],
    [activeId, baskets]
  );

  if (!active) return null;

  return (
    <section id="baskets" className="bg-[#F7F7F2] text-[#182418] py-24 border-y border-[#182418]/10">
      <div className="max-w-[1240px] mx-auto px-6">
        <div className="grid lg:grid-cols-12 gap-12 lg:gap-16 items-end">
          <div className="lg:col-span-7">
            <h2 className="font-display text-[clamp(2.35rem,5vw,4.4rem)] font-medium tracking-[-0.035em] leading-[0.98] text-balance">
              Three mandates. One disciplined selection method.
            </h2>
          </div>
          <div className="lg:col-span-5">
            <p className="text-base sm:text-lg text-[#526052] leading-relaxed max-w-[58ch]">
              Aggressive, Balanced, and Conservative are built from the same
              seven-gate fund research funnel. Each basket holds nine direct
              mutual-fund or InvIT sleeves, reviewed on a fixed cadence.
            </p>
            <p className="mt-3 text-xs text-[#6B756B]">
              {live ? "Canonical V1 methodology loaded" : "Canonical V1 methodology · offline fallback"}
            </p>
          </div>
        </div>

        <div className="mt-12 border-y border-[#182418]/15" role="tablist" aria-label="Sikka V1 baskets">
          {BASKET_ORDER.map((id) => {
            const basket = baskets.find((item) => item.id === id);
            if (!basket) return null;
            const selected = basket.id === active.id;
            return (
              <button
                key={basket.id}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() => setActiveId(id)}
                className={`w-full grid sm:grid-cols-[180px_1fr_120px] gap-3 sm:gap-6 items-center py-5 px-1 text-left transition-colors active:scale-[0.995] ${
                  selected ? "text-[#182418]" : "text-[#6B756B] hover:text-[#182418]"
                }`}
              >
                <span className={`font-display text-2xl tracking-[-0.03em] ${selected ? "font-semibold" : "font-medium"}`}>
                  {basket.name}
                </span>
                <span className="text-sm leading-relaxed">{basket.purpose}</span>
                <span className="text-sm font-semibold tabular-nums sm:text-right">
                  ~{basket.equity_target_pct}% equity
                </span>
                <span className={`h-px w-full sm:col-span-3 ${selected ? "bg-[#182418]" : "bg-transparent"}`} />
              </button>
            );
          })}
        </div>

        <div className="mt-12 grid lg:grid-cols-12 gap-10 lg:gap-14">
          <div className="lg:col-span-7">
            <div className="flex items-baseline justify-between gap-5 pb-5 border-b border-[#182418]/15">
              <h3 className="font-display text-3xl sm:text-4xl font-medium tracking-[-0.03em]">
                {active.name} sleeve architecture
              </h3>
              <span className="text-sm font-semibold tabular-nums">
                {active.sleeves.reduce((sum, sleeve) => sum + sleeve.weight_pct, 0).toFixed(1)}%
              </span>
            </div>

            <div className="mt-7 space-y-6">
              {active.sleeves.map((sleeve) => (
                <div key={sleeve.id}>
                  <div className="flex items-baseline justify-between gap-4">
                    <span className="font-medium">{sleeve.label}</span>
                    <span className="font-semibold tabular-nums">{sleeve.weight_pct}%</span>
                  </div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#E8E9E2]">
                    <div
                      className={`h-full rounded-full ${SLEEVE_CLASS[sleeve.id] ?? "bg-[#182418]"}`}
                      style={{ width: `${sleeve.weight_pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-10 grid sm:grid-cols-2 gap-x-8 gap-y-5 border-t border-[#182418]/15 pt-7">
              <div>
                <div className="text-xs text-[#6B756B]">Holding horizon</div>
                <div className="mt-1 font-semibold">{active.typical_holding_period_label}</div>
              </div>
              <div>
                <div className="text-xs text-[#6B756B]">Look-through equity</div>
                <div className="mt-1 font-semibold tabular-nums">
                  ~{active.look_through_equity_pct}%
                </div>
              </div>
              <div>
                <div className="text-xs text-[#6B756B]">Single-sector cap</div>
                <div className="mt-1 font-semibold tabular-nums">
                  {active.concentration_caps.single_sector_pct}%
                </div>
              </div>
              <div>
                <div className="text-xs text-[#6B756B]">Supersector cap</div>
                <div className="mt-1 font-semibold tabular-nums">
                  {active.concentration_caps.supersector_pct}%
                </div>
              </div>
            </div>
          </div>

          <aside className="lg:col-span-5 lg:border-l lg:border-[#182418]/15 lg:pl-12">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <ShieldCheck className="h-4 w-4 text-[#0D9468]" />
              Rebalancing discipline
            </div>
            <dl className="mt-6 divide-y divide-[#182418]/10 border-y border-[#182418]/15">
              <div className="py-4 flex items-start justify-between gap-5">
                <dt className="text-sm text-[#6B756B]">Formal rebalance</dt>
                <dd className="text-sm font-semibold text-right">
                  {cadenceLabel(active.rebalancing.formal_rebalance_cadence)}
                </dd>
              </div>
              <div className="py-4 flex items-start justify-between gap-5">
                <dt className="text-sm text-[#6B756B]">Full review</dt>
                <dd className="text-sm font-semibold text-right">
                  {cadenceLabel(active.rebalancing.full_review_cadence)}
                </dd>
              </div>
              <div className="py-4 flex items-start justify-between gap-5">
                <dt className="text-sm text-[#6B756B]">Cash-flow handling</dt>
                <dd className="text-sm font-semibold text-right">
                  {cadenceLabel(active.rebalancing.cash_flow_cadence)}
                </dd>
              </div>
              <div className="py-4 flex items-start justify-between gap-5">
                <dt className="text-sm text-[#6B756B]">Equity band</dt>
                <dd className="text-sm font-semibold text-right tabular-nums">
                  {active.rebalancing.equity_band_pct_points} points
                  {active.rebalancing.equity_band_is_hard ? " · hard" : ""}
                </dd>
              </div>
            </dl>

            <div className="mt-7 space-y-4">
              {active.rebalancing.special_rules.map((rule) => (
                <div key={rule} className="flex gap-3 text-sm leading-relaxed text-[#526052]">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#0D9468]" />
                  <span>{rule}</span>
                </div>
              ))}
            </div>

            <div className="mt-8 flex items-start gap-3 border-t border-[#182418]/15 pt-6">
              <LockKeyhole className="mt-0.5 h-4 w-4 shrink-0 text-[#6B756B]" />
              <p className="text-xs leading-relaxed text-[#6B756B]">
                The current fund lineup and line-level weights are internal-only.
                Your adviser confirms suitability, implementation, and current
                scheme facts before investment.
              </p>
            </div>
          </aside>
        </div>

        <div className="mt-20 border-t border-[#182418]/15 pt-12">
          <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6">
            <div className="max-w-2xl">
              <h3 className="font-display text-3xl sm:text-4xl font-medium tracking-[-0.03em]">
                The seven-gate funnel
              </h3>
              <p className="mt-3 text-sm sm:text-base leading-relaxed text-[#526052]">
                From a broad live-NAV universe to three baskets. The first three
                counts are approximate research-universe snapshots; later counts
                are exact for the current deep-review lineup.
              </p>
            </div>
            <a
              href="/app"
              className="inline-flex items-center gap-2 self-start rounded-full bg-[#182418] px-5 py-3 text-sm font-semibold text-[#F5FCEB] transition-transform hover:bg-[#243A24] active:scale-[0.98]"
            >
              Review your suitability
              <ArrowRight className="h-4 w-4" />
            </a>
          </div>

          <ol className="mt-10 grid sm:grid-cols-3 lg:grid-cols-6 border-t border-l border-[#182418]/15">
            {funnel.counts.map((count, index) => (
              <li key={funnel.labels[index]} className="border-r border-b border-[#182418]/15 p-5 min-h-36">
                <div className="font-display text-3xl font-medium tracking-[-0.03em] tabular-nums">
                  {funnel.display_counts[index]}
                </div>
                <div className="mt-2 text-sm font-medium leading-snug">{funnel.labels[index]}</div>
                <div className="mt-3 text-[11px] text-[#6B756B]">
                  Gate {index + 1}
                </div>
              </li>
            ))}
          </ol>
          <div className="mt-5 flex items-start gap-2 text-xs leading-relaxed text-[#6B756B]">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>{funnel.note}</span>
          </div>
        </div>

        <div className="mt-16 flex flex-col sm:flex-row sm:items-center justify-between gap-5 border-t border-[#182418]/15 pt-8">
          <div className="flex items-start gap-3 max-w-2xl">
            <Scale className="mt-0.5 h-5 w-5 shrink-0 text-[#C68B4B]" />
            <p className="text-sm leading-relaxed text-[#526052]">
              A basket is a mandate, not a return promise. Research metrics remain
              internal until the required source, date, period, benchmark, costs,
              proxy decisions, and simulation disclaimer are complete.
            </p>
          </div>
          <a
            href="/app"
            className="inline-flex items-center gap-2 text-sm font-semibold underline decoration-[#182418]/25 underline-offset-4 hover:decoration-[#182418] active:scale-[0.98]"
          >
            Open the V1 app
            <ArrowRight className="h-4 w-4" />
          </a>
        </div>
      </div>
    </section>
  );
}
