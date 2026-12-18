"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/app/AppShell";
import {
  formatInrCompact,
  formatInrExact,
  SIKKA_BASKETS,
  useSikkaAppState,
} from "@/lib/sikkaAppStore";

type Timeframe = "1M" | "6M" | "1Y" | "3Y" | "ALL";

const CURVE_DATA: Record<
  Timeframe,
  { points: number[]; returnPct: string; niftyPct: string }
> = {
  "1M": {
    points: [96, 97.2, 96.8, 98.1, 99.4, 98.9, 100],
    returnPct: "+2.4%",
    niftyPct: "+1.7%",
  },
  "6M": {
    points: [89, 91, 90.4, 93.5, 95.8, 97.6, 100],
    returnPct: "+9.8%",
    niftyPct: "+7.9%",
  },
  "1Y": {
    points: [82, 85, 84, 88.5, 92, 96.5, 100],
    returnPct: "+16.4%",
    niftyPct: "+13.8%",
  },
  "3Y": {
    points: [62, 68, 71, 79, 86, 93, 100],
    returnPct: "+51.2%",
    niftyPct: "+42.6%",
  },
  ALL: {
    points: [48, 56, 61, 72, 81, 91, 100],
    returnPct: "+78.4%",
    niftyPct: "+64.1%",
  },
};

export default function AppHomePage() {
  const { state, hydrated } = useSikkaAppState();
  const [timeframe, setTimeframe] = useState<Timeframe>("1Y");

  const metrics = useMemo(() => {
    const totalValue =
      state.holdings.length > 0
        ? state.holdings.reduce((acc, h) => acc + h.marketValueInr, 0)
        : state.portfolioValueInr;
    const totalInvested =
      state.holdings.length > 0
        ? state.holdings.reduce((acc, h) => acc + h.investedInr, 0)
        : Math.round(state.portfolioValueInr * 0.85);
    const totalGain = totalValue - totalInvested;
    const gainPct = totalInvested > 0 ? (totalGain / totalInvested) * 100 : 0;
    const dayChangeInr =
      state.holdings.length > 0
        ? state.holdings.reduce(
            (acc, h) => acc + (h.marketValueInr * h.dayChangePct) / 100,
            0
          )
        : Math.round(totalValue * 0.0046);
    const dayChangePct = totalValue > 0 ? (dayChangeInr / totalValue) * 100 : 0;

    return { totalValue, totalInvested, totalGain, gainPct, dayChangeInr, dayChangePct };
  }, [state.holdings, state.portfolioValueInr]);

  const curve = CURVE_DATA[timeframe];
  const basket = SIKKA_BASKETS[state.selectedBasket];

  const svgPath = useMemo(() => {
    const pts = curve.points;
    const min = Math.min(...pts) - 4;
    const max = Math.max(...pts) + 2;
    const width = 480;
    const height = 120;
    return pts
      .map((val, idx) => {
        const x = (idx / (pts.length - 1)) * width;
        const y = height - ((val - min) / (max - min)) * (height - 16) - 8;
        return `${idx === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  }, [curve.points]);

  const svgArea = `${svgPath} L480,120 L0,120 Z`;

  if (!hydrated) {
    return (
      <AppShell title="Portfolio overview">
        <div className="space-y-8 animate-pulse">
          <div className="h-64 rounded-3xl bg-[#F7F7F2]" />
          <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
            <div className="h-32 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-32 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-32 rounded-2xl bg-[#F7F7F2]" />
          </div>
          <div className="h-72 rounded-3xl bg-[#F7F7F2]" />
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell
      title={state.userName ? `Welcome back, ${state.userName}` : "Portfolio overview"}
      subtitle="NAVs updated at 9:30 PM IST, held directly under your PAN."
      rightAction={
        <Link
          href="/app/xray"
          className="inline-flex items-center justify-center rounded-full bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#DFF264] hover:bg-[#243A24] active:scale-[0.98] transition-all"
        >
          Run CAS X-Ray
        </Link>
      }
    >
      {/* Hero Net Worth & Interactive Performance Card */}
      <section className="rounded-3xl bg-[#182418] p-6 sm:p-8 text-white shadow-[0_24px_60px_rgba(24,36,24,0.12)]">
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-6 space-y-5">
            <div>
              <p className="text-xs text-[#9AA69A]">Total Portfolio Value</p>
              <p className="mt-1 font-display text-4xl font-semibold tracking-[-0.03em] text-white tabular-nums sm:text-5xl">
                {formatInrExact(metrics.totalValue)}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 text-xs">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DFF264]/15 px-3 py-1 font-semibold text-[#DFF264] tabular-nums">
                +{formatInrExact(metrics.dayChangeInr)} (+{metrics.dayChangePct.toFixed(2)}% today)
              </span>
              <span className="text-[#9AA69A] tabular-nums">
                Nifty 50: +0.38%
              </span>
            </div>

            <div className="grid grid-cols-3 gap-4 border-t border-white/10 pt-5 text-xs">
              <div>
                <p className="text-[#9AA69A]">Invested</p>
                <p className="mt-1 font-semibold text-white tabular-nums">
                  {formatInrCompact(metrics.totalInvested)}
                </p>
              </div>
              <div>
                <p className="text-[#9AA69A]">Total Gain</p>
                <p className="mt-1 font-semibold text-[#DFF264] tabular-nums">
                  +{formatInrCompact(metrics.totalGain)} ({metrics.gainPct.toFixed(1)}%)
                </p>
              </div>
              <div>
                <p className="text-[#9AA69A]">Active Plan</p>
                <p className="mt-1 font-semibold text-white">{basket.name}</p>
              </div>
            </div>
          </div>

          {/* Interactive SVG Performance Chart */}
          <div className="lg:col-span-6 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-3">
                <span className="font-semibold text-[#DFF264] tabular-nums">
                  Portfolio {curve.returnPct}
                </span>
                <span className="text-[#9AA69A] tabular-nums">
                  vs Nifty {curve.niftyPct}
                </span>
              </div>
              <div className="flex items-center gap-1 rounded-full bg-white/[0.06] p-1">
                {(["1M", "6M", "1Y", "3Y", "ALL"] as Timeframe[]).map((tf) => (
                  <button
                    key={tf}
                    type="button"
                    onClick={() => setTimeframe(tf)}
                    className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition-colors cursor-pointer ${
                      timeframe === tf
                        ? "bg-[#DFF264] text-[#182418] font-semibold"
                        : "text-[#D4DAD2] hover:text-white"
                    }`}
                  >
                    {tf}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
              <svg
                viewBox="0 0 480 120"
                className="h-32 w-full overflow-visible"
                aria-label="Portfolio performance curve"
              >
                <defs>
                  <linearGradient id="pulseFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#DFF264" stopOpacity="0.28" />
                    <stop offset="100%" stopColor="#DFF264" stopOpacity="0.0" />
                  </linearGradient>
                </defs>
                <line
                  x1="0"
                  y1="60"
                  x2="480"
                  y2="60"
                  stroke="rgba(255,255,255,0.08)"
                  strokeDasharray="3 4"
                />
                <path d={svgArea} fill="url(#pulseFill)" />
                <path
                  d={svgPath}
                  fill="none"
                  stroke="#DFF264"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <div className="mt-2 flex items-center justify-between text-[11px] text-[#9AA69A]">
                <span>{timeframe} start</span>
                <span>Latest NAV</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Priority Actions */}
      <section className="grid grid-cols-1 gap-5 md:grid-cols-3">
        <Link
          href="/app/xray"
          className="group rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-5 sm:p-6 transition-all hover:border-[#182418]/30 hover:bg-white active:scale-[0.99]"
        >
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-[#4E5C48]">Commission drag</span>
            <span className="font-semibold text-[#C68B4B] tabular-nums">
              {formatInrExact(state.xray.annualCommissionDragInr)}/yr
            </span>
          </div>
          <p className="mt-2.5 text-sm font-semibold text-[#182418]">
            {state.xray.regularMfValueInr > 0
              ? `${formatInrCompact(state.xray.regularMfValueInr)} in Regular plans`
              : "All holdings are in Direct plans"}
          </p>
          <p className="mt-3 text-xs font-medium text-[#182418] group-hover:underline underline-offset-4">
            Inspect full X-Ray
          </p>
        </Link>

        <Link
          href="/app/actions"
          className="group rounded-2xl border border-[#182418]/10 bg-[#F5FCEB] p-5 sm:p-6 transition-all hover:border-[#182418]/30 active:scale-[0.99]"
        >
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-[#4E5C48]">Quarterly rebalance</span>
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                state.rebalanceApprovedAt
                  ? "bg-[#16A34A] text-white"
                  : "bg-[#182418] text-[#DFF264]"
              }`}
            >
              {state.rebalanceApprovedAt ? "Approved" : "Ready"}
            </span>
          </div>
          <p className="mt-2.5 text-sm font-semibold text-[#182418]">
            {state.rebalanceApprovedAt
              ? "Routed to your own PAN folios"
              : "Align holdings to your target basket"}
          </p>
          <p className="mt-3 text-xs font-medium text-[#182418] group-hover:underline underline-offset-4">
            Review rebalance
          </p>
        </Link>

        <Link
          href="/app/actions"
          className="group rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-5 sm:p-6 transition-all hover:border-[#182418]/30 hover:bg-white active:scale-[0.99]"
        >
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-[#4E5C48]">LTCG tax window</span>
            <span className="font-semibold text-[#16A34A] tabular-nums">
              {state.taxHarvestQueued ? "Queued" : "₹1.25L limit"}
            </span>
          </div>
          <p className="mt-2.5 text-sm font-semibold text-[#182418]">
            Annual tax-free long-term gain harvesting
          </p>
          <p className="mt-3 text-xs font-medium text-[#182418] group-hover:underline underline-offset-4">
            Open tax harvester
          </p>
        </Link>
      </section>

      {/* Holdings & Monthly SIP Grid */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Holdings List */}
        <div className="lg:col-span-8 rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7">
          <div className="flex items-center justify-between border-b border-[#182418]/10 pb-4">
            <h2 className="font-display text-lg font-semibold text-[#182418]">
              Holdings ({state.holdings.length})
            </h2>
            <Link
              href="/app/xray"
              className="text-xs font-medium text-[#4E5C48] hover:text-[#182418] underline underline-offset-4"
            >
              Full breakdown
            </Link>
          </div>

          {state.holdings.length === 0 ? (
            <div className="py-10 text-center space-y-3">
              <p className="text-sm text-[#4E5C48]">
                No holdings imported yet. Upload your CAS PDF to see your live funds here.
              </p>
              <Link
                href="/app/xray"
                className="inline-flex rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264]"
              >
                Upload CAS PDF
              </Link>
            </div>
          ) : (
            <div className="divide-y divide-[#182418]/8">
              {state.holdings.map((h) => {
                const gain = h.marketValueInr - h.investedInr;
                return (
                  <div
                    key={h.id}
                    className="flex items-center justify-between gap-4 py-4"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="truncate text-sm font-semibold text-[#182418]">
                          {h.name}
                        </p>
                        <span
                          className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            h.planType === "REGULAR"
                              ? "bg-[#FFF4E5] text-[#9A5B13]"
                              : "bg-[#F5FCEB] text-[#16A34A]"
                          }`}
                        >
                          {h.planType}
                        </span>
                      </div>
                      <p className="mt-0.5 text-xs text-[#6B756B]">
                        {h.assetClass}, TER {h.annualTerPct.toFixed(2)}%
                      </p>
                    </div>

                    <div className="text-right shrink-0">
                      <p className="text-sm font-semibold text-[#182418] tabular-nums">
                        {formatInrExact(h.marketValueInr)}
                      </p>
                      <p className="text-xs font-medium text-[#16A34A] tabular-nums">
                        +{formatInrCompact(gain)} ({h.dayChangePct >= 0 ? "+" : ""}
                        {h.dayChangePct.toFixed(2)}% 1D)
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Monthly SIP & Basket Summary */}
        <div className="lg:col-span-4 space-y-6">
          <div className="rounded-3xl border border-[#182418]/10 bg-[#F7F7F2] p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-base font-semibold text-[#182418]">
                Monthly SIP
              </h2>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                  state.sipPaused
                    ? "bg-[#ECEEE7] text-[#6B756B]"
                    : "bg-[#182418] text-[#DFF264]"
                }`}
              >
                {state.sipPaused ? "Paused" : `Active, ${state.sipDayOfMonth}th`}
              </span>
            </div>

            <p className="font-display text-3xl font-semibold text-[#182418] tabular-nums">
              {formatInrExact(state.monthlySipInr)}
              <span className="text-xs font-normal text-[#6B756B]"> / mo</span>
            </p>

            <p className="text-xs leading-relaxed text-[#4E5C48]">
              Split across {basket.funds.length} Direct Growth funds in your{" "}
              <strong className="text-[#182418]">{basket.name}</strong> basket.
            </p>

            <Link
              href="/app/actions"
              className="inline-flex w-full items-center justify-center rounded-full border border-[#182418]/15 bg-white py-2.5 text-xs font-semibold text-[#182418] hover:bg-[#F5FCEB] active:scale-[0.98] transition-all"
            >
              Adjust SIP amount or date
            </Link>
          </div>

          <div className="rounded-3xl border border-[#182418]/10 bg-white p-6 space-y-3">
            <h2 className="font-display text-base font-semibold text-[#182418]">
              Household total
            </h2>
            <p className="text-xs text-[#4E5C48]">
              {state.familyMembers.length + 1} household{" "}
              {state.familyMembers.length === 0 ? "member" : "members"} tracked in one view.
            </p>
            <p className="font-display text-2xl font-semibold text-[#182418] tabular-nums">
              {formatInrCompact(
                metrics.totalValue +
                  state.familyMembers.reduce((a, m) => a + m.portfolioValueInr, 0)
              )}
            </p>
            <Link
              href="/app/family"
              className="inline-block text-xs font-semibold text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
            >
              Manage family portfolios
            </Link>
          </div>
        </div>
      </section>
    </AppShell>
  );
}
