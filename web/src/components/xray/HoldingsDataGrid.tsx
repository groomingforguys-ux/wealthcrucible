"use client";

import { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, Download, Search, X } from "lucide-react";
import { cn } from "@/lib/utils";

export type HoldingPlanType = "REGULAR" | "DIRECT" | "OTHER";

export interface HoldingRow {
  id: string;
  name: string;
  isin?: string;
  assetClass: string;
  planType: HoldingPlanType;
  marketValueInr: number;
  weightPct: number;
  units?: number;
  estAnnualDragInr?: number;
  flags?: string[];
}

type SortKey =
  | "name"
  | "planType"
  | "assetClass"
  | "weightPct"
  | "marketValueInr"
  | "estAnnualDragInr";

type SortDir = "asc" | "desc";

interface HoldingsDataGridProps {
  rows: HoldingRow[];
  totalPortfolioInr?: number;
  sourceNote?: string;
  title?: string;
  hideTrailFee?: boolean;
  className?: string;
}

function formatInr(amount: number): string {
  const safe = Number.isFinite(amount) ? Math.max(0, amount) : 0;
  return `₹${Math.round(safe).toLocaleString("en-IN")}`;
}

function escapeCsvCell(value: string | number | undefined): string {
  const str = String(value ?? "");
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function PlanBadge({ planType }: { planType: HoldingPlanType }) {
  if (planType === "REGULAR") {
    return (
      <span className="inline-flex items-center rounded-full border border-[#C68B4B]/40 bg-[#C68B4B]/12 px-2.5 py-0.5 text-[10px] font-semibold tracking-wide text-[#8A4B12]">
        Regular
      </span>
    );
  }
  if (planType === "DIRECT") {
    return (
      <span className="inline-flex items-center rounded-full border border-[#182418]/15 bg-[#F5FCEB] px-2.5 py-0.5 text-[10px] font-semibold tracking-wide text-[#182418]">
        Direct
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-[#182418]/10 bg-[#F7F7F2] px-2.5 py-0.5 text-[10px] font-semibold tracking-wide text-[#4E5C48]">
      Other
    </span>
  );
}

export function HoldingsDataGrid({
  rows,
  totalPortfolioInr,
  sourceNote = "As per your CAS",
  title = "Holdings breakdown",
  hideTrailFee = false,
  className,
}: HoldingsDataGridProps) {
  const [query, setQuery] = useState("");
  const [planFilter, setPlanFilter] = useState<"ALL" | "REGULAR" | "DIRECT">("ALL");
  const [assetFilter, setAssetFilter] = useState<string>("ALL");
  const [sortKey, setSortKey] = useState<SortKey>("marketValueInr");
  const [sortDir, setSortDir] = useState<SortDir>("desc");

  const assetClasses = useMemo(() => {
    const seen = new Set<string>();
    for (const r of rows) {
      if (r.assetClass) seen.add(r.assetClass);
    }
    return Array.from(seen).sort((a, b) => a.localeCompare(b));
  }, [rows]);

  const portfolioDenominator = useMemo(() => {
    if (typeof totalPortfolioInr === "number" && totalPortfolioInr > 0) {
      return totalPortfolioInr;
    }
    return rows.reduce((sum, r) => sum + (Number.isFinite(r.marketValueInr) ? r.marketValueInr : 0), 0);
  }, [rows, totalPortfolioInr]);

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir(
        key === "name" || key === "assetClass" || key === "planType" ? "asc" : "desc"
      );
    }
  };

  const filteredRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = rows.filter((row) => {
      if (planFilter !== "ALL" && row.planType !== planFilter) return false;
      if (assetFilter !== "ALL" && row.assetClass !== assetFilter) return false;
      if (q) {
        const hayName = row.name.toLowerCase();
        const hayIsin = (row.isin || "").toLowerCase();
        if (!hayName.includes(q) && !hayIsin.includes(q)) return false;
      }
      return true;
    });

    const sorted = [...list].sort((a, b) => {
      let cmp = 0;
      switch (sortKey) {
        case "name":
          cmp = a.name.localeCompare(b.name);
          break;
        case "planType":
          cmp = a.planType.localeCompare(b.planType);
          break;
        case "assetClass":
          cmp = a.assetClass.localeCompare(b.assetClass);
          break;
        case "weightPct":
          cmp = a.weightPct - b.weightPct;
          break;
        case "marketValueInr":
          cmp = a.marketValueInr - b.marketValueInr;
          break;
        case "estAnnualDragInr":
          cmp = (a.estAnnualDragInr ?? 0) - (b.estAnnualDragInr ?? 0);
          break;
      }
      return sortDir === "asc" ? cmp : -cmp;
    });

    return sorted;
  }, [rows, query, planFilter, assetFilter, sortKey, sortDir]);

  const summary = useMemo(() => {
    const totalValue = filteredRows.reduce((s, r) => s + (r.marketValueInr || 0), 0);
    const totalDrag = filteredRows.reduce((s, r) => s + (r.estAnnualDragInr ?? 0), 0);
    const totalWeight =
      portfolioDenominator > 0 ? (totalValue / portfolioDenominator) * 100 : 0;
    return {
      count: filteredRows.length,
      totalValue,
      totalWeight,
      totalDrag,
    };
  }, [filteredRows, portfolioDenominator]);

  const handleExportCsv = () => {
    const lines: string[] = [
      `# Sikka Wealth - Read-only factual holdings export (${sourceNote})`,
      [
        "Scheme / Holding",
        "ISIN",
        "Plan",
        "Asset Class",
        "Units",
        "Portfolio Weight (%)",
        "Current Value (INR)",
        ...(hideTrailFee ? [] : ["Est. Annual Trail Fee (INR/yr)"]),
        "Flags",
      ]
        .map(escapeCsvCell)
        .join(","),
    ];

    for (const r of filteredRows) {
      lines.push(
        [
          r.name,
          r.isin || "",
          r.planType,
          r.assetClass,
          r.units !== undefined ? r.units.toFixed(3) : "",
          r.weightPct.toFixed(2),
          Math.round(r.marketValueInr),
          ...(hideTrailFee
            ? []
            : [Math.round(r.planType === "REGULAR" ? r.estAnnualDragInr ?? 0 : 0)]),
          (r.flags || []).join("; "),
        ]
          .map(escapeCsvCell)
          .join(",")
      );
    }

    lines.push(
      [
        `TOTAL (${summary.count} holdings)`,
        "",
        "",
        "",
        "",
        summary.totalWeight.toFixed(2),
        Math.round(summary.totalValue),
        ...(hideTrailFee ? [] : [Math.round(summary.totalDrag)]),
        "",
      ]
        .map(escapeCsvCell)
        .join(",")
    );

    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sikka-holdings-xray.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const renderSortIcon = (key: SortKey) => {
    if (sortKey !== key) {
      return <ArrowUpDown className="h-3 w-3 text-[#6B756B]/70" aria-hidden="true" />;
    }
    return sortDir === "asc" ? (
      <ArrowUp className="h-3 w-3 text-[#182418]" aria-hidden="true" />
    ) : (
      <ArrowDown className="h-3 w-3 text-[#182418]" aria-hidden="true" />
    );
  };

  const hasActiveFilters =
    query.trim().length > 0 || planFilter !== "ALL" || assetFilter !== "ALL";

  const clearFilters = () => {
    setQuery("");
    setPlanFilter("ALL");
    setAssetFilter("ALL");
  };

  return (
    <div
      className={cn(
        "rounded-3xl border border-[#182418]/10 bg-white overflow-hidden",
        className
      )}
    >
      {/* Header & Controls */}
      <div className="space-y-4 border-b border-[#182418]/10 p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-display text-lg font-semibold text-[#182418]">
              {title}{" "}
              <span className="text-sm font-normal text-[#6B756B] tabular-nums">
                ({summary.count} of {rows.length})
              </span>
            </h3>
            <p className="mt-0.5 text-xs text-[#6B756B]">
              {sourceNote}. Read-only factual display.
            </p>
          </div>

          <button
            type="button"
            onClick={handleExportCsv}
            disabled={filteredRows.length === 0}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#182418]/15 bg-[#F7F7F2] px-3.5 py-2 text-xs font-medium text-[#182418] transition-all hover:bg-[#ECEEE7] active:scale-[0.98] disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Export CSV</span>
          </button>
        </div>

        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          {/* Search Input */}
          <div className="relative flex-1 max-w-sm">
            <Search
              className="pointer-events-none absolute left-3.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#6B756B]"
              aria-hidden="true"
            />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search scheme name or ISIN"
              aria-label="Search scheme name or ISIN"
              className="w-full rounded-xl border border-[#182418]/15 bg-[#F7F7F2]/70 py-2 pl-9 pr-8 text-xs text-[#182418] placeholder:text-[#6B756B] focus:border-[#182418] focus:bg-white focus:outline-none"
            />
            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                aria-label="Clear search"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-[#6B756B] hover:text-[#182418] cursor-pointer"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          {/* Filter Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <div
              className="inline-flex items-center gap-1 rounded-full bg-[#F7F7F2] p-1"
              role="group"
              aria-label="Filter by plan type"
            >
              {(["ALL", "REGULAR", "DIRECT"] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setPlanFilter(tab)}
                  aria-pressed={planFilter === tab}
                  className={cn(
                    "rounded-full px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
                    planFilter === tab
                      ? "bg-[#182418] text-[#DFF264] font-semibold"
                      : "text-[#4E5C48] hover:text-[#182418]"
                  )}
                >
                  {tab === "ALL" ? "All" : tab === "REGULAR" ? "Regular" : "Direct"}
                </button>
              ))}
            </div>

            {assetClasses.length > 1 && (
              <div
                className="flex flex-wrap items-center gap-1.5"
                role="group"
                aria-label="Filter by asset class"
              >
                <button
                  type="button"
                  onClick={() => setAssetFilter("ALL")}
                  aria-pressed={assetFilter === "ALL"}
                  className={cn(
                    "rounded-full border px-3 py-1 text-[11px] font-medium transition-colors cursor-pointer",
                    assetFilter === "ALL"
                      ? "border-[#182418] bg-[#182418] text-[#DFF264]"
                      : "border-[#182418]/12 bg-white text-[#4E5C48] hover:border-[#182418]/30 hover:text-[#182418]"
                  )}
                >
                  All classes
                </button>
                {assetClasses.map((cls) => (
                  <button
                    key={cls}
                    type="button"
                    onClick={() => setAssetFilter(cls)}
                    aria-pressed={assetFilter === cls}
                    className={cn(
                      "rounded-full border px-3 py-1 text-[11px] font-medium capitalize transition-colors cursor-pointer",
                      assetFilter === cls
                        ? "border-[#182418] bg-[#182418] text-[#DFF264]"
                        : "border-[#182418]/12 bg-white text-[#4E5C48] hover:border-[#182418]/30 hover:text-[#182418]"
                    )}
                  >
                    {cls.replace(/_/g, " ")}
                  </button>
                ))}
              </div>
            )}

            {hasActiveFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="text-xs font-medium text-[#4E5C48] underline underline-offset-4 hover:text-[#182418] cursor-pointer"
              >
                Reset filters
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Desktop Table (md+) */}
      <div className="hidden md:block overflow-x-auto max-h-[520px] overflow-y-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead className="sticky top-0 z-10 bg-[#F7F7F2] text-[#4E5C48]">
            <tr className="border-b border-[#182418]/10">
              <th
                scope="col"
                aria-sort={
                  sortKey === "name"
                    ? sortDir === "asc"
                      ? "ascending"
                      : "descending"
                    : "none"
                }
                className="py-3 pl-6 pr-4 font-medium"
              >
                <button
                  type="button"
                  onClick={() => handleSort("name")}
                  className="inline-flex items-center gap-1.5 hover:text-[#182418] cursor-pointer"
                >
                  <span>Scheme Name</span>
                  {renderSortIcon("name")}
                </button>
              </th>
              <th
                scope="col"
                aria-sort={
                  sortKey === "planType"
                    ? sortDir === "asc"
                      ? "ascending"
                      : "descending"
                    : "none"
                }
                className="py-3 px-3 font-medium"
              >
                <button
                  type="button"
                  onClick={() => handleSort("planType")}
                  className="inline-flex items-center gap-1.5 hover:text-[#182418] cursor-pointer"
                >
                  <span>Plan</span>
                  {renderSortIcon("planType")}
                </button>
              </th>
              <th
                scope="col"
                aria-sort={
                  sortKey === "assetClass"
                    ? sortDir === "asc"
                      ? "ascending"
                      : "descending"
                    : "none"
                }
                className="py-3 px-3 font-medium"
              >
                <button
                  type="button"
                  onClick={() => handleSort("assetClass")}
                  className="inline-flex items-center gap-1.5 hover:text-[#182418] cursor-pointer"
                >
                  <span>Asset Class</span>
                  {renderSortIcon("assetClass")}
                </button>
              </th>
              <th
                scope="col"
                aria-sort={
                  sortKey === "weightPct"
                    ? sortDir === "asc"
                      ? "ascending"
                      : "descending"
                    : "none"
                }
                className="py-3 px-3 text-right font-medium"
              >
                <button
                  type="button"
                  onClick={() => handleSort("weightPct")}
                  className="inline-flex items-center justify-end gap-1.5 hover:text-[#182418] cursor-pointer"
                >
                  <span>Weight (%)</span>
                  {renderSortIcon("weightPct")}
                </button>
              </th>
              <th
                scope="col"
                aria-sort={
                  sortKey === "marketValueInr"
                    ? sortDir === "asc"
                      ? "ascending"
                      : "descending"
                    : "none"
                }
                className="py-3 px-3 text-right font-medium"
              >
                <button
                  type="button"
                  onClick={() => handleSort("marketValueInr")}
                  className="inline-flex items-center justify-end gap-1.5 hover:text-[#182418] cursor-pointer"
                >
                  <span>Current Value</span>
                  {renderSortIcon("marketValueInr")}
                </button>
              </th>
              {!hideTrailFee && (
                <th
                  scope="col"
                  aria-sort={
                    sortKey === "estAnnualDragInr"
                      ? sortDir === "asc"
                        ? "ascending"
                        : "descending"
                      : "none"
                  }
                  className="py-3 pl-3 pr-6 text-right font-medium"
                >
                  <button
                    type="button"
                    onClick={() => handleSort("estAnnualDragInr")}
                    className="inline-flex items-center justify-end gap-1.5 hover:text-[#182418] cursor-pointer"
                  >
                    <span>Est. Trail Fee / yr</span>
                    {renderSortIcon("estAnnualDragInr")}
                  </button>
                </th>
              )}
            </tr>
          </thead>

          <tbody className="divide-y divide-[#182418]/8">
            {filteredRows.length === 0 ? (
              <tr>
                <td colSpan={hideTrailFee ? 5 : 6} className="py-10 text-center text-xs text-[#6B756B]">
                  No holdings match the current search or filters.
                </td>
              </tr>
            ) : (
              filteredRows.map((row) => {
                const drag =
                  row.planType === "REGULAR" ? Math.max(0, row.estAnnualDragInr ?? 0) : 0;
                return (
                  <tr
                    key={row.id}
                    className="hover:bg-[#F7F7F2]/60 transition-colors"
                  >
                    <td className="py-3.5 pl-6 pr-4 align-top">
                      <p className="font-semibold text-[#182418]">{row.name}</p>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5">
                        {row.isin && (
                          <span className="text-[11px] text-[#6B756B] tabular-nums">
                            {row.isin}
                          </span>
                        )}
                        {row.units !== undefined && row.units > 0 && (
                          <span className="text-[11px] text-[#6B756B] tabular-nums">
                            {row.units.toFixed(3)} units
                          </span>
                        )}
                        {row.flags?.map((flag) => (
                          <span
                            key={flag}
                            className="inline-flex items-center rounded-full border border-[#C68B4B]/35 bg-[#FFF8F0] px-2 py-0.5 text-[10px] font-medium text-[#8A4B12]"
                          >
                            {flag}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-3.5 px-3 align-top">
                      <PlanBadge planType={row.planType} />
                    </td>
                    <td className="py-3.5 px-3 align-top capitalize text-[#4E5C48]">
                      {row.assetClass.replace(/_/g, " ")}
                    </td>
                    <td className="py-3.5 px-3 align-top text-right tabular-nums text-[#4E5C48]">
                      {row.weightPct.toFixed(1)}%
                    </td>
                    <td className="py-3.5 px-3 align-top text-right font-semibold text-[#182418] tabular-nums">
                      {formatInr(row.marketValueInr)}
                    </td>
                    {!hideTrailFee && (
                      <td
                        className={cn(
                          "py-3.5 pl-3 pr-6 align-top text-right font-semibold tabular-nums",
                          drag > 0 ? "text-[#9A5B13]" : "text-[#4E5C48]"
                        )}
                      >
                        {drag > 0 ? `${formatInr(drag)}/yr` : "₹0"}
                      </td>
                    )}
                  </tr>
                );
              })
            )}
          </tbody>

          {/* Sticky Summary Footer */}
          <tfoot className="sticky bottom-0 z-10 border-t border-[#182418]/15 bg-[#F5FCEB] text-[#182418]">
            <tr>
              <td colSpan={3} className="py-3 pl-6 pr-3 font-semibold">
                {summary.count} {summary.count === 1 ? "holding" : "holdings"} shown
              </td>
              <td className="py-3 px-3 text-right font-semibold tabular-nums">
                {summary.totalWeight.toFixed(1)}%
              </td>
              <td className="py-3 px-3 text-right font-semibold tabular-nums">
                {formatInr(summary.totalValue)}
              </td>
              {!hideTrailFee && (
                <td
                  className={cn(
                    "py-3 pl-3 pr-6 text-right font-semibold tabular-nums",
                    summary.totalDrag > 0 ? "text-[#9A5B13]" : "text-[#182418]"
                  )}
                >
                  {summary.totalDrag > 0 ? `${formatInr(summary.totalDrag)}/yr` : "₹0"}
                </td>
              )}
            </tr>
          </tfoot>
        </table>
      </div>

      {/* Mobile Cards (< md) */}
      <div className="md:hidden divide-y divide-[#182418]/10">
        {filteredRows.length === 0 ? (
          <p className="px-5 py-8 text-center text-xs text-[#6B756B]">
            No holdings match the current search or filters.
          </p>
        ) : (
          filteredRows.map((row) => {
            const drag =
              row.planType === "REGULAR" ? Math.max(0, row.estAnnualDragInr ?? 0) : 0;
            return (
              <div key={row.id} className="p-4 space-y-2.5 text-xs">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-semibold text-[#182418] leading-snug">
                      {row.name}
                    </p>
                    <p className="mt-0.5 text-[11px] capitalize text-[#6B756B]">
                      {row.assetClass.replace(/_/g, " ")}
                      {row.isin ? `, ${row.isin}` : ""}
                    </p>
                  </div>
                  <PlanBadge planType={row.planType} />
                </div>

                {row.flags && row.flags.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {row.flags.map((flag) => (
                      <span
                        key={flag}
                        className="inline-flex items-center rounded-full border border-[#C68B4B]/35 bg-[#FFF8F0] px-2 py-0.5 text-[10px] font-medium text-[#8A4B12]"
                      >
                        {flag}
                      </span>
                    ))}
                  </div>
                )}

                <div className={cn("grid gap-2 rounded-xl bg-[#F7F7F2] px-3 py-2", hideTrailFee ? "grid-cols-2" : "grid-cols-3")}>
                  <div>
                    <p className="text-[10px] text-[#6B756B]">Value</p>
                    <p className="font-semibold text-[#182418] tabular-nums">
                      {formatInr(row.marketValueInr)}
                    </p>
                  </div>
                  <div className={hideTrailFee ? "text-right" : ""}>
                    <p className="text-[10px] text-[#6B756B]">Weight</p>
                    <p className="font-semibold text-[#182418] tabular-nums">
                      {row.weightPct.toFixed(1)}%
                    </p>
                  </div>
                  {!hideTrailFee && (
                    <div className="text-right">
                      <p className="text-[10px] text-[#6B756B]">Trail Fee</p>
                      <p
                        className={cn(
                          "font-semibold tabular-nums",
                          drag > 0 ? "text-[#9A5B13]" : "text-[#4E5C48]"
                        )}
                      >
                        {drag > 0 ? `${formatInr(drag)}/yr` : "₹0"}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}

        {/* Mobile Summary Bar */}
        <div className={cn("grid gap-2 bg-[#F5FCEB] px-4 py-3 text-xs border-t border-[#182418]/15", hideTrailFee ? "grid-cols-2" : "grid-cols-3")}>
          <div>
            <p className="text-[10px] text-[#4E5C48]">
              {summary.count} {summary.count === 1 ? "holding" : "holdings"}
            </p>
            <p className="font-semibold text-[#182418] tabular-nums">
              {formatInr(summary.totalValue)}
            </p>
          </div>
          <div className={hideTrailFee ? "text-right" : "text-center"}>
            <p className="text-[10px] text-[#4E5C48]">Weight</p>
            <p className="font-semibold text-[#182418] tabular-nums">
              {summary.totalWeight.toFixed(1)}%
            </p>
          </div>
          {!hideTrailFee && (
            <div className="text-right">
              <p className="text-[10px] text-[#4E5C48]">Trail / yr</p>
              <p
                className={cn(
                  "font-semibold tabular-nums",
                  summary.totalDrag > 0 ? "text-[#9A5B13]" : "text-[#182418]"
                )}
              >
                {summary.totalDrag > 0 ? `${formatInr(summary.totalDrag)}/yr` : "₹0"}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
