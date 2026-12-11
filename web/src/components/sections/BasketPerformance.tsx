"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronRight, Download, Info } from "lucide-react";
import { SpotlightCard, NumberTicker, MagneticButton } from "@/components/ui/Primitives";
import { fetchBasketPerformance, type BasketPerformanceResponse, formatINR, formatPct } from "@/lib/basketPerformanceApi";

export type BasketPerformanceId = "aggressive" | "balanced" | "conservative";

const BASKET_LABELS: Record<BasketPerformanceId, string> = {
  aggressive: "Aggressive",
  balanced: "Balanced",
  conservative: "Conservative",
};

const BASKET_DESCRIPTIONS: Record<BasketPerformanceId, string> = {
  aggressive: "High-growth mandate with concentrated momentum and alpha sleeves. Rules-based -12% hard stop.",
  balanced: "Flagship long-term compounder anchored in quality large caps and emerging sector leaders.",
  conservative: "Capital-preservation core combining short-duration sovereign debt, gold ETFs, and low-vol large caps.",
};

const METRIC_CONFIG = [
  { key: "cagr_pct", label: "CAGR", format: (v: number) => formatPct(v, 2), positive: true },
  { key: "max_drawdown_pct", label: "Max Drawdown", format: (v: number) => formatPct(v, 2), positive: false },
  { key: "sharpe", label: "Sharpe", format: (v: number) => v.toFixed(2), positive: true },
  { key: "sortino", label: "Sortino", format: (v: number) => v.toFixed(2), positive: true },
  { key: "rebalance_count", label: "Rebalances", format: (v: number) => v.toString(), positive: null },
] as const;

function Sparkline({ data, color, height = 60, strokeWidth = 1.5 }: {
  data: number[];
  color: string;
  height?: number;
  strokeWidth?: number;
}) {
  if (!data.length) return null;

  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;

  const points = data.map((value, index) => {
    const x = data.length === 1 ? 50 : (index / (data.length - 1)) * 100;
    const y = 100 - ((value - min) / range) * 100;
    return `${x.toFixed(2)},${y.toFixed(2)}`;
  });
  const linePath = points.map((pt, i) => `${i === 0 ? "M" : "L"}${pt}`).join(" ");

  return (
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="w-full h-full" aria-hidden="true">
      <defs>
        <linearGradient id="sparkline-gradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={0.3} />
          <stop offset="100%" stopColor={color} stopOpacity={0} />
        </linearGradient>
      </defs>
      <path
        d={linePath}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
      <path
        d={`${linePath} L100,100 L0,100 Z`}
        fill="url(#sparkline-gradient)"
        opacity={0.6}
      />
    </svg>
  );
}

function MetricCard({ label, value, positive, trend }: {
  label: string;
  value: string;
  positive?: boolean | null;
  trend?: "up" | "down" | "neutral";
}) {
  return (
    <div className="flex flex-col gap-1.5 p-4 border border-[#182418]/10 rounded-xl bg-[#FFFFFF]">
      <span className="text-[11px] font-medium text-[#6B756B] tracking-wide uppercase">{label}</span>
      <span className="font-display text-2xl font-medium tabular-nums text-[#182418]">{value}</span>
      {(trend === "up" || trend === "down") && (
        <span className={`text-xs font-semibold flex items-center gap-1 ${positive ? "text-[#0D9468]" : "text-[#E03E3E]"}`}>
          {trend === "up" ? "▲" : "▼"}
        </span>
      )}
    </div>
  );
}

function RebalanceTable({ rebalanceLog }: { rebalanceLog: BasketPerformanceResponse["rebalance_log"] }) {
  if (!rebalanceLog.length) return null;

  return (
    <div className="overflow-x-auto border border-[#182418]/10 rounded-xl">
      <table className="w-full text-sm" role="table">
        <thead>
          <tr className="bg-[#F7F7F2] border-b border-[#182418]/10 text-left text-[11px] font-semibold text-[#6B756B] uppercase tracking-wider">
            <th className="px-4 py-3">Date</th>
            <th className="px-4 py-3">Trigger</th>
            <th className="px-4 py-3 tabular-nums text-right">Turnover %</th>
            <th className="px-4 py-3 tabular-nums text-right">Cost (₹)</th>
            <th className="px-4 py-3 tabular-nums text-right">Max Sleeve Drift</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#182418]/10">
          {rebalanceLog.map((entry, idx) => (
            <tr key={entry.date} className={idx % 2 === 0 ? "bg-[#FFFFFF]" : "bg-[#F7F7F2]"} >
              <td className="px-4 py-3 font-mono tabular-nums text-[#182418]">{entry.date}</td>
              <td className="px-4 py-3 text-[#526052] max-w-xs truncate" title={entry.trigger}>
                {entry.trigger}
              </td>
              <td className="px-4 py-3 tabular-nums text-right font-medium text-[#182418]">
                {entry.turnover_pct.toFixed(2)}%
              </td>
              <td className="px-4 py-3 tabular-nums text-right font-medium text-[#182418]">
                ₹{Math.round(entry.total_cost_inr).toLocaleString("en-IN")}
              </td>
              <td className="px-4 py-3 tabular-nums text-right text-[#6B756B]">
                {entry.max_sleeve_drift_pp.toFixed(1)}pp
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function BasketPerformance() {
  const [basketId, setBasketId] = useState<BasketPerformanceId>("balanced");
  const [data, setData] = useState<BasketPerformanceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchBasketPerformance(basketId)
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to load performance data");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => { cancelled = true; };
  }, [basketId]);

  const equityValues = useMemo(() => data?.equity_curve.map((d) => d.value) ?? [], [data]);
  const drawdownValues = useMemo(() => data?.drawdown_series.map((d) => d.drawdown_pct) ?? [], [data]);

  if (loading) {
    return (
      <section className="bg-[#F7F7F2] text-[#182418] py-24 border-y border-[#182418]/10" id="performance">
        <div className="max-w-[1240px] mx-auto px-6">
          <div className="grid lg:grid-cols-12 gap-12 lg:gap-16 items-end">
            <div className="lg:col-span-7">
              <div className="h-12 bg-[#E8E9E2] rounded-xl w-3/4 animate-pulse" />
            </div>
          </div>
        </div>
      </section>
    );
  }

  if (error || !data) {
    return (
      <section className="bg-[#F7F7F2] text-[#182418] py-24 border-y border-[#182418]/10" id="performance">
        <div className="max-w-[1240px] mx-auto px-6 text-center">
          <p className="text-[#E03E3E]">Unable to load performance data</p>
          <p className="text-sm text-[#6B756B] mt-2">{error || "Unknown error"}</p>
        </div>
      </section>
    );
  }

  const metrics = data.summary_metrics;
  const windows = data.windows;

  return (
    <section className="bg-[#F7F7F2] text-[#182418] py-24 border-y border-[#182418]/10" id="performance">
      <div className="max-w-[1240px] mx-auto px-6">
        {/* Header */}
        <div className="grid lg:grid-cols-12 gap-12 lg:gap-16 items-end">
          <div className="lg:col-span-7">
            <h2 className="font-display text-[clamp(2.35rem,5vw,4.4rem)] font-medium tracking-[-0.035em] leading-[0.98] text-balance">
              {BASKET_LABELS[basketId]} — Backtested Performance
            </h2>
          </div>
          <div className="lg:col-span-5">
            <p className="text-base sm:text-lg text-[#526052] leading-relaxed max-w-[58ch]">
              {BASKET_DESCRIPTIONS[basketId]}
            </p>
          </div>
        </div>

        {/* Basket Selector Tabs */}
        <div className="mt-12 border-y border-[#182418]/15" role="tablist" aria-label="Performance baskets">
          {(["aggressive", "balanced", "conservative"] as BasketPerformanceId[]).map((id) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={id === basketId}
              onClick={() => setBasketId(id)}
              className={`w-full grid sm:grid-cols-[180px_1fr_120px] gap-3 sm:gap-6 items-center py-5 px-1 text-left transition-colors active:scale-[0.995] ${
                id === basketId ? "text-[#182418]" : "text-[#6B756B] hover:text-[#182418]"
              }`}
            >
              <span className={`font-display text-2xl tracking-[-0.03em] ${id === basketId ? "font-semibold" : "font-medium"}`}>
                {BASKET_LABELS[id]}
              </span>
              <span className="text-sm leading-relaxed text-[#526052]">{BASKET_DESCRIPTIONS[id]}</span>
              <span className="text-sm font-semibold tabular-nums sm:text-right text-[#182418]">
                {metrics.cagr_pct.toFixed(1)}% CAGR
              </span>
              <span className={`h-px w-full sm:col-span-3 ${id === basketId ? "bg-[#182418]" : "bg-transparent"}`} />
            </button>
          ))}
        </div>

        {/* Equity Curve + Drawdown Charts */}
        <div className="mt-12 grid lg:grid-cols-2 gap-8">
          {/* Equity Curve */}
          <SpotlightCard className="p-6">
            <div className="flex items-baseline justify-between gap-4 mb-6">
              <h3 className="font-display text-xl font-medium">Equity Curve</h3>
              <span className="text-xs text-[#6B756B]">
                {data.equity_curve[0]?.date} → {data.equity_curve[data.equity_curve.length - 1]?.date}
              </span>
            </div>
            <div className="h-72 relative" ref={chartRef}>
              <Sparkline data={equityValues} color="#16A34A" height={288} strokeWidth={2} />
              <div className="absolute bottom-0 left-0 right-0 h-16 bg-gradient-to-t from-[#F7F7F2] to-transparent pointer-events-none" />
            </div>
            <div className="mt-4 flex items-center justify-between text-sm">
              <span className="text-[#6B756B]">Start: {formatINR(data.equity_curve[0]?.value ?? 0)}</span>
              <span className="font-semibold tabular-nums text-[#0D9468]">
                End: {formatINR(data.equity_curve[data.equity_curve.length - 1]?.value ?? 0)}
              </span>
              <span className={`font-semibold tabular-nums ${metrics.total_return_pct >= 0 ? "text-[#0D9468]" : "text-[#E03E3E]"}`}>
                {formatPct(metrics.total_return_pct, 2)} total
              </span>
            </div>
          </SpotlightCard>

          {/* Drawdown */}
          <SpotlightCard className="p-6">
            <div className="flex items-baseline justify-between gap-4 mb-6">
              <h3 className="font-display text-xl font-medium">Drawdown Series</h3>
              <span className="text-xs text-[#6B756B]">Peak-to-trough</span>
            </div>
            <div className="h-72 relative">
              <Sparkline data={drawdownValues} color="#E03E3E" height={288} strokeWidth={1.5} />
              <div className="absolute bottom-0 left-0 right-0 h-16 bg-gradient-to-t from-[#F7F7F2] to-transparent pointer-events-none" />
            </div>
            <div className="mt-4 flex items-center justify-between text-sm">
              <span className="text-[#6B756B]">Max Drawdown</span>
              <span className="font-semibold tabular-nums text-[#E03E3E]">
                {formatPct(metrics.max_drawdown_pct, 2)}
              </span>
              <span className="text-[#6B756B]">Annualized Vol: {metrics.annualized_volatility_pct.toFixed(2)}%</span>
            </div>
          </SpotlightCard>
        </div>

        {/* Summary Metrics Strip */}
        <div className="mt-10 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {METRIC_CONFIG.map((cfg) => {
            const value = metrics[cfg.key as keyof typeof metrics] as number;
            return (
              <MetricCard
                key={cfg.key}
                label={cfg.label}
                value={cfg.format(value)}
                positive={cfg.positive ?? undefined}
              />
            );
          })}
        </div>

        {/* Windowed Returns */}
        <div className="mt-10">
          <h3 className="font-display text-xl font-medium mb-4">Windowed Returns</h3>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {(["1Y", "3Y", "5Y"] as const).map((windowKey) => {
              const window = windows[windowKey];
              if (!window) return null;
              return (
                <SpotlightCard key={windowKey} className="p-5">
                  <div className="font-medium text-[#182418]">{windowKey} Return</div>
                  <div className="mt-2 font-display text-2xl font-semibold tabular-nums">
                    {window.return_pct >= 0 ? "+" : ""}{window.return_pct.toFixed(2)}%
                  </div>
                  <div className="mt-3 text-xs text-[#6B756B] space-y-1">
                    <div>Period: {window.start_date} → {window.end_date}</div>
                    <div>Max DD: {formatPct(window.max_drawdown_pct, 2)}</div>
                  </div>
                </SpotlightCard>
              );
            })}
          </div>
        </div>

        {/* Rebalance Log Table */}
        <div className="mt-10">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-display text-xl font-medium">Rebalance History</h3>
            <span className="text-xs text-[#6B756B]">{data.rebalance_log.length} rebalances since {data.summary_metrics.data_start}</span>
          </div>
          <RebalanceTable rebalanceLog={data.rebalance_log} />
        </div>

        {/* Methodology Note / SEBI Disclaimer */}
        <div className="mt-12 p-6 border border-[#182418]/15 rounded-2xl bg-[#FFFFFF]">
          <div className="flex items-start gap-3">
            <Info className="mt-0.5 h-5 w-5 shrink-0 text-[#C68B4B]" />
            <div className="text-sm leading-relaxed text-[#526052]">
              <p className="font-medium text-[#182418] mb-2">Methodology & Disclosure</p>
              <p>{data.methodology_note}</p>
              <p className="mt-4">
                <strong className="text-[#182418]">SEBI Disclaimer:</strong>{" "}
                This is a model portfolio for research subscription under SEBI (Research Analyst) Regulations, 2014.
                Execution is non-discretionary and performed directly by the client in their own Demat account.
                Past performance is not indicative of future results. Consult a SEBI-registered investment adviser
                before making investment decisions. All returns are gross of advisory fees, transaction costs,
                and taxes unless otherwise stated. The benchmark is NIFTY 50 TRI.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}