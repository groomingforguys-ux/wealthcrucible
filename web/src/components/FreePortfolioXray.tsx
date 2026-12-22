"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { DonutChart, BarChart } from "@/components/ui/TremorCharts";
import { AnimatedNumber, RevealSection } from "@/components/ui/MotionPrimitives";
import { GoogleInviteButton } from "@/components/GoogleInviteButton";
import {
  HoldingsDataGrid,
  type HoldingPlanType,
  type HoldingRow,
} from "@/components/xray/HoldingsDataGrid";
import { MFD_ARN, MFD_ROLE_LABEL } from "@/lib/mfdConfig";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(
  /\/+$/,
  ""
);

interface ParsedLot {
  isin?: string;
  symbol?: string;
  name?: string;
  asset_class?: string;
  plan_type?: string;
  folio_or_dp?: string;
  market_value_inr?: number;
  current_value?: number;
  units?: number;
}

interface ConcentrationAlert {
  isin: string;
  name: string;
  weight_pct: number;
  reason: string;
}

interface XrayMetrics {
  total_value_inr: number;
  regular_mf_value_inr: number;
  annual_commission_drag_inr: number;
  five_year_compounded_drag_inr: number;
  concentration_alerts: ConcentrationAlert[];
  overlap_alerts: string[];
  duplicate_folio_alerts?: string[];
  asset_class_skew_pct: Record<string, number>;
}

interface CasXrayResponse {
  lot_count: number;
  lots: ParsedLot[];
  xray: XrayMetrics;
}

function formatInr(amount: number): string {
  if (!Number.isFinite(amount) || amount <= 0) return "₹0";
  if (amount >= 10000000) {
    return `₹${(amount / 10000000).toFixed(2)} Cr`;
  }
  if (amount >= 100000) {
    return `₹${(amount / 100000).toFixed(2)} L`;
  }
  return `₹${Math.round(amount).toLocaleString("en-IN")}`;
}

export function FreePortfolioXray({
  mode = "ria",
}: {
  mode?: "ria" | "mfd";
} = {}) {
  const isMfd = mode === "mfd";
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [password, setPassword] = useState<string>("");
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [dragging, setDragging] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CasXrayResponse | null>(null);
  const [showGuide, setShowGuide] = useState<boolean>(false);
  const [showHoldings, setShowHoldings] = useState<boolean>(false);

  const handleSelectFile = (selected: File | null) => {
    setError(null);
    if (!selected) return;
    if (!selected.name.toLowerCase().endsWith(".pdf")) {
      setError("Please upload a PDF Consolidated Account Statement (CAMS, KFintech, NSDL, or CDSL).");
      return;
    }
    if (selected.size > 15 * 1024 * 1024) {
      setError("PDF file is too large (max 15 MB).");
      return;
    }
    setFile(selected);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files?.[0] ?? null;
    handleSelectFile(dropped);
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Choose your CAS PDF first.");
      return;
    }
    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("password", password);

      const res = await fetch(
        `${API_BASE}/api/v1/personalization/xray/upload-cas`,
        {
          method: "POST",
          body: formData,
        }
      );

      if (!res.ok) {
        let message = "Could not read this CAS PDF. Check the password and try again.";
        try {
          const payload = (await res.json()) as { detail?: string };
          if (payload?.detail) message = payload.detail;
        } catch {
          // keep default message
        }
        throw new Error(message);
      }

      const data = (await res.json()) as CasXrayResponse;
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to analyze statement right now. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResult(null);
    setFile(null);
    setPassword("");
    setError(null);
    setShowHoldings(false);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  if (result) {
    const { xray, lot_count, lots } = result;
    const assetEntries = Object.entries(xray.asset_class_skew_pct || {})
      .filter(([, pct]) => pct > 0)
      .sort((a, b) => b[1] - a[1]);

    const regularPct =
      xray.total_value_inr > 0
        ? Math.round((xray.regular_mf_value_inr / xray.total_value_inr) * 100)
        : 0;

    const regularLotsCount = lots.filter(
      (l) => l.plan_type?.toUpperCase() === "REGULAR"
    ).length;

    const getLotValue = (l: ParsedLot) =>
      Number.isFinite(l.current_value)
        ? Number(l.current_value)
        : Number.isFinite(l.market_value_inr)
          ? Number(l.market_value_inr)
          : 0;

    const activeSchemeCount = new Set(
      lots
        .filter((l) => getLotValue(l) > 0)
        .map((l) => (l.name || l.isin || "").trim().toLowerCase())
        .filter(Boolean)
    ).size;

    const duplicateFolioAlerts = xray.duplicate_folio_alerts || [];
    const mfdOverlapAlerts = (xray.overlap_alerts || []).filter(
      (msg) => !msg.toLowerCase().includes("embedded distributor trail")
    );
    const displayedOverlapAlerts = isMfd ? mfdOverlapAlerts : xray.overlap_alerts;

    const equityPct = Math.round(xray.asset_class_skew_pct?.EQUITY || 0);
    const stabilityPct = Math.round(
      (xray.asset_class_skew_pct?.DEBT || 0) +
        (xray.asset_class_skew_pct?.HYBRID || 0) +
        (xray.asset_class_skew_pct?.GOLD || 0)
    );

    const donutData = assetEntries.map(([label, pct]) => ({
      name: label.replace(/_/g, " "),
      value: pct,
      amountInr:
        xray.total_value_inr > 0
          ? Math.round((xray.total_value_inr * pct) / 100)
          : undefined,
    }));

    const feeBars = [
      {
        label: "1-year distributor commission drag",
        regularValue: xray.annual_commission_drag_inr,
        directValue: 0,
        sublabel: "Annual TER difference",
      },
      {
        label: "5-year compounded fee impact",
        regularValue: xray.five_year_compounded_drag_inr,
        directValue: 0,
        sublabel: "Projected over 5 years",
      },
    ];

    const checkItems: string[] = [];
    if (isMfd) {
      checkItems.push(
        `Your statement holds ${activeSchemeCount} active ${activeSchemeCount === 1 ? "scheme" : "schemes"} across ${lot_count} ${lot_count === 1 ? "folio entry" : "folio entries"}.`
      );
      if (duplicateFolioAlerts.length > 0) {
        checkItems.push(
          `${duplicateFolioAlerts.length} ${duplicateFolioAlerts.length === 1 ? "scheme appears" : "schemes appear"} across multiple active folios, which can complicate tracking.`
        );
      }
      if (equityPct >= 90) {
        checkItems.push(
          `Equity exposure is ${equityPct}% with ${stabilityPct}% in debt/hybrid stability cushions. Compare this mix against your time horizon in the 7-question risk profile.`
        );
      } else {
        checkItems.push(
          `Current asset-class split is ${equityPct}% Equity and ${stabilityPct}% stability cushion (Debt, Hybrid, or Gold).`
        );
      }
      checkItems.push(
        "Review exit-load periods and tax implications on your AMC / RTA statement before initiating any change."
      );
    } else {
      if (xray.regular_mf_value_inr > 0) {
        checkItems.push(
          `${formatInr(xray.regular_mf_value_inr)} (${regularLotsCount > 0 ? `${regularLotsCount} ${regularLotsCount === 1 ? "scheme" : "schemes"}` : `${regularPct}%`}) is held in Regular plans with ongoing distributor trail fees.`
        );
      } else {
        checkItems.push(
          "All parsed mutual fund holdings in this statement are in Direct plans with zero distributor trail fees."
        );
      }
      if (xray.overlap_alerts.length > 0 || xray.concentration_alerts.length > 0) {
        checkItems.push(
          `${xray.overlap_alerts.length + xray.concentration_alerts.length} overlap or concentration ${xray.overlap_alerts.length + xray.concentration_alerts.length === 1 ? "observation" : "observations"} flagged below from your CAS holdings.`
        );
      } else {
        checkItems.push(
          "No scheme overlap or single-stock concentration flags were triggered in this CAS statement."
        );
      }
      checkItems.push(
        "Verify exit-load windows and long-term capital gains status on your AMC / RTA statement before making any personal changes."
      );
    }

    return (
      <RevealSection className="space-y-5">
        {/* Top Result Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#182418]/10 pb-4">
          <div>
            <p className="text-xs font-medium text-[#4E5C48]">
              Factual Portfolio X-Ray ({lot_count} {lot_count === 1 ? "holding" : "holdings"} parsed from your CAS)
            </p>
            <p className="mt-1 font-display text-2xl font-semibold text-[#182418] tabular-nums sm:text-3xl">
              <AnimatedNumber value={xray.total_value_inr} format={formatInr} />
            </p>
          </div>
          <button
            type="button"
            onClick={handleReset}
            className="rounded-full border border-[#182418]/15 px-3.5 py-1.5 text-xs font-medium text-[#182418] hover:bg-[#F7F7F2] active:scale-[0.98] transition-all cursor-pointer"
          >
            Scan Another PDF
          </button>
        </div>

        {/* Key Factual KPI Cards */}
        {isMfd ? (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4">
              <p className="text-xs text-[#4E5C48]">Total Portfolio Value</p>
              <p className="mt-1 font-display text-xl font-semibold text-[#182418] tabular-nums">
                <AnimatedNumber value={xray.total_value_inr} format={formatInr} />
              </p>
              <p className="mt-0.5 text-[11px] text-[#6B756B]">
                As per your uploaded CAS
              </p>
            </div>

            <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4">
              <p className="text-xs text-[#4E5C48]">Active Schemes &amp; Folios</p>
              <p className="mt-1 font-display text-xl font-semibold text-[#182418] tabular-nums">
                {activeSchemeCount}{" "}
                <span className="text-xs font-normal text-[#6B756B]">
                  {activeSchemeCount === 1 ? "scheme" : "schemes"}
                </span>
              </p>
              <p className="mt-0.5 text-[11px] text-[#6B756B] tabular-nums">
                {duplicateFolioAlerts.length > 0
                  ? `${duplicateFolioAlerts.length} duplicate folio ${duplicateFolioAlerts.length === 1 ? "alert" : "alerts"}`
                  : "No duplicate folios detected"}
              </p>
            </div>

            <div className="rounded-2xl border border-[#182418]/15 bg-[#182418] p-4 text-white">
              <p className="text-xs text-[#D4DAD2]">Asset-Class Skew</p>
              <p className="mt-1 font-display text-xl font-semibold text-[#DFF264] tabular-nums">
                {equityPct}% Equity
              </p>
              <p className="mt-0.5 text-[11px] text-[#9AA69A] tabular-nums">
                {stabilityPct}% debt / hybrid / gold cushion
              </p>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4">
              <p className="text-xs text-[#4E5C48]">Regular Plan Exposure</p>
              <p className="mt-1 font-display text-xl font-semibold text-[#182418] tabular-nums">
                <AnimatedNumber value={xray.regular_mf_value_inr} format={formatInr} />
              </p>
              <p className="mt-0.5 text-[11px] text-[#6B756B] tabular-nums">
                {regularPct}% of parsed value
              </p>
            </div>

            <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4">
              <p className="text-xs text-[#4E5C48]">Est. Annual Fee Gap</p>
              <p className="mt-1 font-display text-xl font-semibold text-[#C68B4B] tabular-nums">
                <AnimatedNumber value={xray.annual_commission_drag_inr} format={formatInr} />
                <span className="text-xs font-normal text-[#6B756B]"> / yr</span>
              </p>
              <p className="mt-0.5 text-[11px] text-[#6B756B]">
                Regular plan trail vs. 0.00% Direct
              </p>
            </div>

            <div className="rounded-2xl border border-[#182418]/15 bg-[#182418] p-4 text-white">
              <p className="text-xs text-[#D4DAD2]">5-Year Compounded Drag</p>
              <p className="mt-1 font-display text-xl font-semibold text-[#DFF264] tabular-nums">
                <AnimatedNumber value={xray.five_year_compounded_drag_inr} format={formatInr} />
              </p>
              <p className="mt-0.5 text-[11px] text-[#9AA69A]">
                As per your CAS expense ratios
              </p>
            </div>
          </div>
        )}

        {/* Actual CAS Asset Split Donut (+ Fee Clarity Bar Chart in RIA mode) */}
        <div className={`grid grid-cols-1 gap-4 ${isMfd ? "" : "lg:grid-cols-2"}`}>
          {donutData.length > 0 && (
            <div className="rounded-2xl border border-[#182418]/10 bg-white p-5 space-y-3">
              <div>
                <h3 className="text-xs font-semibold text-[#182418]">
                  Actual Portfolio Asset Split
                </h3>
                <p className="text-[11px] text-[#6B756B]">
                  Breakdown of holdings found in your uploaded CAS
                </p>
              </div>
              <DonutChart
                data={donutData}
                centerLabel="Total CAS"
                centerValue={formatInr(xray.total_value_inr)}
                amountFormatter={formatInr}
                sourceLabel="Source: As per your CAS statement"
              />
            </div>
          )}

          {!isMfd && (
            <div className="rounded-2xl border border-[#182418]/10 bg-white p-5 space-y-3">
              <div>
                <h3 className="text-xs font-semibold text-[#182418]">
                  Fee Clarity: Regular vs. Direct
                </h3>
                <p className="text-[11px] text-[#6B756B]">
                  Distributor commission deducted in Regular plans vs. 0.00% Direct
                </p>
              </div>
              <BarChart
                data={feeBars}
                valueFormatter={formatInr}
                sourceLabel="Source: Estimated from Regular-plan holdings in your CAS"
              />
            </div>
          )}
        </div>

        {/* Factual Overlap & Concentration Observations */}
        {(displayedOverlapAlerts.length > 0 ||
          xray.concentration_alerts.length > 0) && (
          <div className="space-y-2.5 rounded-2xl border border-[#182418]/10 bg-[#F5FCEB] p-4 sm:p-5">
            <p className="text-xs font-semibold text-[#182418]">
              Overlap, Duplicate Folio &amp; Concentration Observations (As per your CAS)
            </p>
            <ul className="space-y-2 text-xs leading-relaxed text-[#4E5C48]">
              {displayedOverlapAlerts.map((alert, i) => (
                <li key={`ov-${i}`} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#182418]" />
                  <span>{alert}</span>
                </li>
              ))}
              {xray.concentration_alerts.map((alert, i) => (
                <li key={`conc-${i}`} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#C68B4B]" />
                  <span>
                    <strong className="font-medium text-[#182418]">
                      {alert.name}
                    </strong>{" "}
                    ({alert.weight_pct.toFixed(1)}%): {alert.reason}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Calm What to Check Next Summary */}
        <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4 sm:p-5 space-y-2.5">
          <p className="text-xs font-semibold text-[#182418]">
            What to check next
          </p>
          <ul className="space-y-1.5 text-xs leading-relaxed text-[#4E5C48]">
            {checkItems.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#4E5C48]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Expandable Parsed Holdings Grid */}
        {lots.length > 0 && (
          <div className="space-y-3">
            <button
              type="button"
              onClick={() => setShowHoldings((prev) => !prev)}
              className="text-xs font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48] cursor-pointer"
            >
              {showHoldings
                ? "Hide parsed holdings"
                : `View all ${lots.length} parsed holdings`}
            </button>
            {showHoldings && (() => {
              const regularTotalInr = lots.reduce(
                (sum, l) =>
                  l.plan_type?.toUpperCase() === "REGULAR"
                    ? sum + getLotValue(l)
                    : sum,
                0
              );
              const concIsins = new Set(
                xray.concentration_alerts.map((a) => a.isin).filter(Boolean)
              );
              const gridRows: HoldingRow[] = lots.map((lot, idx) => {
                const value = getLotValue(lot);
                const rawPlan = (lot.plan_type || "").toUpperCase();
                const planType: HoldingPlanType =
                  rawPlan === "REGULAR"
                    ? "REGULAR"
                    : rawPlan === "DIRECT"
                      ? "DIRECT"
                      : "OTHER";
                const weightPct =
                  xray.total_value_inr > 0 ? (value / xray.total_value_inr) * 100 : 0;
                const estAnnualDragInr =
                  !isMfd && planType === "REGULAR" && regularTotalInr > 0
                    ? (value / regularTotalInr) * xray.annual_commission_drag_inr
                    : 0;
                const flags: string[] = [];
                if (lot.isin && concIsins.has(lot.isin)) {
                  flags.push("Concentration");
                }
                if (lot.folio_or_dp) {
                  flags.push(`Folio ${lot.folio_or_dp}`);
                }
                return {
                  id: `${lot.isin || lot.name || "lot"}-${idx}`,
                  name: lot.name || lot.symbol || lot.isin || "Holding",
                  isin: lot.isin,
                  assetClass: lot.asset_class || "Other",
                  planType,
                  marketValueInr: value,
                  weightPct,
                  units: lot.units,
                  estAnnualDragInr,
                  flags: flags.length > 0 ? flags : undefined,
                };
              });

              return (
                <HoldingsDataGrid
                  rows={gridRows}
                  totalPortfolioInr={xray.total_value_inr}
                  title="Parsed CAS holdings"
                  sourceNote="As per your uploaded CAS"
                  hideTrailFee={isMfd}
                />
              );
            })()}
          </div>
        )}

        {/* Post-X-Ray Tiered Educational Walkthrough / Early-Access Card */}
        {(() => {
          const isPriority =
            xray.regular_mf_value_inr >= 1_000_000 ||
            xray.total_value_inr >= 1_500_000;
          const xraySummary = {
            totalInr: xray.total_value_inr,
            regularMfInr: xray.regular_mf_value_inr,
            annualDragInr: isMfd ? 0 : xray.annual_commission_drag_inr,
          };

          if (isMfd) {
            return (
              <div className="rounded-3xl bg-[#182418] p-5 sm:p-6 text-white space-y-4">
                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-[#DFF264]">
                    Portfolio walkthrough · ₹0 client advisory fee
                  </p>
                  <p className="text-sm sm:text-base font-semibold text-white">
                    Your parsed CAS totals {formatInr(xray.total_value_inr)} across{" "}
                    {activeSchemeCount} active {activeSchemeCount === 1 ? "scheme" : "schemes"}.
                  </p>
                  <p className="text-xs leading-relaxed text-[#D4DAD2] max-w-[65ch]">
                    Request a 1-on-1 walkthrough of your scheme overlap,
                    duplicate folios, and asset-class skew. Mutual fund
                    distribution is offered in Regular Growth plans with ₹0
                    client advisory fee ({MFD_ROLE_LABEL}, {MFD_ARN}).
                  </p>
                </div>

                <div className="flex flex-col sm:flex-row sm:items-center gap-3 pt-1">
                  <GoogleInviteButton
                    variant="dark"
                    compact
                    leadTier="priority_xray"
                    utmSource="mfd_xray_walkthrough"
                    ctaLabel="Request 1-on-1 Walkthrough"
                    xraySummary={xraySummary}
                  />
                  <Link
                    href="/onboarding/"
                    className="inline-flex items-center justify-center rounded-full border border-white/20 px-4 py-2.5 text-xs font-medium text-white hover:bg-white/10 transition-colors"
                  >
                    Match a Mutual Fund Basket
                  </Link>
                </div>
              </div>
            );
          }

          if (isPriority) {
            return (
              <div className="rounded-3xl bg-[#182418] p-5 sm:p-6 text-white space-y-4">
                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-[#DFF264]">
                    Priority educational walkthrough
                  </p>
                  <p className="text-sm sm:text-base font-semibold text-white">
                    {xray.annual_commission_drag_inr > 0
                      ? `Your CAS shows ${formatInr(xray.annual_commission_drag_inr)}/yr in Regular-plan trail fees.`
                      : `Your parsed CAS totals ${formatInr(xray.total_value_inr)} across ${lot_count} holdings.`}
                  </p>
                  <p className="text-xs leading-relaxed text-[#D4DAD2] max-w-[65ch]">
                    Request a free educational session explaining your CAS fee
                    structure, overlap observations, and how fee-only advisory
                    works once Sikka&apos;s SEBI RIA registration is active. No
                    buy, sell, or switch recommendations.
                  </p>
                </div>

                <div className="flex flex-col sm:flex-row sm:items-center gap-3 pt-1">
                  <GoogleInviteButton
                    variant="dark"
                    compact
                    leadTier="priority_xray"
                    utmSource="xray_priority_walkthrough"
                    ctaLabel="Request Priority 1-on-1 Walkthrough"
                    xraySummary={xraySummary}
                  />
                  <Link
                    href="/onboarding/"
                    className="inline-flex items-center justify-center rounded-full border border-white/20 px-4 py-2.5 text-xs font-medium text-white hover:bg-white/10 transition-colors"
                  >
                    Preview onboarding flow
                  </Link>
                </div>
              </div>
            );
          }

          return (
            <div className="rounded-3xl border border-[#182418]/12 bg-[#F7F7F2] p-5 sm:p-6 space-y-4">
              <div className="space-y-1.5">
                <p className="text-xs font-semibold text-[#182418]">
                  Early access for your CAS review
                </p>
                <p className="text-xs leading-relaxed text-[#4E5C48] max-w-[65ch]">
                  Join the waitlist for a free educational session explaining
                  your CAS fee structure, overlap observations, and how fee-only
                  advisory works once Sikka&apos;s SEBI RIA registration is
                  active. No buy, sell, or switch recommendations.
                </p>
              </div>

              <div className="flex flex-col sm:flex-row sm:items-center gap-3 pt-1">
                <GoogleInviteButton
                  variant="light"
                  compact
                  leadTier="feeder_xray"
                  utmSource="xray_feeder_waitlist"
                  ctaLabel="Join Early Access Waitlist"
                  xraySummary={xraySummary}
                />
                <Link
                  href="/onboarding/"
                  className="inline-flex items-center justify-center rounded-full border border-[#182418]/15 bg-white px-4 py-2.5 text-xs font-medium text-[#182418] hover:bg-[#F5FCEB] transition-colors"
                >
                  Preview onboarding flow
                </Link>
              </div>
            </div>
          );
        })()}

        <p className="text-[11px] leading-relaxed text-[#6B756B]">
          Read-only factual analytics generated in memory from your uploaded
          statement; your PDF is not stored.{" "}
          {isMfd
            ? `Distributed as an ${MFD_ROLE_LABEL} (${MFD_ARN}) in Regular Growth plans with ₹0 client advisory fee. Mutual fund investments are subject to market risks.`
            : "This report is informational and not investment advice or a buy, sell, or switch recommendation. Personalized advisory services launch upon SEBI RIA registration."}
        </p>
      </RevealSection>
    );
  }

  return (
    <form onSubmit={handleAnalyze} className="space-y-4">
      {/* Drag & Drop PDF Zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            fileInputRef.current?.click();
          }
        }}
        className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-5 py-7 text-center transition-colors cursor-pointer ${
          dragging
            ? "border-[#182418] bg-[#F5FCEB]"
            : file
              ? "border-[#182418]/40 bg-[#F5FCEB]/60"
              : "border-[#182418]/15 bg-[#F7F7F2]/70 hover:border-[#182418]/35 hover:bg-[#F7F7F2]"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={(e) => handleSelectFile(e.target.files?.[0] ?? null)}
        />
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
          className="text-[#182418]"
        >
          <path
            d="M12 16V4m0 0-4 4m4-4 4 4M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        {file ? (
          <>
            <p className="mt-2.5 text-sm font-semibold text-[#182418] truncate max-w-full">
              {file.name}
            </p>
            <p className="mt-0.5 text-xs text-[#4E5C48]">
              {(file.size / 1024).toFixed(0)} KB · Click to replace PDF
            </p>
          </>
        ) : (
          <>
            <p className="mt-2.5 text-sm font-semibold text-[#182418]">
              Drop your CAS PDF here, or click to browse
            </p>
            <p className="mt-1 text-xs text-[#6B756B]">
              Supports CAMS, KFintech, NSDL, and CDSL Consolidated Account
              Statements
            </p>
          </>
        )}
      </div>

      {/* Password + Submit Row */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
        <div className="relative sm:col-span-7">
          <input
            type={showPassword ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="PDF password (usually your PAN or chosen password)"
            autoComplete="off"
            className="w-full rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 pr-14 text-xs text-[#182418] placeholder:text-[#6B756B] focus:border-[#182418] focus:outline-none"
          />
          <button
            type="button"
            onClick={() => setShowPassword((prev) => !prev)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-[11px] font-medium text-[#4E5C48] hover:text-[#182418] cursor-pointer"
          >
            {showPassword ? "Hide" : "Show"}
          </button>
        </div>

        <button
          type="submit"
          disabled={loading || !file}
          className="sm:col-span-5 inline-flex items-center justify-center rounded-xl bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] disabled:opacity-45 disabled:cursor-not-allowed cursor-pointer active:scale-[0.98]"
        >
          {loading ? "Analyzing statement..." : "Run Free X-Ray"}
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-[#C68B4B]/40 bg-[#FFF8F0] px-3.5 py-2.5 text-xs text-[#8A4B12]">
          {error}
        </div>
      )}

      {/* Privacy & 30-Second CAS Download Helper */}
      <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-[#6B756B]">
        <span>Processed in memory only · PDF &amp; password never stored</span>
        <button
          type="button"
          onClick={() => setShowGuide((prev) => !prev)}
          className="font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48] cursor-pointer"
        >
          {showGuide ? "Hide guide" : "How to download your CAS in 30s"}
        </button>
      </div>

      {showGuide && (
        <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4 text-xs leading-relaxed text-[#4E5C48] space-y-1.5">
          <p className="font-semibold text-[#182418]">
            Get your free Consolidated Account Statement (CAS):
          </p>
          <ol className="list-decimal pl-4 space-y-1">
            <li>
              Visit{" "}
              <a
                href="https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement"
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-[#182418] underline underline-offset-2"
              >
                CAMS CAS Portal
              </a>{" "}
              or{" "}
              <a
                href="https://www.mfcentral.com/"
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-[#182418] underline underline-offset-2"
              >
                MFCentral
              </a>
              .
            </li>
            <li>
              Select <strong>Summary</strong> or <strong>Detailed</strong>{" "}
              statement, enter your registered email &amp; PAN, and set a
              password.
            </li>
            <li>
              Upload the emailed PDF here with that password to see your fee
              gap, overlap, and asset split immediately.
            </li>
          </ol>
        </div>
      )}

      <p className="text-[11px] leading-relaxed text-[#6B756B] border-t border-[#182418]/8 pt-3">
        Read-only factual portfolio analytics utility.{" "}
        {isMfd
          ? `${MFD_ROLE_LABEL} (${MFD_ARN}). ₹0 client advisory fee; mutual fund distribution under Regular Plans. Mutual fund investments are subject to market risks.`
          : "Not investment advice or a buy/sell/switch recommendation. Personalized advisory launches upon SEBI RIA registration."}
      </p>
    </form>
  );
}
