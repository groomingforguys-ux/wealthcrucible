"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Activity, AlertTriangle, ArrowRight, ShieldCheck } from "lucide-react";
import { SpotlightCard } from "@/components/ui/Primitives";
import {
  fetchThreeBasketBacktest,
  fetchThreeBaskets,
} from "@/lib/threeBasketsApi";
import type {
  BacktestMetricsResponse,
  ThreeBasketSummary,
} from "@/types/threeBaskets";

const FEATURED_SLUGS = [
  { slug: "equity-core", label: "Equity" },
  { slug: "multi-asset-balanced", label: "Multi-Asset" },
  { slug: "mf-wealth-core", label: "Mutual Funds" },
] as const;

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString("en-IN")}`;
}

function buildSvgPath(
  points: Array<{ date: string; tri_value: number; raw_value: number }>,
  width: number,
  height: number
): {
  linePath: string;
  areaPath: string;
  minVal: number;
  maxVal: number;
} {
  if (points.length < 2) {
    return { linePath: "", areaPath: "", minVal: 0, maxVal: 0 };
  }
  const sampled =
    points.length > 180
      ? points.filter((_, idx) => idx % Math.ceil(points.length / 180) === 0 || idx === points.length - 1)
      : points;

  const vals = sampled.map((p) => p.tri_value);
  const minVal = Math.min(...vals);
  const maxVal = Math.max(...vals);
  const span = Math.max(1e-6, maxVal - minVal);
  const padX = 8;
  const padY = 12;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const coords = sampled.map((pt, i) => {
    const x = padX + (i / (sampled.length - 1)) * innerW;
    const y = padY + innerH - ((pt.tri_value - minVal) / span) * innerH;
    return [x, y] as const;
  });

  const linePath = coords.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${coords[coords.length - 1][0].toFixed(1)},${(height - padY).toFixed(1)} L${coords[0][0].toFixed(1)},${(height - padY).toFixed(1)} Z`;
  return { linePath, areaPath, minVal, maxVal };
}

export default function BasketPerformance() {
  const [selectedSlug, setSelectedSlug] = useState<string>("equity-core");
  const [baskets, setBaskets] = useState<ThreeBasketSummary[]>([]);
  const [backtestData, setBacktestData] = useState<BacktestMetricsResponse | null>(null);
  const [loadingBaskets, setLoadingBaskets] = useState<boolean>(true);
  const [loadingBacktest, setLoadingBacktest] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoadingBaskets(true);
    fetchThreeBaskets()
      .then((res) => {
        if (!active) return;
        setBaskets(res);
        setErrorMsg(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setErrorMsg(err instanceof Error ? err.message : "Unable to load 3-Basket Engine.");
      })
      .finally(() => {
        if (active) setLoadingBaskets(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    setLoadingBacktest(true);
    fetchThreeBasketBacktest(selectedSlug)
      .then((res) => {
        if (!active) return;
        setBacktestData(res);
        setErrorMsg(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setErrorMsg(err instanceof Error ? err.message : "Unable to load TRI backtest.");
      })
      .finally(() => {
        if (active) setLoadingBacktest(false);
      });
    return () => {
      active = false;
    };
  }, [selectedSlug]);

  const currentBasket = useMemo(
    () => baskets.find((b) => b.slug === selectedSlug),
    [baskets, selectedSlug]
  );

  const chartSvg = useMemo(() => {
    if (!backtestData?.curve?.length) return null;
    return buildSvgPath(backtestData.curve, 640, 210);
  }, [backtestData]);

  return (
    <section
      id="performance"
      className="py-20 bg-[#F7F7F2] text-[#182418] border-t border-[#182418]/10"
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
          <div>
            <h2 className="font-display text-3xl md:text-4xl font-medium tracking-[-0.03em] leading-[1.08]">
              Three unified baskets. TRI-adjusted performance.
            </h2>
            <p className="mt-2.5 text-sm md:text-base text-[#526052] max-w-2xl">
              Explore SikkaWealth&apos;s Equity, Multi-Asset, and Mutual Fund baskets—powered by one unified schema, real AMFI &amp; NSE feeds, and India-aware tax &amp; lot-sizing.
            </p>
          </div>

          <div
            role="tablist"
            aria-label="3-Basket selector"
            className="inline-flex rounded-xl bg-white border border-[#182418]/10 p-1 self-start md:self-auto shrink-0"
          >
            {FEATURED_SLUGS.map((item) => {
              const isActive = selectedSlug === item.slug;
              return (
                <button
                  key={item.slug}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  onClick={() => setSelectedSlug(item.slug)}
                  className={`px-4 min-h-[42px] rounded-lg text-xs font-semibold transition-all active:scale-[0.98] cursor-pointer ${
                    isActive
                      ? "bg-[#182418] text-[#DFF264]"
                      : "text-[#526052] hover:text-[#182418]"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </div>

        {errorMsg && (
          <div className="mt-6 rounded-2xl border border-amber-500/30 bg-amber-50/80 px-4 py-3 text-xs text-amber-950 flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 shrink-0 text-amber-700" />
            <span>Live engine connection unavailable ({errorMsg}). Ensure the FastAPI backend is running.</span>
          </div>
        )}

        <SpotlightCard className="mt-8 p-6 sm:p-8 !bg-white !rounded-[24px] !border-[#182418]/10">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            <div className="lg:col-span-6 space-y-5">
              <div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F5FCEB] border border-[#182418]/10 px-3 py-1 text-[11px] font-semibold text-[#182418]">
                  <ShieldCheck className="w-3.5 h-3.5 text-[#16A34A]" />
                  {currentBasket
                    ? `${currentBasket.regulatory_mode} • ${currentBasket.execution_rail === "DEMAT_EXCHANGE" ? "NSE Demat" : "RTA / AMFI"}`
                    : loadingBaskets
                      ? "Loading basket..."
                      : "Sikka 3-Basket Engine"}
                </span>
                <h3 className="mt-3 text-xl font-semibold text-[#182418]">
                  {currentBasket?.name ?? "Sikka 3-Basket Portfolio"}
                </h3>
                <p className="mt-1.5 text-sm text-[#526052]">
                  {currentBasket?.description ?? "Institutional recipe backed by live market data."}
                </p>
              </div>

              {currentBasket && (
                <div className="grid grid-cols-3 gap-3 rounded-xl bg-[#F7F7F2] p-3.5 text-xs">
                  <div>
                    <div className="text-[#6B756B]">Min Ticket</div>
                    <div className="mt-0.5 font-semibold tabular-nums">
                      {formatINR(currentBasket.min_investment_inr)}
                    </div>
                  </div>
                  <div>
                    <div className="text-[#6B756B]">Cadence</div>
                    <div className="mt-0.5 font-semibold">{currentBasket.rebalance_cadence}</div>
                  </div>
                  <div>
                    <div className="text-[#6B756B]">Constituents</div>
                    <div className="mt-0.5 font-semibold tabular-nums">
                      {currentBasket.active_version.constituents.length}
                    </div>
                  </div>
                </div>
              )}

              <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                {loadingBaskets && !currentBasket ? (
                  <div className="text-xs text-[#6B756B]">Loading constituents from /api/v1/three-baskets...</div>
                ) : (
                  currentBasket?.active_version.constituents.slice(0, 6).map((c) => (
                    <div
                      key={c.instrument_id}
                      className="flex items-center justify-between rounded-xl border border-[#182418]/8 px-3.5 py-2 text-xs"
                    >
                      <div>
                        <span className="font-semibold text-[#182418]">{c.symbol}</span>
                        <span className="ml-2 text-[#6B756B]">{c.sleeve.replace(/_/g, " ")}</span>
                      </div>
                      <span className="font-semibold tabular-nums text-[#182418]">
                        {(c.target_weight_bps / 100).toFixed(1)}%
                      </span>
                    </div>
                  ))
                )}
              </div>

              <div className="pt-2 flex flex-wrap gap-3">
                <Link
                  href={`/baskets/${selectedSlug}`}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-semibold text-[#F5FCEB] transition active:scale-[0.98]"
                >
                  Open Full Simulator
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
                <Link
                  href="/baskets"
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#182418]/20 px-4 py-2 text-xs font-semibold text-[#182418] transition active:scale-[0.98]"
                >
                  Compare All 3 Baskets
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6 flex flex-col justify-between space-y-5">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="rounded-xl bg-[#F7F7F2] p-3 text-xs">
                  <div className="text-[#6B756B]">CAGR (TRI)</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">
                    {backtestData ? `${backtestData.cagr_pct}%` : "—"}
                  </div>
                </div>
                <div className="rounded-xl bg-[#F7F7F2] p-3 text-xs">
                  <div className="text-[#6B756B]">Max DD</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">
                    {backtestData ? `${backtestData.max_drawdown_pct}%` : "—"}
                  </div>
                </div>
                <div className="rounded-xl bg-[#F7F7F2] p-3 text-xs">
                  <div className="text-[#6B756B]">Sharpe</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">
                    {backtestData ? backtestData.sharpe_ratio : "—"}
                  </div>
                </div>
                <div className="rounded-xl bg-[#F7F7F2] p-3 text-xs">
                  <div className="text-[#6B756B]">Volatility</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">
                    {backtestData ? `${backtestData.volatility_pct}%` : "—"}
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2]/60 p-4">
                <div className="flex items-center justify-between text-xs text-[#526052] mb-2">
                  <span className="inline-flex items-center gap-1.5 font-medium text-[#182418]">
                    <Activity className="w-3.5 h-3.5 text-[#0D9468]" />
                    Distribution-Adjusted TRI Curve
                  </span>
                  <span className="tabular-nums">
                    {backtestData ? `${backtestData.start_date} → ${backtestData.end_date}` : ""}
                  </span>
                </div>
                {loadingBacktest || !chartSvg ? (
                  <div className="h-[210px] flex items-center justify-center text-xs text-[#6B756B]">
                    Computing TRI backtest...
                  </div>
                ) : (
                  <svg viewBox="0 0 640 210" className="w-full h-[210px]">
                    <path d={chartSvg.areaPath} fill="rgba(13, 148, 104, 0.12)" />
                    <path d={chartSvg.linePath} fill="none" stroke="#0D9468" strokeWidth="2.5" />
                  </svg>
                )}
              </div>
            </div>
          </div>
        </SpotlightCard>
      </div>
    </section>
  );
}
