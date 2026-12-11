"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowRight, CheckCircle2, Lock, RefreshCw, ShieldCheck, X } from "lucide-react";
import PaymentCheckoutPanel from "@/components/pipeline/PaymentCheckoutPanel";
import {
  fetchPublicBasketDetail,
  fetchUnlockedBasket,
  formatINR,
  PublicBasketId,
  PublicBasketSpec,
  UnlockedBasketResponse,
} from "@/lib/sikkaApi";

const CAPITAL_PRESETS = [
  { label: "₹5L", value: 500_000 },
  { label: "₹15L", value: 1_500_000 },
  { label: "₹50L", value: 5_000_000 },
  { label: "₹1Cr", value: 10_000_000 },
] as const;

interface BasketPipelineModalProps {
  basketId: PublicBasketId | null;
  onClose: () => void;
}

export default function BasketPipelineModal({ basketId, onClose }: BasketPipelineModalProps) {
  const [capital, setCapital] = useState<number>(1_500_000);
  const [timeframe, setTimeframe] = useState<string>("3Y");
  const [spec, setSpec] = useState<PublicBasketSpec | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [unlocked, setUnlocked] = useState<UnlockedBasketResponse | null>(null);

  useEffect(() => {
    if (!basketId) return;
    const prevBodyOverflow = document.body.style.overflow;
    const prevHtmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    window.__sikkaLenis?.stop();

    return () => {
      document.body.style.overflow = prevBodyOverflow;
      document.documentElement.style.overflow = prevHtmlOverflow;
      window.__sikkaLenis?.start();
    };
  }, [basketId]);

  useEffect(() => {
    if (!basketId) return;
    let cancelled = false;
    setLoading(true);
    setErrorMsg(null);
    setUnlocked(null);
    fetchPublicBasketDetail(basketId, capital)
      .then((res) => {
        if (!cancelled) {
          setSpec(res);
          const avail = Object.keys(res.backtest_windows || {});
          if (avail.length > 0 && !avail.includes(timeframe)) {
            setTimeframe(avail.includes("3Y") ? "3Y" : avail[avail.length - 1]);
          }
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : "Could not load basket data.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [basketId, capital, timeframe]);

  const activeWindow = useMemo(() => {
    if (!spec?.backtest_windows) return null;
    return spec.backtest_windows[timeframe] || Object.values(spec.backtest_windows)[0] || null;
  }, [spec, timeframe]);

  const svgPaths = useMemo(() => {
    const pts = activeWindow?.chart?.basket || [];
    const bench = activeWindow?.chart?.nifty50 || [];
    if (pts.length < 2) return null;
    const all = [...pts, ...bench];
    const min = Math.min(...all);
    const max = Math.max(...all);
    const span = Math.max(1, max - min);
    const w = 540;
    const h = 140;
    const pad = 10;
    const toPath = (arr: number[]) =>
      arr
        .map((v, i) => {
          const x = (i / (arr.length - 1)) * w;
          const y = pad + (1 - (v - min) / span) * (h - pad * 2);
          return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(" ");
    return { basket: toPath(pts), bench: bench.length === pts.length ? toPath(bench) : "" };
  }, [activeWindow]);

  if (!basketId) return null;

  async function handleUnlocked(token?: string) {
    if (!basketId) return;
    try {
      const data = await fetchUnlockedBasket(basketId, capital, token);
      setUnlocked(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load unlocked basket.");
    }
  }

  const displayTitle =
    basketId === "SHIELD" ? "Shield" : basketId === "EDGE" ? "Edge" : "Core";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`${displayTitle} Portfolio Pipeline`}
      data-lenis-prevent
      onKeyDown={(e) => {
        if (e.key === "Escape") onClose();
      }}
      className="fixed inset-0 z-50 bg-[#16230F]/60 flex items-center justify-center p-4 overflow-hidden"
    >
      <button
        type="button"
        aria-label={`Close ${displayTitle} Portfolio Pipeline`}
        onClick={onClose}
        className="fixed inset-0 w-full h-full cursor-default"
      />
      <div
        data-lenis-prevent
        className="relative z-10 bg-[#F7F7F2] border border-[#16230F]/15 rounded-2xl max-w-3xl w-full max-h-[90vh] overflow-y-auto overscroll-contain p-6 sm:p-8 shadow-2xl space-y-6"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="font-display text-2xl sm:text-3xl font-medium text-[#16230F]">
              {displayTitle}
            </h3>
            {spec?.tagline && <p className="mt-1 text-sm text-[#5B6B54]">{spec.tagline}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close basket pipeline"
            className="w-10 h-10 rounded-full border border-[#16230F]/15 bg-white flex items-center justify-center text-[#16230F] cursor-pointer shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {loading && !spec ? (
          <div className="py-12 text-center text-sm text-[#5B6B54]">
            Loading real Parquet backtests, sector mix, and exact capital quote...
          </div>
        ) : errorMsg && !spec ? (
          <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800">
            {errorMsg}
          </div>
        ) : spec ? (
          <>
            {/* Capital Selector */}
            <div className="rounded-xl border border-[#16230F]/10 bg-white p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                <span className="text-xs font-semibold text-[#16230F]">
                  Allocation Capital (updates your exact payable fee)
                </span>
                <span className="text-sm font-semibold text-[#16230F] tabular-nums">
                  {formatINR(capital)}
                </span>
              </div>
              <div className="grid grid-cols-4 gap-2">
                {CAPITAL_PRESETS.map((p) => (
                  <button
                    key={p.label}
                    type="button"
                    onClick={() => setCapital(p.value)}
                    className={`min-h-[40px] rounded-lg border text-xs font-semibold cursor-pointer ${
                      capital === p.value
                        ? "bg-[#192811] text-[#DFF264] border-[#192811]"
                        : "bg-[#F7F7F2] text-[#16230F] border-[#16230F]/10"
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>

            {unlocked ? (
              <div className="rounded-xl border border-[#166534]/30 bg-white p-5 space-y-4">
                <div className="flex items-center gap-2 text-[#166534] font-semibold text-sm">
                  <CheckCircle2 className="w-5 h-5" />
                  <span>Unlocked Holdings &amp; Whole-Share Plan ({unlocked.holdings.length} instruments)</span>
                </div>
                <div className="divide-y divide-[#16230F]/10">
                  {unlocked.holdings.map((h) => (
                    <div key={h.ticker} className="py-2.5 flex items-center justify-between text-xs sm:text-sm">
                      <div>
                        <span className="font-semibold text-[#16230F]">{h.ticker}</span>
                        <span className="text-[#5B6B54] ml-2">{h.name}</span>
                        <div className="text-[11px] text-[#6B756B]">{h.sector}</div>
                      </div>
                      <div className="text-right tabular-nums">
                        <div className="font-semibold text-[#16230F]">
                          {h.suggested_shares} units · {h.weight_pct}%
                        </div>
                        <div className="text-[11px] text-[#5B6B54]">{formatINR(h.allocated_inr)}</div>
                      </div>
                    </div>
                  ))}
                </div>
                <a
                  href="/app"
                  className="w-full min-h-[46px] rounded-xl bg-[#192811] text-[#F5FCEB] text-sm font-semibold flex items-center justify-center gap-2"
                >
                  <span>Proceed to KYC, eSign &amp; 1-Tap Broker Execution</span>
                  <ArrowRight className="w-4 h-4" />
                </a>
              </div>
            ) : (
              <>
                {/* IP-Protected Sector Mix & Hints */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="rounded-xl border border-[#16230F]/10 bg-white p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold text-[#16230F]">
                        Sector Exposure
                      </span>
                      <span className="inline-flex items-center gap-1 text-[11px] text-[#5B6B54]">
                        <Lock className="w-3 h-3" /> {spec.security_count} holdings locked pre-payment
                      </span>
                    </div>
                    <div className="space-y-2.5">
                      {spec.sector_allocation.map((s) => (
                        <div key={s.sector}>
                          <div className="flex justify-between text-xs text-[#16230F] mb-1">
                            <span>{s.sector}</span>
                            <span className="font-semibold tabular-nums">{s.weight_pct}%</span>
                          </div>
                          <div className="h-2 rounded-full bg-[#EEF5E3] overflow-hidden">
                            <div
                              className="h-full bg-[#192811] rounded-full"
                              style={{ width: `${Math.min(100, s.weight_pct)}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                    <ul className="pt-2 border-t border-[#16230F]/10 space-y-1 text-xs text-[#5B6B54]">
                      {spec.hints.map((hint) => (
                        <li key={hint}>• {hint}</li>
                      ))}
                    </ul>
                  </div>

                  {/* Rebalancing Methodology */}
                  <div className="rounded-xl border border-[#16230F]/10 bg-white p-5 space-y-3">
                    <div className="flex items-center gap-2 text-sm font-semibold text-[#16230F]">
                      <RefreshCw className="w-4 h-4 text-[#166534]" />
                      <span>Rebalancing Structure &amp; Basis</span>
                    </div>
                    <div className="space-y-2 text-xs">
                      <div className="p-2.5 rounded-lg bg-[#F7F7F2]">
                        <span className="text-[#5B6B54] block">Cadence</span>
                        <span className="font-semibold text-[#16230F]">{spec.rebalance_rules.cadence}</span>
                      </div>
                      <div className="p-2.5 rounded-lg bg-[#F7F7F2]">
                        <span className="text-[#5B6B54] block">Trigger Rule</span>
                        <span className="font-semibold text-[#16230F]">{spec.rebalance_rules.trigger}</span>
                      </div>
                      <div className="p-2.5 rounded-lg bg-[#F7F7F2]">
                        <span className="text-[#5B6B54] block">Execution &amp; Tax Basis</span>
                        <span className="font-medium text-[#16230F]">{spec.rebalance_rules.basis}</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5 text-[11px] text-[#166534]">
                      <ShieldCheck className="w-3.5 h-3.5" />
                      <span>Non-discretionary · Requires your 1-tap broker 2FA on every rebalance</span>
                    </div>
                  </div>
                </div>

                {/* Real Historical Backtest from Parquet Harness */}
                {activeWindow && (
                  <div className="rounded-xl border border-[#16230F]/10 bg-white p-5 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="text-sm font-semibold text-[#16230F]">
                          Historical Performance (Bhavcopy &amp; NAV Backtest)
                        </div>
                        <div className="text-[11px] text-[#6B756B]">
                          {activeWindow.start_date} to {activeWindow.end_date} · After Indian delivery frictions
                        </div>
                      </div>
                      <div className="flex items-center gap-1 bg-[#F7F7F2] p-1 rounded-lg">
                        {Object.keys(spec.backtest_windows).map((wk) => (
                          <button
                            key={wk}
                            type="button"
                            onClick={() => setTimeframe(wk)}
                            className={`px-2.5 py-1 rounded text-xs font-semibold cursor-pointer ${
                              timeframe === wk ? "bg-[#192811] text-[#DFF264]" : "text-[#5B6B54]"
                            }`}
                          >
                            {wk}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 tabular-nums">
                      <div className="p-2.5 rounded-lg bg-[#F5FCEB]">
                        <div className="text-[11px] text-[#5B6B54]">Basket CAGR</div>
                        <div className="text-lg font-semibold text-[#16230F]">
                          {activeWindow.cagr_pct?.toFixed(2) ?? "—"}%
                        </div>
                      </div>
                      <div className="p-2.5 rounded-lg bg-[#F7F7F2]">
                        <div className="text-[11px] text-[#5B6B54]">Nifty 50 CAGR</div>
                        <div className="text-lg font-semibold text-[#5B6B54]">
                          {activeWindow.benchmark_cagr_pct?.toFixed(2) ?? "—"}%
                        </div>
                      </div>
                      <div className="p-2.5 rounded-lg bg-[#F7F7F2]">
                        <div className="text-[11px] text-[#5B6B54]">Sharpe Ratio</div>
                        <div className="text-lg font-semibold text-[#16230F]">
                          {activeWindow.sharpe_ratio?.toFixed(2) ?? "—"}
                        </div>
                      </div>
                      <div className="p-2.5 rounded-lg bg-[#F7F7F2]">
                        <div className="text-[11px] text-[#5B6B54]">Max Drawdown</div>
                        <div className="text-lg font-semibold text-[#9B4D1A]">
                          {activeWindow.max_drawdown_pct?.toFixed(2) ?? "—"}%
                        </div>
                      </div>
                    </div>

                    {svgPaths && (
                      <svg viewBox="0 0 540 140" className="w-full h-[140px] overflow-visible">
                        {svgPaths.bench && (
                          <path
                            d={svgPaths.bench}
                            fill="none"
                            stroke="#C58B4B"
                            strokeWidth="1.75"
                            strokeDasharray="4 4"
                          />
                        )}
                        <path
                          d={svgPaths.basket}
                          fill="none"
                          stroke="#192811"
                          strokeWidth="2.4"
                          strokeLinecap="round"
                        />
                      </svg>
                    )}
                  </div>
                )}

                {/* Exact Capital-Specific Pricing + Checkout */}
                <PaymentCheckoutPanel
                  planType={basketId}
                  pricing={spec.pricing}
                  onUnlocked={handleUnlocked}
                />
              </>
            )}
          </>
        ) : null}
      </div>
    </div>
  );
}
