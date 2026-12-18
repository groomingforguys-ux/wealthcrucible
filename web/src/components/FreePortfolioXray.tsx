"use client";

import { useRef, useState } from "react";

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
  market_value_inr?: number;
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

export function FreePortfolioXray() {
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

    return (
      <div className="space-y-5">
        {/* Top Result Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#182418]/10 pb-4">
          <div>
            <p className="text-xs font-medium text-[#4E5C48]">
              Factual Portfolio X-Ray · {lot_count} holdings parsed
            </p>
            <p className="mt-0.5 font-display text-2xl font-semibold text-[#182418] tabular-nums sm:text-3xl">
              {formatInr(xray.total_value_inr)}
            </p>
          </div>
          <button
            type="button"
            onClick={handleReset}
            className="rounded-full border border-[#182418]/15 px-3.5 py-1.5 text-xs font-medium text-[#182418] hover:bg-[#F7F7F2] transition-colors cursor-pointer"
          >
            Scan Another PDF
          </button>
        </div>

        {/* Key Factual Metrics */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4">
            <p className="text-xs text-[#4E5C48]">Regular Plan Exposure</p>
            <p className="mt-1 font-display text-xl font-semibold text-[#182418] tabular-nums">
              {formatInr(xray.regular_mf_value_inr)}
            </p>
            <p className="mt-0.5 text-[11px] text-[#6B756B] tabular-nums">
              {regularPct}% of parsed value
            </p>
          </div>

          <div className="rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4">
            <p className="text-xs text-[#4E5C48]">Est. Annual TER Gap</p>
            <p className="mt-1 font-display text-xl font-semibold text-[#C68B4B] tabular-nums">
              {formatInr(xray.annual_commission_drag_inr)}
              <span className="text-xs font-normal text-[#6B756B]"> / yr</span>
            </p>
            <p className="mt-0.5 text-[11px] text-[#6B756B]">
              Regular vs. Direct expense ratio
            </p>
          </div>

          <div className="rounded-2xl border border-[#182418]/15 bg-[#182418] p-4 text-white">
            <p className="text-xs text-[#D4DAD2]">5-Year Compounded Drag</p>
            <p className="mt-1 font-display text-xl font-semibold text-[#DFF264] tabular-nums">
              {formatInr(xray.five_year_compounded_drag_inr)}
            </p>
            <p className="mt-0.5 text-[11px] text-[#9AA69A]">
              Historical TER math estimate
            </p>
          </div>
        </div>

        {/* Asset Class Breakdown */}
        {assetEntries.length > 0 && (
          <div className="space-y-2.5 rounded-2xl border border-[#182418]/10 bg-white p-4">
            <p className="text-xs font-semibold text-[#182418]">
              Current Asset Mix
            </p>
            <div className="space-y-2">
              {assetEntries.map(([label, pct]) => (
                <div key={label}>
                  <div className="flex items-center justify-between text-xs">
                    <span className="capitalize text-[#4E5C48]">
                      {label.replace(/_/g, " ")}
                    </span>
                    <span className="font-semibold text-[#182418] tabular-nums">
                      {pct.toFixed(1)}%
                    </span>
                  </div>
                  <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[#ECEEE7]">
                    <div
                      className="h-full rounded-full bg-[#182418]"
                      style={{ width: `${Math.min(100, Math.max(2, pct))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Factual Overlap & Concentration Observations */}
        {(xray.overlap_alerts.length > 0 ||
          xray.concentration_alerts.length > 0) && (
          <div className="space-y-2 rounded-2xl border border-[#182418]/10 bg-[#F5FCEB] p-4">
            <p className="text-xs font-semibold text-[#182418]">
              Overlap &amp; Concentration Observations
            </p>
            <ul className="space-y-1.5 text-xs leading-relaxed text-[#4E5C48]">
              {xray.overlap_alerts.map((alert, i) => (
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

        {/* Expandable Parsed Holdings */}
        {lots.length > 0 && (
          <div>
            <button
              type="button"
              onClick={() => setShowHoldings((prev) => !prev)}
              className="text-xs font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48] cursor-pointer"
            >
              {showHoldings
                ? "Hide parsed holdings"
                : `View all ${lots.length} parsed holdings`}
            </button>
            {showHoldings && (
              <div className="mt-3 max-h-52 overflow-y-auto rounded-xl border border-[#182418]/10 bg-[#F7F7F2] divide-y divide-[#182418]/8">
                {lots.map((lot, idx) => (
                  <div
                    key={`${lot.isin || lot.name || idx}-${idx}`}
                    className="flex items-center justify-between gap-3 px-3.5 py-2.5 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium text-[#182418]">
                        {lot.name || lot.symbol || lot.isin || "Holding"}
                      </p>
                      <p className="text-[11px] text-[#6B756B]">
                        {[lot.plan_type, lot.asset_class, lot.isin]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                    </div>
                    <span className="shrink-0 font-semibold text-[#182418] tabular-nums">
                      {formatInr(lot.market_value_inr || 0)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Waitlist Conversion CTA + Pre-License Disclaimer */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-2xl border border-[#182418]/12 bg-[#F5FCEB] px-4 py-3.5">
          <p className="text-xs text-[#182418]">
            Want personalized rebalancing once Sikka launches?
          </p>
          <a
            href="#request-invite"
            className="inline-flex shrink-0 items-center justify-center rounded-full bg-[#182418] px-4 py-2 text-xs font-semibold text-[#DFF264] hover:bg-[#243A24] transition-colors"
          >
            Request Early Access
          </a>
        </div>

        <p className="text-[11px] leading-relaxed text-[#6B756B]">
          Read-only factual analytics generated in memory from your uploaded
          statement; your PDF is not stored. This report is informational and
          not investment advice or a buy, sell, or switch recommendation.
          Personalized advisory services launch upon SEBI RIA registration.
        </p>
      </div>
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
        Read-only factual portfolio analytics utility. Not investment advice or
        a buy/sell/switch recommendation. Personalized advisory launches upon
        SEBI RIA registration.
      </p>
    </form>
  );
}
