"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, Lock, Play, PlusCircle, UploadCloud } from "lucide-react";
import {
  createThreeBasketDraft,
  fetchThreeBasketBacktest,
  fetchThreeBaskets,
  fetchThreeBasketVersions,
  publishThreeBasketVersion,
  simulateThreeBasketRebalance,
  verifyOpsAdminKey,
} from "@/lib/threeBasketsApi";
import {
  fetchOpsMarketSyncStatus,
  fetchPersonalizationOpsQueue,
  syncOpsMarketData,
  type OpsMarketSyncStatus,
} from "@/lib/personalizationApi";
import type {
  BacktestMetricsResponse,
  RebalanceSimulationResponse,
  ThreeBasketSummary,
  ThreeBasketVersionSummary,
} from "@/types/threeBaskets";

const OPS_KEY_STORAGE = "sikka_ops_admin_key";

export default function OpsBasketsTerminalPage() {
  const [opsKey, setOpsKey] = useState<string>("");
  const [keyInput, setKeyInput] = useState<string>("");
  const [opsAuthorized, setOpsAuthorized] = useState<boolean>(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [checkingAuth, setCheckingAuth] = useState<boolean>(false);

  const [baskets, setBaskets] = useState<ThreeBasketSummary[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>("equity-core");
  const [versions, setVersions] = useState<ThreeBasketVersionSummary[]>([]);
  const [draftWeights, setDraftWeights] = useState<Record<string, number>>({});
  const [rationale, setRationale] = useState("Quarterly institutional rebalance review");
  const [csvText, setCsvText] = useState("");
  const [showCsvImport, setShowCsvImport] = useState(false);

  const [backtest, setBacktest] = useState<BacktestMetricsResponse | null>(null);
  const [rebalanceSim, setRebalanceSim] = useState<RebalanceSimulationResponse | null>(null);
  const [inflowCash, setInflowCash] = useState<string>("10000");

  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [opsQueue, setOpsQueue] = useState<Awaited<ReturnType<typeof fetchPersonalizationOpsQueue>> | null>(null);
  const [marketSyncStatus, setMarketSyncStatus] = useState<OpsMarketSyncStatus | null>(null);
  const [syncingScope, setSyncingScope] = useState<"ALL" | "NSE" | "AMFI" | null>(null);

  const selectedBasket = useMemo(
    () => baskets.find((b) => b.slug === selectedSlug) ?? null,
    [baskets, selectedSlug]
  );

  const loadVersions = useCallback(async (slug: string) => {
    const vers = await fetchThreeBasketVersions(slug);
    setVersions(vers);
    const active = vers.find((v) => v.status === "PUBLISHED") ?? vers[0];
    if (active) {
      const wMap: Record<string, number> = {};
      for (const c of active.constituents) {
        wMap[c.instrument_id] = c.target_weight_bps;
      }
      setDraftWeights(wMap);
    }
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const saved = window.sessionStorage.getItem(OPS_KEY_STORAGE) || "";
    if (saved) {
      setOpsKey(saved);
    }
    verifyOpsAdminKey(saved || undefined)
      .then((ok) => {
        setOpsAuthorized(ok);
        if (!ok && saved) {
          window.sessionStorage.removeItem(OPS_KEY_STORAGE);
          setOpsKey("");
          setAuthError("Unauthorized: stored Ops Admin key was rejected (401/403).");
        }
      })
      .catch(() => setOpsAuthorized(false));
  }, []);

  useEffect(() => {
    if (!opsAuthorized) return;
    fetchThreeBaskets()
      .then((items) => {
        setBaskets(items);
        if (items.length > 0) {
          setSelectedSlug(items[0].slug);
        }
      })
      .catch((err: unknown) => setErrorMsg(err instanceof Error ? err.message : "Failed to load"));
    fetchPersonalizationOpsQueue(opsKey || undefined)
      .then((q) => setOpsQueue(q))
      .catch(() => {});
    fetchOpsMarketSyncStatus(opsKey || undefined)
      .then((s) => setMarketSyncStatus(s))
      .catch(() => {});
  }, [opsAuthorized, opsKey]);

  useEffect(() => {
    if (!opsAuthorized || !selectedSlug) return;
    setBacktest(null);
    setRebalanceSim(null);
    loadVersions(selectedSlug).catch((err: unknown) =>
      setErrorMsg(err instanceof Error ? err.message : "Failed to load versions")
    );
  }, [opsAuthorized, selectedSlug, loadVersions]);

  async function handleOpsLogin(e: React.FormEvent) {
    e.preventDefault();
    setAuthError(null);
    setCheckingAuth(true);
    try {
      const ok = await verifyOpsAdminKey(keyInput.trim());
      if (!ok) {
        setOpsAuthorized(false);
        setAuthError("Unauthorized (401/403): Invalid or unconfigured SIKKA_OPS_ADMIN_KEY.");
        return;
      }
      const trimmed = keyInput.trim();
      window.sessionStorage.setItem(OPS_KEY_STORAGE, trimmed);
      setOpsKey(trimmed);
      setOpsAuthorized(true);
    } catch {
      setAuthError("Failed to verify Ops Admin key against backend.");
    } finally {
      setCheckingAuth(false);
    }
  }

  const totalBps = useMemo(
    () => Object.values(draftWeights).reduce((acc, v) => acc + (Number.isFinite(v) ? v : 0), 0),
    [draftWeights]
  );

  async function handleSaveDraft() {
    if (!selectedBasket) return;
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const constituents = selectedBasket.active_version.constituents.map((c) => ({
        instrument_id: c.instrument_id,
        sleeve: c.sleeve,
        target_weight_bps: draftWeights[c.instrument_id] ?? c.target_weight_bps,
      }));
      const ver = await createThreeBasketDraft(selectedBasket.slug, { rationale, constituents }, opsKey);
      setStatusMsg(`Created DRAFT v${ver.version_number} (${ver.id})`);
      await loadVersions(selectedBasket.slug);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to create draft");
    }
  }

  async function handleImportCsv() {
    if (!selectedBasket || !csvText.trim()) return;
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const ver = await createThreeBasketDraft(selectedBasket.slug, {
        rationale: "Master Sheet CSV import",
        csv_text: csvText,
      }, opsKey);
      setStatusMsg(`Imported DRAFT v${ver.version_number}`);
      setCsvText("");
      setShowCsvImport(false);
      await loadVersions(selectedBasket.slug);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "CSV import failed");
    }
  }

  async function handlePublish(versionId: string) {
    if (!selectedBasket) return;
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const ver = await publishThreeBasketVersion(selectedBasket.slug, versionId, opsKey);
      setStatusMsg(`Published v${ver.version_number} cleanly.`);
      await loadVersions(selectedBasket.slug);
      const refreshed = await fetchThreeBaskets();
      setBaskets(refreshed);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Publish failed");
    }
  }

  async function handleRunBacktestAndDrift() {
    if (!selectedBasket) return;
    setErrorMsg(null);
    try {
      // Create a realistic skewed portfolio (first constituent +7% overweight) to exercise drift & sell-before-buy
      const holdings: Record<string, number> = {};
      selectedBasket.active_version.constituents.forEach((c, idx) => {
        const base = 100000 * (c.target_weight_bps / 10000);
        holdings[c.instrument_id] = idx === 0 ? base * 1.45 : base * 0.85;
      });
      const firstInst = selectedBasket.active_version.constituents[0];
      const [bt, reb] = await Promise.all([
        fetchThreeBasketBacktest(selectedBasket.slug),
        simulateThreeBasketRebalance(selectedBasket.slug, {
          holdings_inr: holdings,
          inflow_cash_inr: Number(inflowCash) || 0,
          suppress_exit_load_below_inr: 1000,
          tax_lots: firstInst
            ? [
                {
                  id: "lot-recent-1",
                  instrument_id: firstInst.instrument_id,
                  purchase_date: "2026-09-01",
                  units: 500,
                  cost_basis_per_unit: firstInst.latest_price * 0.92,
                  remaining_units: 500,
                },
              ]
            : [],
        }),
      ]);
      setBacktest(bt);
      setRebalanceSim(reb);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Simulation failed");
    }
  }

  async function handleSyncMarketNow(scope: "ALL" | "NSE" | "AMFI" = "ALL") {
    if (!opsAuthorized) return;
    setSyncingScope(scope);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await syncOpsMarketData(opsKey || undefined, scope);
      setStatusMsg(
        `Market sync (${res.scope}) ${res.status}: ${res.instruments_updated}/${res.instruments_total} instruments updated (${res.bars_written} bars in ${res.duration_ms}ms).`
      );
      const fresh = await fetchOpsMarketSyncStatus(opsKey || undefined).catch(() => null);
      if (fresh) setMarketSyncStatus(fresh);
      const refreshed = await fetchThreeBaskets().catch(() => null);
      if (refreshed) setBaskets(refreshed);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Market sync failed");
    } finally {
      setSyncingScope(null);
    }
  }

  if (!opsAuthorized) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#F7F7F2] px-6 text-[#182418]">
        <div className="w-full max-w-md rounded-2xl border border-[#192811]/15 bg-[#FFFFFF] p-8 shadow-sm">
          <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#182418] text-[#DFF264]">
            <Lock className="h-5 w-5" />
          </div>
          <h1 className="mt-4 text-xl font-semibold">Ops Admin Access Required</h1>
          <p className="mt-1 text-xs text-[#4E5C48]">
            Enter your <code className="font-mono">SIKKA_OPS_ADMIN_KEY</code> to access draft creation, Master Sheet imports, and version publishing. Stored in <code className="font-mono">sessionStorage</code> only.
          </p>
          {authError && (
            <div className="mt-4 rounded-xl border border-red-300 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800">
              {authError}
            </div>
          )}
          <form onSubmit={handleOpsLogin} className="mt-5 space-y-4">
            <input
              type="password"
              required
              value={keyInput}
              onChange={(e) => setKeyInput(e.target.value)}
              placeholder="X-Sikka-Ops-Key"
              className="w-full rounded-xl border border-[#192811]/20 px-3.5 py-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={checkingAuth}
              className="w-full rounded-full bg-[#182418] py-2.5 text-xs font-semibold text-[#F5FCEB] transition active:scale-[0.98] disabled:opacity-50"
            >
              {checkingAuth ? "Verifying..." : "Unlock Ops Terminal"}
            </button>
          </form>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#FFFFFF] text-[#182418]">
      <header className="border-b border-[#182418]/10 bg-[#F5FCEB]">
        <div className="mx-auto max-w-6xl px-6 py-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.14em] text-[#6B756B]">
                <span>Sikka Ops Terminal</span>
                <span aria-hidden="true">·</span>
                <Link href="/baskets" className="hover:text-[#182418]">
                  Public Baskets
                </Link>
              </div>
              <h1 className="mt-1.5 text-2xl font-semibold tracking-tight text-[#182418]">
                Basket Recipes &amp; Rebalance Lab
              </h1>
            </div>
            <nav className="flex flex-wrap items-center gap-2 text-xs font-medium">
              <a
                href="/ops"
                className="rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3.5 py-1.5 text-[#182418] transition hover:border-[#182418]/40"
              >
                Ops Console
              </a>
              <Link
                href="/ops/baskets"
                className="rounded-full bg-[#182418] px-3.5 py-1.5 text-[#DFF264]"
              >
                Baskets Lab
              </Link>
              <Link
                href="/ops/compliance"
                className="rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3.5 py-1.5 text-[#182418] transition hover:border-[#182418]/40"
              >
                Compliance Vault
              </Link>
              <Link
                href="/disclosures"
                className="rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3.5 py-1.5 text-[#182418] transition hover:border-[#182418]/40"
              >
                Disclosures
              </Link>
            </nav>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-6xl space-y-8 px-6 py-8">
        {/* Basket selector */}
        <div className="flex flex-wrap gap-2">
          {baskets.map((b) => (
            <button
              key={b.slug}
              type="button"
              onClick={() => setSelectedSlug(b.slug)}
              className={`rounded-full px-4 py-2 text-xs font-medium transition active:scale-[0.98] ${
                selectedSlug === b.slug
                  ? "bg-[#182418] text-[#F5FCEB]"
                  : "border border-[#192811]/15 bg-[#F7F7F2] text-[#4E5C48] hover:text-[#182418]"
              }`}
            >
              {b.name} ({b.regulatory_mode})
            </button>
          ))}
        </div>

        {statusMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-[#0D9468]/30 bg-[#ECFDF5] px-4 py-3 text-xs font-medium text-[#065F46]">
            <CheckCircle2 className="h-4 w-4" />
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-xs font-medium text-red-800">
            <AlertTriangle className="h-4 w-4" />
            {errorMsg}
          </div>
        )}

        {selectedBasket && (
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Draft Editor */}
            <section className="rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold">Draft Weight Editor</h2>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold tabular-nums ${
                    totalBps === 10000
                      ? "bg-[#ECFDF5] text-[#065F46]"
                      : "bg-red-100 text-red-800"
                  }`}
                >
                  Sum: {(totalBps / 100).toFixed(2)}% ({totalBps} / 10000 bps)
                </span>
              </div>

              <div className="mt-4 space-y-2.5">
                {selectedBasket.active_version.constituents.map((c) => (
                  <div key={c.instrument_id} className="flex items-center justify-between gap-3 text-xs">
                    <div>
                      <span className="font-medium text-[#182418]">{c.symbol}</span>
                      <span className="ml-2 text-[#6B756B]">{c.sleeve}</span>
                    </div>
                    <input
                      type="number"
                      min={1}
                      max={10000}
                      step={50}
                      value={draftWeights[c.instrument_id] ?? c.target_weight_bps}
                      onChange={(e) =>
                        setDraftWeights((prev) => ({
                          ...prev,
                          [c.instrument_id]: Number(e.target.value),
                        }))
                      }
                      className="w-24 rounded-lg border border-[#192811]/20 px-2.5 py-1 text-right font-medium tabular-nums"
                    />
                  </div>
                ))}
              </div>

              <div className="mt-4">
                <input
                  type="text"
                  value={rationale}
                  onChange={(e) => setRationale(e.target.value)}
                  placeholder="Version rationale..."
                  className="w-full rounded-lg border border-[#192811]/20 px-3 py-2 text-xs"
                />
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={totalBps !== 10000}
                  onClick={handleSaveDraft}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#F5FCEB] transition active:scale-[0.98] disabled:opacity-40"
                >
                  <PlusCircle className="h-3.5 w-3.5" />
                  Save New DRAFT
                </button>
                <button
                  type="button"
                  onClick={() => setShowCsvImport((v) => !v)}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#192811]/20 px-4 py-2 text-xs font-medium text-[#182418] transition active:scale-[0.98]"
                >
                  <UploadCloud className="h-3.5 w-3.5" />
                  Import Master Sheet CSV
                </button>
              </div>

              {showCsvImport && (
                <div className="mt-4 space-y-2 rounded-xl bg-[#F7F7F2] p-3">
                  <div className="text-[11px] text-[#4E5C48]">
                    Paste CSV with headers: <code>isin,sleeve,target_weight_bps</code>
                  </div>
                  <textarea
                    rows={4}
                    value={csvText}
                    onChange={(e) => setCsvText(e.target.value)}
                    className="w-full rounded-lg border border-[#192811]/20 bg-[#FFFFFF] p-2 font-mono text-[11px]"
                    placeholder={"isin,sleeve,target_weight_bps\n..."}
                  />
                  <button
                    type="button"
                    onClick={handleImportCsv}
                    className="rounded-full bg-[#182418] px-3 py-1.5 text-xs font-medium text-[#F5FCEB]"
                  >
                    Validate &amp; Import as DRAFT
                  </button>
                </div>
              )}
            </section>

            {/* Version History */}
            <section className="rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold">Version History (Immutable Recipes)</h2>
              <div className="mt-4 space-y-3">
                {versions.map((v) => (
                  <div
                    key={v.id}
                    className="flex items-center justify-between rounded-xl border border-[#192811]/10 bg-[#F7F7F2]/70 p-3.5 text-xs"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-[#182418]">v{v.version_number}</span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            v.status === "PUBLISHED"
                              ? "bg-[#ECFDF5] text-[#065F46]"
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {v.status}
                        </span>
                      </div>
                      <div className="mt-1 text-[#4E5C48]">{v.rationale}</div>
                      <div className="mt-0.5 text-[11px] text-[#6B756B]">
                        Effective: {v.effective_from}
                      </div>
                    </div>
                    {v.status === "DRAFT" && (
                      <button
                        type="button"
                        onClick={() => handlePublish(v.id)}
                        className="rounded-full bg-[#0D9468] px-3.5 py-1.5 text-xs font-medium text-[#FFFFFF] transition active:scale-[0.98]"
                      >
                        Publish Version
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </section>
          </div>
        )}

        {/* Backtest & Drift Rebalance Simulator */}
        <section className="rounded-2xl border border-[#192811]/12 bg-[#F7F7F2] p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-semibold">Backtester &amp; Drift Rebalance Simulator</h2>
              <p className="text-xs text-[#4E5C48]">
                Simulates an overweight portfolio with cash-inflow-first allocation, FIFO exit-load/tax guard, and sell-before-buy legs.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <label className="text-xs text-[#4E5C48]">
                SIP Inflow (₹):
                <input
                  type="number"
                  value={inflowCash}
                  onChange={(e) => setInflowCash(e.target.value)}
                  className="ml-2 w-28 rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-2.5 py-1 text-xs tabular-nums"
                />
              </label>
              <button
                type="button"
                onClick={handleRunBacktestAndDrift}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#F5FCEB] transition active:scale-[0.98]"
              >
                <Play className="h-3.5 w-3.5" />
                Run Simulator
              </button>
            </div>
          </div>

          {backtest && (
            <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
              <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                <div className="text-[#6B756B]">CAGR (TRI)</div>
                <div className="mt-0.5 font-semibold tabular-nums">{backtest.cagr_pct}%</div>
              </div>
              <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                <div className="text-[#6B756B]">Max DD</div>
                <div className="mt-0.5 font-semibold tabular-nums">{backtest.max_drawdown_pct}%</div>
              </div>
              <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                <div className="text-[#6B756B]">Sharpe</div>
                <div className="mt-0.5 font-semibold tabular-nums">{backtest.sharpe_ratio}</div>
              </div>
              <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                <div className="text-[#6B756B]">Sortino</div>
                <div className="mt-0.5 font-semibold tabular-nums">{backtest.sortino_ratio}</div>
              </div>
              <div className="rounded-xl bg-[#FFFFFF] p-3 text-xs">
                <div className="text-[#6B756B]">Max Drift</div>
                <div className="mt-0.5 font-semibold tabular-nums">
                  {rebalanceSim ? `${(rebalanceSim.max_drift_bps / 100).toFixed(2)}%` : "—"}
                </div>
              </div>
            </div>
          )}

          {rebalanceSim && (
            <div className="mt-5 space-y-4">
              {rebalanceSim.tax_warnings.length > 0 && (
                <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
                  <div className="font-semibold">Exit-Load &amp; Tax Guard Warnings:</div>
                  <ul className="mt-1 list-disc pl-4">
                    {rebalanceSim.tax_warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="overflow-x-auto rounded-xl border border-[#192811]/10 bg-[#FFFFFF] p-4">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#192811]/10 text-[#6B756B]">
                      <th className="py-2 pr-3">Seq</th>
                      <th className="py-2 pr-3">Symbol</th>
                      <th className="py-2 pr-3">Side</th>
                      <th className="py-2 pr-3 text-right">Qty / Amt</th>
                      <th className="py-2 pr-3 text-right">Est. Value</th>
                      <th className="py-2">Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#192811]/8">
                    {rebalanceSim.legs.map((leg) => (
                      <tr key={`${leg.sequence_order}-${leg.instrument_id}`}>
                        <td className="py-2 pr-3 tabular-nums">{leg.sequence_order + 1}</td>
                        <td className="py-2 pr-3 font-medium">{leg.symbol}</td>
                        <td className="py-2 pr-3">
                          <span
                            className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                              leg.side === "BUY"
                                ? "bg-[#ECFDF5] text-[#065F46]"
                                : "bg-amber-100 text-amber-800"
                            }`}
                          >
                            {leg.side}
                          </span>
                        </td>
                        <td className="py-2 pr-3 text-right tabular-nums">{leg.quantity_or_amount}</td>
                        <td className="py-2 pr-3 text-right tabular-nums">
                          ₹{Math.round(leg.estimated_value_inr).toLocaleString("en-IN")}
                        </td>
                        <td className="py-2 text-[#4E5C48]">{leg.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>

        {/* Client Personalization & Staged Unlocks Queue */}
        {opsQueue && (
          <section className="rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <h2 className="text-base font-semibold">Client Personalization &amp; Staged Unlocks</h2>
            <p className="mt-0.5 text-xs text-[#4E5C48]">
              SEBI IPS snapshots, suitability overrides, and upcoming 365-day staged transition unlocks.
            </p>
            <div className="mt-4 grid gap-4 sm:grid-cols-4 text-xs">
              <div className="rounded-xl bg-[#F7F7F2] p-3">
                <div className="text-[#6B756B]">IPS Snapshots</div>
                <div className="mt-0.5 text-lg font-semibold tabular-nums">{opsQueue.ips_snapshots.length}</div>
              </div>
              <div className="rounded-xl bg-[#F7F7F2] p-3">
                <div className="text-[#6B756B]">Target Allocations</div>
                <div className="mt-0.5 text-lg font-semibold tabular-nums">{opsQueue.suitability_overrides.length}</div>
              </div>
              <div className="rounded-xl bg-[#F7F7F2] p-3">
                <div className="text-[#6B756B]">Upcoming Staged Unlocks</div>
                <div className="mt-0.5 text-lg font-semibold tabular-nums">{opsQueue.upcoming_staged_unlocks.length}</div>
              </div>
              <div className="rounded-xl bg-[#F7F7F2] p-3">
                <div className="text-[#6B756B]">Webhook Events</div>
                <div className="mt-0.5 text-lg font-semibold tabular-nums">{opsQueue.webhook_events?.length ?? 0}</div>
              </div>
            </div>
          </section>
        )}

        {/* Daily Market Data Scheduler & Activity Log */}
        <section className="space-y-5 rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-semibold">Daily Market Data Scheduler &amp; Sync Activity</h2>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${
                    marketSyncStatus?.scheduler.running
                      ? "bg-[#ECFDF5] text-[#065F46]"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {marketSyncStatus?.scheduler.running ? "IST Scheduler Active" : "Scheduler Standby"}
                </span>
              </div>
              <p className="mt-0.5 text-xs text-[#4E5C48]">
                Automated daily post-market refresh for NSE Stocks/ETFs/REITs/InvITs (18:30 IST) and AMFI Mutual Fund NAVs (23:15 IST).
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={syncingScope !== null}
                onClick={() => handleSyncMarketNow("ALL")}
                className="rounded-full bg-[#182418] px-4 py-2 text-xs font-semibold text-[#DFF264] transition active:scale-[0.98] disabled:opacity-50"
              >
                {syncingScope === "ALL" ? "Syncing All..." : "Sync All (Stocks + MF)"}
              </button>
              <button
                type="button"
                disabled={syncingScope !== null}
                onClick={() => handleSyncMarketNow("NSE")}
                className="rounded-full border border-[#182418]/20 bg-[#F5FCEB] px-3.5 py-2 text-xs font-semibold text-[#182418] transition active:scale-[0.98] disabled:opacity-50"
              >
                {syncingScope === "NSE" ? "Syncing NSE..." : "Sync NSE Stocks/ETFs"}
              </button>
              <button
                type="button"
                disabled={syncingScope !== null}
                onClick={() => handleSyncMarketNow("AMFI")}
                className="rounded-full border border-[#182418]/20 bg-[#F5FCEB] px-3.5 py-2 text-xs font-semibold text-[#182418] transition active:scale-[0.98] disabled:opacity-50"
              >
                {syncingScope === "AMFI" ? "Syncing AMFI..." : "Sync AMFI MFs"}
              </button>
            </div>
          </div>

          {marketSyncStatus && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
                {marketSyncStatus.scheduler.jobs.map((job) => (
                  <div key={job.id} className="rounded-xl border border-[#182418]/10 bg-[#F5FCEB]/60 p-3.5">
                    <div className="font-semibold text-[#182418]">{job.schedule_ist}</div>
                    <div className="mt-0.5 text-[11px] text-[#4E5C48]">{job.name}</div>
                    <div className="mt-1.5 font-mono text-[10px] text-[#6B756B]">
                      Next: {job.next_run_at ? new Date(job.next_run_at).toLocaleString("en-IN") : "On startup"}
                    </div>
                  </div>
                ))}
                {(["DEMAT_EXCHANGE", "RTA_MF"] as const).map((rail) => {
                  const info = marketSyncStatus.freshness.rails[rail];
                  if (!info) return null;
                  return (
                    <div key={rail} className="rounded-xl border border-[#182418]/10 bg-[#F7F7F2] p-3.5">
                      <div className="text-[11px] font-semibold text-[#6B756B]">
                        {rail === "DEMAT_EXCHANGE" ? "NSE Stocks / ETFs / REITs" : "AMFI Mutual Funds"}
                      </div>
                      <div className="mt-1 text-lg font-semibold tabular-nums text-[#182418]">
                        {info.live_synced} / {info.total} <span className="text-xs font-normal text-[#4E5C48]">live</span>
                      </div>
                      <div className="mt-0.5 text-[11px] text-[#6B756B]">
                        Latest: {info.latest_date || "—"} · Stale: {info.stale}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="overflow-x-auto rounded-xl border border-[#192811]/10">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#F7F7F2] text-[#6B756B]">
                    <tr>
                      <th className="px-3 py-2">Run Time</th>
                      <th className="px-3 py-2">Trigger</th>
                      <th className="px-3 py-2">Scope</th>
                      <th className="px-3 py-2">Status</th>
                      <th className="px-3 py-2 text-right">Updated</th>
                      <th className="px-3 py-2">Sources</th>
                      <th className="px-3 py-2 text-right">Duration</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#192811]/8">
                    {marketSyncStatus.recent_runs.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="px-3 py-4 text-center text-[#6B756B]">
                          No sync runs recorded yet. Trigger a manual sync above or wait for the next IST cron run.
                        </td>
                      </tr>
                    ) : (
                      marketSyncStatus.recent_runs.slice(0, 10).map((run) => (
                        <tr key={run.id}>
                          <td className="px-3 py-2 font-mono text-[11px] text-[#4E5C48]">
                            {run.started_at ? new Date(run.started_at).toLocaleString("en-IN") : "—"}
                          </td>
                          <td className="px-3 py-2 font-medium">{run.trigger_type}</td>
                          <td className="px-3 py-2">{run.scope}</td>
                          <td className="px-3 py-2">
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                                run.status === "SUCCESS"
                                  ? "bg-[#ECFDF5] text-[#065F46]"
                                  : run.status === "PARTIAL"
                                    ? "bg-amber-100 text-amber-800"
                                    : "bg-red-100 text-red-800"
                              }`}
                            >
                              {run.status}
                            </span>
                          </td>
                          <td className="px-3 py-2 text-right tabular-nums">
                            {run.instruments_updated}/{run.instruments_total}
                          </td>
                          <td className="px-3 py-2 font-mono text-[11px] text-[#4E5C48]">
                            {Object.entries(run.source_breakdown || {})
                              .map(([k, v]) => `${k}:${v}`)
                              .join(", ") || "—"}
                          </td>
                          <td className="px-3 py-2 text-right tabular-nums text-[#6B756B]">
                            {run.duration_ms}ms
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </section>
      </div>
    </main>
  );
}
