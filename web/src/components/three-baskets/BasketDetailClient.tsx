"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Calculator, Layers, ShieldCheck, TrendingUp } from "lucide-react";
import {
  fetchThreeBasketBacktest,
  fetchThreeBasketDetail,
  simulateThreeBasketInvestment,
} from "@/lib/threeBasketsApi";
import type {
  BacktestMetricsResponse,
  InvestmentSimulationResponse,
  RiskProfile,
  ThreeBasketSummary,
} from "@/types/threeBaskets";

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString("en-IN")}`;
}

function buildCurvePath(
  points: Array<{ date: string; tri_value: number; raw_value: number }>,
  key: "tri_value" | "raw_value",
  minVal: number,
  maxVal: number,
  width = 640,
  height = 200
): string {
  if (points.length < 2) return "";
  const span = Math.max(1e-6, maxVal - minVal);
  const padX = 8;
  const padY = 12;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;
  return points
    .map((pt, i) => {
      const x = padX + (i / (points.length - 1)) * innerW;
      const y = padY + innerH - ((pt[key] - minVal) / span) * innerH;
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

export default function BasketDetailClient({ slug }: { slug: string }) {
  const [basket, setBasket] = useState<ThreeBasketSummary | null>(null);
  const [preset, setPreset] = useState<RiskProfile>("BALANCED");
  const [backtest, setBacktest] = useState<BacktestMetricsResponse | null>(null);
  const [amountInput, setAmountInput] = useState<string>("100000");
  const [sim, setSim] = useState<InvestmentSimulationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [simLoading, setSimLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      fetchThreeBasketDetail(slug, preset),
      fetchThreeBasketBacktest(slug, preset),
    ])
      .then(([detail, bt]) => {
        if (!active) return;
        setBasket(detail);
        setBacktest(bt);
        setAmountInput(String(Math.max(detail.min_investment_inr, 100000)));
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load basket");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [slug, preset]);

  useEffect(() => {
    if (!basket) return;
    const amt = Number(amountInput);
    if (!Number.isFinite(amt) || amt <= 0) return;
    let active = true;
    setSimLoading(true);
    simulateThreeBasketInvestment(slug, amt, basket.preset_weights ? preset : undefined)
      .then((res) => {
        if (active) setSim(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setSimLoading(false);
      });
    return () => {
      active = false;
    };
  }, [basket, slug, preset, amountInput]);

  const sleeveTotals = useMemo(() => {
    if (!basket) return [];
    const map: Record<string, number> = {};
    for (const c of basket.active_version.constituents) {
      map[c.sleeve] = (map[c.sleeve] ?? 0) + c.target_weight_bps;
    }
    return Object.entries(map).map(([sleeve, bps]) => ({
      sleeve,
      pct: bps / 100,
    }));
  }, [basket]);

  const chartBounds = useMemo(() => {
    if (!backtest || backtest.curve.length < 2) {
      return { triPath: "", rawPath: "", minVal: 0, maxVal: 100 };
    }
    const vals = backtest.curve.flatMap((p) => [p.tri_value, p.raw_value]);
    const minVal = Math.min(...vals);
    const maxVal = Math.max(...vals);
    return {
      triPath: buildCurvePath(backtest.curve, "tri_value", minVal, maxVal),
      rawPath: buildCurvePath(backtest.curve, "raw_value", minVal, maxVal),
      minVal,
      maxVal,
    };
  }, [backtest]);

  if (loading && !basket) {
    return (
      <main className="mx-auto max-w-6xl px-6 py-12">
        <div className="h-96 animate-pulse rounded-2xl bg-[#F7F7F2]" />
      </main>
    );
  }

  if (error || !basket) {
    return (
      <main className="mx-auto max-w-6xl px-6 py-12">
        <Link href="/baskets" className="text-xs font-medium text-[#4E5C48] hover:text-[#182418]">
          ← Back to 3-Basket Showcase
        </Link>
        <div className="mt-6 rounded-2xl border border-red-300 bg-red-50 p-6 text-sm text-red-800">
          {error ?? "Basket not found"}
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#FFFFFF] text-[#182418]">
      <header className="border-b border-[#192811]/10 bg-[#F7F7F2]/70">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-5">
          <div>
            <Link href="/baskets" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#4E5C48] hover:text-[#182418]">
              ← All 3 Baskets
            </Link>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#182418] sm:text-3xl">
              {basket.name}
            </h1>
            <p className="mt-1 max-w-2xl text-sm text-[#4E5C48]">{basket.description}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#0D9468]/25 bg-[#ECFDF5] px-3 py-1 text-xs font-medium text-[#065F46]">
              <ShieldCheck className="h-3.5 w-3.5" />
              {basket.regulatory_mode}
            </span>
            <span className="rounded-full bg-[#182418] px-3 py-1 text-xs font-medium text-[#F5FCEB] tabular-nums">
              Min Ticket {formatINR(basket.min_investment_inr)}
            </span>
            <Link
              href={`/personalize?basket=${basket.slug}`}
              className="rounded-full bg-[#DFF264] px-3.5 py-1 text-xs font-semibold text-[#182418] transition active:scale-[0.98]"
            >
              Personalize This Basket →
            </Link>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-6xl space-y-8 px-6 py-10">
        {basket.preset_weights && (
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#192811]/12 bg-[#F7F7F2] p-4">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#4E5C48]">
                Multi-Asset Allocation Preset
              </div>
              <div className="mt-0.5 text-xs text-[#6B756B]">
                Switch risk presets cleanly on the same single-rail NSE Demat basket
              </div>
            </div>
            <div className="flex gap-2">
              {(["AGGRESSIVE", "BALANCED", "CONSERVATIVE"] as RiskProfile[]).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPreset(p)}
                  className={`rounded-full px-4 py-1.5 text-xs font-medium transition active:scale-[0.98] ${
                    preset === p
                      ? "bg-[#182418] text-[#F5FCEB]"
                      : "border border-[#192811]/15 bg-[#FFFFFF] text-[#4E5C48] hover:text-[#182418]"
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </section>
        )}

        {/* TRI Performance & Metrics */}
        {backtest && (
          <section className="rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-[#0D9468]" />
                <h2 className="text-base font-semibold text-[#182418]">
                  TRI-Adjusted Performance ({backtest.start_date} → {backtest.end_date})
                </h2>
              </div>
              <div className="flex items-center gap-4 text-xs text-[#4E5C48]">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-4 rounded-full bg-[#0D9468]" /> TRI (Distributions Reinvested)
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-4 rounded-full bg-[#C68B4B]" /> Raw Price
                </span>
              </div>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
              {[
                { label: "CAGR (TRI)", val: `${backtest.cagr_pct}%` },
                { label: "Max Drawdown", val: `${backtest.max_drawdown_pct}%` },
                { label: "Volatility", val: `${backtest.volatility_pct}%` },
                { label: "Sharpe", val: String(backtest.sharpe_ratio) },
                { label: "Sortino", val: String(backtest.sortino_ratio) },
              ].map((m) => (
                <div key={m.label} className="rounded-xl bg-[#F7F7F2] p-3">
                  <div className="text-[11px] text-[#6B756B]">{m.label}</div>
                  <div className="mt-0.5 text-lg font-semibold text-[#182418] tabular-nums">{m.val}</div>
                </div>
              ))}
            </div>

            <div className="mt-5 overflow-hidden rounded-xl border border-[#192811]/10 bg-[#F7F7F2]/50 p-3">
              <svg viewBox="0 0 640 200" className="h-48 w-full">
                <path d={chartBounds.rawPath} fill="none" stroke="#C68B4B" strokeWidth="1.75" strokeDasharray="4 3" />
                <path d={chartBounds.triPath} fill="none" stroke="#0D9468" strokeWidth="2.5" />
              </svg>
            </div>
          </section>
        )}

        {/* Sleeve Breakdown & Constituents */}
        <section className="grid gap-6 lg:grid-cols-3">
          <div className="rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <div className="flex items-center gap-2">
              <Layers className="h-4 w-4 text-[#182418]" />
              <h2 className="text-base font-semibold">Sleeve Allocation</h2>
            </div>
            <div className="mt-4 space-y-3">
              {sleeveTotals.map((s) => (
                <div key={s.sleeve}>
                  <div className="flex justify-between text-xs">
                    <span className="font-medium text-[#182418]">{s.sleeve.replace(/_/g, " ")}</span>
                    <span className="text-[#4E5C48] tabular-nums">{s.pct.toFixed(1)}%</span>
                  </div>
                  <div className="mt-1 h-2 overflow-hidden rounded-full bg-[#F4F6F0]">
                    <div
                      className="h-full rounded-full bg-[#182418]"
                      style={{ width: `${Math.min(100, s.pct)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6 lg:col-span-2">
            <h2 className="text-base font-semibold">Constituents (v{basket.active_version.version_number})</h2>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[#192811]/10 text-[#6B756B]">
                    <th className="py-2 pr-3 font-medium">Instrument</th>
                    <th className="py-2 pr-3 font-medium">Sleeve</th>
                    <th className="py-2 pr-3 font-medium">ISIN</th>
                    <th className="py-2 pr-3 text-right font-medium">LTP / NAV</th>
                    <th className="py-2 text-right font-medium">Weight</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#192811]/8">
                  {basket.active_version.constituents.map((c) => (
                    <tr key={c.instrument_id}>
                      <td className="py-2.5 pr-3">
                        <div className="font-medium text-[#182418]">{c.symbol}</div>
                        <div className="text-[11px] text-[#6B756B]">{c.name}</div>
                      </td>
                      <td className="py-2.5 pr-3 text-[#4E5C48]">{c.sleeve.replace(/_/g, " ")}</td>
                      <td className="py-2.5 pr-3 font-mono text-[11px] text-[#6B756B]">{c.isin}</td>
                      <td className="py-2.5 pr-3 text-right tabular-nums">₹{c.latest_price.toLocaleString("en-IN")}</td>
                      <td className="py-2.5 text-right font-semibold tabular-nums">
                        {(c.target_weight_bps / 100).toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        {/* Interactive Investment / SIP Simulator */}
        <section className="rounded-2xl border border-[#192811]/12 bg-[#F7F7F2] p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <Calculator className="h-4 w-4 text-[#182418]" />
              <h2 className="text-base font-semibold">Interactive Investment / SIP Simulator</h2>
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="sim-amt" className="text-xs font-medium text-[#4E5C48]">
                Amount (INR):
              </label>
              <input
                id="sim-amt"
                type="number"
                min={1000}
                step={5000}
                value={amountInput}
                onChange={(e) => setAmountInput(e.target.value)}
                className="w-36 rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-3 py-1.5 text-sm font-medium text-[#182418] tabular-nums"
              />
            </div>
          </div>

          {sim && (
            <div className="mt-5 space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                  <div className="text-[#6B756B]">Deployed Capital</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">{formatINR(sim.deployed_amount_inr)}</div>
                </div>
                <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                  <div className="text-[#6B756B]">Cash Buffer Retained</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">{formatINR(sim.cash_buffer_inr)}</div>
                </div>
                <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                  <div className="text-[#6B756B]">Max Weight Error</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">±{sim.max_weight_error_pct}%</div>
                </div>
                <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                  <div className="text-[#6B756B]">Order Legs</div>
                  <div className="mt-0.5 text-base font-semibold tabular-nums">
                    {simLoading ? "…" : sim.legs.length}
                  </div>
                </div>
              </div>

              <div className="overflow-x-auto rounded-xl border border-[#192811]/10 bg-[#FFFFFF] p-4">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#192811]/10 text-[#6B756B]">
                      <th className="py-2 pr-3 font-medium">Seq</th>
                      <th className="py-2 pr-3 font-medium">Symbol</th>
                      <th className="py-2 pr-3 font-medium">Side</th>
                      <th className="py-2 pr-3 text-right font-medium">
                        {sim.execution_rail === "DEMAT_EXCHANGE" ? "Integer Shares" : "Snapped Amount (₹)"}
                      </th>
                      <th className="py-2 pr-3 text-right font-medium">Limit Price</th>
                      <th className="py-2 text-right font-medium">Est. Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#192811]/8">
                    {sim.legs.map((leg) => (
                      <tr key={`${leg.sequence_order}-${leg.instrument_id}`}>
                        <td className="py-2 pr-3 tabular-nums text-[#6B756B]">{leg.sequence_order + 1}</td>
                        <td className="py-2 pr-3 font-medium text-[#182418]">{leg.symbol}</td>
                        <td className="py-2 pr-3">
                          <span className="rounded bg-[#ECFDF5] px-2 py-0.5 text-[11px] font-medium text-[#065F46]">
                            {leg.side}
                          </span>
                        </td>
                        <td className="py-2 pr-3 text-right font-semibold tabular-nums">
                          {sim.execution_rail === "DEMAT_EXCHANGE"
                            ? leg.quantity_or_amount
                            : formatINR(leg.quantity_or_amount)}
                        </td>
                        <td className="py-2 pr-3 text-right tabular-nums text-[#4E5C48]">
                          {leg.limit_price ? `₹${leg.limit_price.toFixed(2)}` : "NAV"}
                        </td>
                        <td className="py-2 text-right font-medium tabular-nums">
                          {formatINR(leg.estimated_value_inr)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
