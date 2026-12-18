"use client";

import { useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/app/AppShell";
import { FreePortfolioXray } from "@/components/FreePortfolioXray";
import { DonutChart, BarChart } from "@/components/ui/TremorCharts";
import { AnimatedNumber } from "@/components/ui/MotionPrimitives";
import {
  formatInrCompact,
  formatInrExact,
  useSikkaAppState,
} from "@/lib/sikkaAppStore";

export default function AppXrayPage() {
  const { state, hydrated } = useSikkaAppState();
  const [filter, setFilter] = useState<"ALL" | "REGULAR" | "DIRECT">("ALL");
  const [showUploader, setShowUploader] = useState<boolean>(false);

  const filteredHoldings = state.holdings.filter((h) => {
    if (filter === "ALL") return true;
    return h.planType === filter;
  });

  const regularPct =
    state.xray.totalValueInr > 0
      ? Math.round((state.xray.regularMfValueInr / state.xray.totalValueInr) * 100)
      : 0;

  const assetEntries = Object.entries(state.xray.assetClassSplit || {})
    .filter(([, pct]) => pct > 0)
    .sort((a, b) => b[1] - a[1]);

  const donutData = assetEntries.map(([label, pct]) => ({
    name: label.replace(/_/g, " "),
    value: pct,
    amountInr:
      state.xray.totalValueInr > 0
        ? Math.round((state.xray.totalValueInr * pct) / 100)
        : undefined,
  }));

  const feeBars = [
    {
      label: "1-year distributor commission drag",
      regularValue: state.xray.annualCommissionDragInr,
      directValue: 0,
      sublabel: "Annual TER difference",
    },
    {
      label: "5-year compounded fee impact",
      regularValue: state.xray.fiveYearCompoundedDragInr,
      directValue: 0,
      sublabel: "Projected over 5 years",
    },
  ];

  if (!hydrated) {
    return (
      <AppShell title="Portfolio X-Ray">
        <div className="space-y-8 animate-pulse">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="h-28 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-28 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-28 rounded-2xl bg-[#F7F7F2]" />
            <div className="h-28 rounded-2xl bg-[#F7F7F2]" />
          </div>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="lg:col-span-5 h-64 rounded-3xl bg-[#F7F7F2]" />
            <div className="lg:col-span-7 h-64 rounded-3xl bg-[#F7F7F2]" />
          </div>
          <div className="h-64 rounded-3xl bg-[#F7F7F2]" />
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Portfolio X-Ray"
      subtitle="Commission drag, scheme overlap, and asset allocation across your holdings."
      rightAction={
        <button
          type="button"
          onClick={() => setShowUploader((prev) => !prev)}
          className="rounded-full bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#DFF264] hover:bg-[#243A24] active:scale-[0.98] transition-all cursor-pointer"
        >
          {showUploader ? "Close CAS scanner" : "Upload new CAS PDF"}
        </button>
      }
    >
      {/* Inline CAS PDF Uploader */}
      {showUploader && (
        <section className="rounded-3xl border border-[#182418]/15 bg-white p-6 shadow-sm">
          <h2 className="mb-4 font-display text-lg font-semibold text-[#182418]">
            Scan a Fresh CAS Statement
          </h2>
          <FreePortfolioXray />
        </section>
      )}

      {/* Top 4 Diagnostic Metrics */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-5">
          <p className="text-xs text-[#4E5C48]">Analyzed portfolio</p>
          <p className="mt-1.5 font-display text-2xl font-semibold text-[#182418] tabular-nums">
            <AnimatedNumber value={state.xray.totalValueInr} format={formatInrCompact} />
          </p>
          <p className="mt-1.5 text-[11px] text-[#6B756B]">
            Source: {state.xray.source === "cas_pdf" ? "Uploaded CAS PDF" : "Sample portfolio"}
          </p>
        </div>

        <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-5">
          <p className="text-xs text-[#4E5C48]">Regular plan exposure</p>
          <p className="mt-1.5 font-display text-2xl font-semibold text-[#182418] tabular-nums">
            <AnimatedNumber value={state.xray.regularMfValueInr} format={formatInrCompact} />
          </p>
          <p className="mt-1.5 text-[11px] text-[#C68B4B] font-medium tabular-nums">
            {regularPct}% in distributor plans
          </p>
        </div>

        <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-5">
          <p className="text-xs text-[#4E5C48]">Annual TER drag</p>
          <p className="mt-1.5 font-display text-2xl font-semibold text-[#C68B4B] tabular-nums">
            <AnimatedNumber value={state.xray.annualCommissionDragInr} format={formatInrExact} />
          </p>
          <p className="mt-1.5 text-[11px] text-[#6B756B]">Paid in trail commissions</p>
        </div>

        <div className="rounded-2xl bg-[#182418] p-5 text-white">
          <p className="text-xs text-[#D4DAD2]">5-year compounded drag</p>
          <p className="mt-1.5 font-display text-2xl font-semibold text-[#DFF264] tabular-nums">
            <AnimatedNumber value={state.xray.fiveYearCompoundedDragInr} format={formatInrExact} />
          </p>
          <p className="mt-1.5 text-[11px] text-[#9AA69A]">Projected savings in Direct</p>
        </div>
      </section>

      {/* Asset Split Donut + Fee Clarity Bar Chart */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-6 rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 space-y-4">
          <div>
            <h2 className="font-display text-lg font-semibold text-[#182418]">
              Actual Asset Split
            </h2>
            <p className="text-xs text-[#6B756B]">
              Allocation across your parsed holdings
            </p>
          </div>
          {donutData.length > 0 ? (
            <DonutChart
              data={donutData}
              centerLabel="Total"
              centerValue={formatInrCompact(state.xray.totalValueInr)}
              amountFormatter={formatInrCompact}
              sourceLabel={
                state.xray.source === "cas_pdf"
                  ? "Source: As per your CAS statement"
                  : "Source: Sample portfolio"
              }
            />
          ) : (
            <p className="text-xs text-[#6B756B]">No asset breakdown available.</p>
          )}
        </div>

        <div className="lg:col-span-6 rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 space-y-4">
          <div>
            <h2 className="font-display text-lg font-semibold text-[#182418]">
              Fee Clarity: Regular vs. Direct
            </h2>
            <p className="text-xs text-[#6B756B]">
              Annual and 5-year distributor commission drag
            </p>
          </div>
          <BarChart
            data={feeBars}
            valueFormatter={formatInrExact}
            sourceLabel={
              state.xray.source === "cas_pdf"
                ? "Source: Estimated from Regular-plan holdings in your CAS"
                : "Source: Sample portfolio holdings"
            }
          />
        </div>
      </section>

      {/* Overlap & Concentration Findings */}
      <section className="rounded-3xl border border-[#182418]/10 bg-[#F5FCEB] p-6 sm:p-7 space-y-4">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-display text-lg font-semibold text-[#182418]">
            Overlap and concentration
          </h2>
          <Link
            href="/app/actions"
            className="text-xs font-semibold text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
          >
            Review switch plan
          </Link>
        </div>

        <ul className="space-y-3 text-sm text-[#4E5C48]">
          {state.xray.overlapAlerts.map((alert, i) => (
            <li
              key={`ov-${i}`}
              className="flex items-start gap-2.5 rounded-2xl bg-white/80 p-3.5 text-xs leading-relaxed"
            >
              <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-[#182418]" />
              <span>{alert}</span>
            </li>
          ))}
          {state.xray.concentrationAlerts.map((c, i) => (
            <li
              key={`conc-${i}`}
              className="flex items-start gap-2.5 rounded-2xl bg-white/80 p-3.5 text-xs leading-relaxed"
            >
              <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-[#C68B4B]" />
              <span>
                <strong className="text-[#182418]">{c.name}</strong> (
                {c.weightPct.toFixed(1)}%): {c.reason}
              </span>
            </li>
          ))}
          {state.xray.overlapAlerts.length === 0 &&
            state.xray.concentrationAlerts.length === 0 && (
              <li className="text-xs text-[#4E5C48]">
                No overlap or concentration flags detected in your current statement.
              </li>
            )}
        </ul>
      </section>

      {/* Filterable Holdings Audit Table */}
      <section className="rounded-3xl border border-[#182418]/10 bg-white p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-display text-lg font-semibold text-[#182418]">
            Fund-by-Fund Audit ({filteredHoldings.length})
          </h2>
          <div className="flex items-center gap-1.5 rounded-full bg-[#F7F7F2] p-1">
            {(["ALL", "REGULAR", "DIRECT"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setFilter(tab)}
                className={`rounded-full px-3.5 py-1 text-xs font-medium transition-colors cursor-pointer ${
                  filter === tab
                    ? "bg-[#182418] text-[#DFF264] font-semibold"
                    : "text-[#4E5C48] hover:text-[#182418]"
                }`}
              >
                {tab === "ALL" ? "All" : tab === "REGULAR" ? "Regular" : "Direct"}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#182418]/10 text-[#6B756B]">
                <th className="py-3 pr-4 font-medium">Scheme</th>
                <th className="py-3 px-3 font-medium">Plan</th>
                <th className="py-3 px-3 font-medium">TER</th>
                <th className="py-3 px-3 font-medium">Exit Load</th>
                <th className="py-3 pl-3 text-right font-medium">Current Value</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#182418]/8">
              {filteredHoldings.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-xs text-[#6B756B]">
                    No {filter === "ALL" ? "" : filter.toLowerCase() + " "}holdings found in this statement.
                  </td>
                </tr>
              ) : (
                filteredHoldings.map((h) => (
                  <tr key={h.id}>
                    <td className="py-3.5 pr-4">
                      <p className="font-semibold text-[#182418]">{h.name}</p>
                      <p className="text-[11px] text-[#6B756B]">{h.isin}</p>
                    </td>
                    <td className="py-3.5 px-3">
                      <span
                        className={`inline-block rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${
                          h.planType === "REGULAR"
                            ? "bg-[#FFF4E5] text-[#9A5B13]"
                            : "bg-[#F5FCEB] text-[#16A34A]"
                        }`}
                      >
                        {h.planType}
                      </span>
                    </td>
                    <td className="py-3.5 px-3 tabular-nums text-[#4E5C48]">
                      {h.annualTerPct.toFixed(2)}%
                    </td>
                    <td className="py-3.5 px-3">
                      <span
                        className={
                          h.exitLoadFree
                            ? "text-[#16A34A] font-medium"
                            : "text-[#C68B4B] font-medium"
                        }
                      >
                        {h.exitLoadFree ? "₹0 (Free)" : "Within 365d"}
                      </span>
                    </td>
                    <td className="py-3.5 pl-3 text-right font-semibold text-[#182418] tabular-nums">
                      {formatInrExact(h.marketValueInr)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </AppShell>
  );
}
