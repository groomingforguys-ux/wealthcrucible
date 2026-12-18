"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/app/AppShell";
import {
  formatInrExact,
  SIKKA_BASKETS,
  useSikkaAppState,
  type BasketId,
} from "@/lib/sikkaAppStore";

const BASKET_ORDER: BasketId[] = ["aggressive", "balanced", "conservative"];

export default function AppBasketsPage() {
  const { state, hydrated, updateState } = useSikkaAppState();
  const [viewing, setViewing] = useState<BasketId>(state.selectedBasket);
  const [calcMode, setCalcMode] = useState<"sip" | "lumpsum">("sip");
  const [customLumpsum, setCustomLumpsum] = useState<number>(500000);

  useEffect(() => {
    if (hydrated) {
      setViewing(state.selectedBasket);
    }
  }, [hydrated, state.selectedBasket]);

  const activeSpec = SIKKA_BASKETS[viewing];
  const isCurrentTarget = state.selectedBasket === viewing;
  const deployAmount = calcMode === "sip" ? state.monthlySipInr : customLumpsum;

  // SVG Donut geometry
  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  let offsetAcc = 0;

  if (!hydrated) {
    return (
      <AppShell title="Plan & Baskets">
        <div className="space-y-8 animate-pulse">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="h-32 rounded-3xl bg-[#F7F7F2]" />
            <div className="h-32 rounded-3xl bg-[#F7F7F2]" />
            <div className="h-32 rounded-3xl bg-[#F7F7F2]" />
          </div>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="lg:col-span-5 h-72 rounded-3xl bg-[#F7F7F2]" />
            <div className="lg:col-span-7 h-72 rounded-3xl bg-[#F7F7F2]" />
          </div>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Plan & Baskets"
      subtitle="Direct Growth mutual fund baskets held in your own PAN with zero trail commissions."
    >
      {/* Gliding 3-Basket Switcher */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {BASKET_ORDER.map((id) => {
          const spec = SIKKA_BASKETS[id];
          const selected = viewing === id;
          const isTarget = state.selectedBasket === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => setViewing(id)}
              className={`rounded-3xl border p-5 text-left transition-all cursor-pointer ${
                selected
                  ? "border-[#182418] bg-[#182418] text-white shadow-md"
                  : "border-[#182418]/12 bg-[#F7F7F2]/70 text-[#182418] hover:border-[#182418]/35 hover:bg-white"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-display text-lg font-semibold">
                  {spec.name}
                </span>
                {isTarget && (
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${
                      selected
                        ? "bg-[#DFF264] text-[#182418]"
                        : "bg-[#182418] text-[#DFF264]"
                    }`}
                  >
                    Your Active Plan
                  </span>
                )}
              </div>
              <p
                className={`mt-1.5 text-xs leading-relaxed ${
                  selected ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                }`}
              >
                {spec.tagline}
              </p>
              <div
                className={`mt-4 flex items-center justify-between text-[11px] tabular-nums ${
                  selected ? "text-[#DFF264]" : "text-[#6B756B]"
                }`}
              >
                <span>{spec.horizon}</span>
                <span>{spec.funds.length} Direct funds</span>
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Basket Overview + Allocation Donut */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-5 rounded-3xl border border-[#182418]/10 bg-white p-6 space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display text-xl font-semibold text-[#182418]">
                Sikka {activeSpec.name}
              </h2>
              <p className="text-xs text-[#4E5C48]">{activeSpec.expectedRange}</p>
            </div>
            <span className="rounded-full bg-[#F5FCEB] px-3 py-1 text-xs font-semibold text-[#182418] tabular-nums">
              {activeSpec.equityPct}% Equity
            </span>
          </div>

          <div className="flex items-center gap-6">
            <div className="relative shrink-0">
              <svg
                width="136"
                height="136"
                viewBox="0 0 136 136"
                className="-rotate-90"
                aria-hidden="true"
              >
                <circle
                  cx="68"
                  cy="68"
                  r={radius}
                  fill="none"
                  stroke="#ECEEE7"
                  strokeWidth="13"
                />
                {activeSpec.segments.map((seg) => {
                  const dash = (seg.pct / 100) * circumference;
                  const gap = circumference - dash;
                  const strokeDashoffset = -offsetAcc;
                  offsetAcc += dash;
                  return (
                    <circle
                      key={seg.label}
                      cx="68"
                      cy="68"
                      r={radius}
                      fill="none"
                      stroke={seg.color}
                      strokeWidth="13"
                      strokeDasharray={`${dash} ${gap}`}
                      strokeDashoffset={strokeDashoffset}
                    />
                  );
                })}
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                <span className="font-display text-sm font-semibold text-[#182418]">
                  100%
                </span>
                <span className="text-[10px] text-[#6B756B]">Direct</span>
              </div>
            </div>

            <div className="space-y-2.5 flex-1">
              {activeSpec.segments.map((seg) => (
                <div key={seg.label} className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-2 text-[#4E5C48]">
                    <span
                      className="h-2.5 w-2.5 rounded-full shrink-0"
                      style={{ backgroundColor: seg.color }}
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

          <button
            type="button"
            disabled={isCurrentTarget}
            onClick={() => updateState({ selectedBasket: viewing })}
            className={`w-full rounded-full py-3 text-xs font-semibold transition-all cursor-pointer ${
              isCurrentTarget
                ? "bg-[#F5FCEB] text-[#16A34A] border border-[#16A34A]/25 cursor-default"
                : "bg-[#182418] text-[#DFF264] hover:bg-[#243A24] active:scale-[0.98]"
            }`}
          >
            {isCurrentTarget
              ? "Active target plan"
              : `Switch active plan to ${activeSpec.name}`}
          </button>
        </div>

        {/* Live Per-Fund Allocation Calculator */}
        <div className="lg:col-span-7 rounded-3xl border border-[#182418]/10 bg-white p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#182418]/8 pb-4">
            <div>
              <h2 className="font-display text-lg font-semibold text-[#182418]">
                Exact Fund Split ({activeSpec.funds.length} Direct Schemes)
              </h2>
              <p className="text-xs text-[#4E5C48]">
                See how every rupee is allocated across this basket
              </p>
            </div>

            <div className="flex items-center gap-1 rounded-full bg-[#F7F7F2] p-1">
              <button
                type="button"
                onClick={() => setCalcMode("sip")}
                className={`rounded-full px-3 py-1 text-xs font-medium cursor-pointer ${
                  calcMode === "sip"
                    ? "bg-[#182418] text-[#DFF264] font-semibold"
                    : "text-[#4E5C48]"
                }`}
              >
                Monthly SIP
              </button>
              <button
                type="button"
                onClick={() => setCalcMode("lumpsum")}
                className={`rounded-full px-3 py-1 text-xs font-medium cursor-pointer ${
                  calcMode === "lumpsum"
                    ? "bg-[#182418] text-[#DFF264] font-semibold"
                    : "text-[#4E5C48]"
                }`}
              >
                Lumpsum
              </button>
            </div>
          </div>

          {calcMode === "lumpsum" && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-[#F7F7F2] px-4 py-3">
              <span className="text-xs font-medium text-[#4E5C48]">
                Lumpsum amount:
              </span>
              <div className="flex flex-wrap gap-1.5">
                {[100000, 500000, 1000000, 2500000].map((amt) => (
                  <button
                    key={amt}
                    type="button"
                    onClick={() => setCustomLumpsum(amt)}
                    className={`rounded-full px-3 py-1 text-xs font-medium cursor-pointer tabular-nums ${
                      customLumpsum === amt
                        ? "bg-[#182418] text-[#DFF264]"
                        : "bg-white text-[#4E5C48] border border-[#182418]/10"
                    }`}
                  >
                    {formatInrExact(amt)}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="divide-y divide-[#182418]/8">
            {activeSpec.funds.map((fund) => {
              const allocatedInr = Math.round(
                (deployAmount * fund.weightPct) / 100
              );
              return (
                <div
                  key={fund.name}
                  className="flex items-center justify-between gap-4 py-3"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-[#182418]">
                      {fund.name}
                    </p>
                    <p className="text-[11px] text-[#6B756B]">
                      {fund.sleeve}, {fund.category}
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-sm font-semibold text-[#182418] tabular-nums">
                      {formatInrExact(allocatedInr)}
                    </p>
                    <p className="text-[11px] text-[#4E5C48] tabular-nums">
                      {fund.weightPct}%
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>
    </AppShell>
  );
}
