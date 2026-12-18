"use client";

import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { cn } from "@/lib/utils";

export interface DonutChartDatum {
  name: string;
  value: number;
  amountInr?: number;
  color?: string;
}

const SIKKA_DONUT_PALETTE = [
  "#182418",
  "#DFAD6B",
  "#4E5C48",
  "#8C9A2E",
  "#6B756B",
];

interface DonutChartProps {
  data: DonutChartDatum[];
  centerLabel?: string;
  centerValue?: string;
  valueFormatter?: (value: number) => string;
  amountFormatter?: (amount: number) => string;
  sourceLabel?: string;
  className?: string;
}

export function DonutChart({
  data,
  centerLabel,
  centerValue,
  valueFormatter = (v) => `${v.toFixed(1)}%`,
  amountFormatter = (amt) => `₹${Math.round(amt).toLocaleString("en-IN")}`,
  sourceLabel = "As per your CAS",
  className,
}: DonutChartProps) {
  const reduceMotion = useReducedMotion();
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const valid = data.filter((d) => Number.isFinite(d.value) && d.value > 0);
  const total = valid.reduce((acc, d) => acc + d.value, 0) || 1;

  const size = 160;
  const radius = 60;
  const strokeWidth = 18;
  const circumference = 2 * Math.PI * radius;
  let offsetAcc = 0;

  const activeDatum = hoveredIdx !== null ? valid[hoveredIdx] : null;

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col sm:flex-row sm:items-center gap-6">
        <div className="relative mx-auto sm:mx-0 shrink-0">
          <svg
            width={size}
            height={size}
            viewBox={`0 0 ${size} ${size}`}
            className="-rotate-90"
            role="img"
            aria-label={centerLabel ? `${centerLabel} breakdown` : "Portfolio allocation donut chart"}
          >
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke="#ECEEE7"
              strokeWidth={strokeWidth}
            />
            {valid.map((item, idx) => {
              const pct = item.value / total;
              const dash = pct * circumference;
              const gap = circumference - dash;
              const dashOffset = -offsetAcc;
              offsetAcc += dash;
              const strokeColor =
                item.color || SIKKA_DONUT_PALETTE[idx % SIKKA_DONUT_PALETTE.length];
              const isActive = hoveredIdx === idx;

              return (
                <motion.circle
                  key={item.name}
                  cx={size / 2}
                  cy={size / 2}
                  r={radius}
                  fill="none"
                  stroke={strokeColor}
                  strokeWidth={isActive ? strokeWidth + 3 : strokeWidth}
                  strokeDasharray={`${dash} ${gap}`}
                  strokeDashoffset={dashOffset}
                  initial={reduceMotion ? false : { opacity: 0 }}
                  animate={{ opacity: hoveredIdx === null || isActive ? 1 : 0.45 }}
                  transition={{ duration: 0.25 }}
                  className="cursor-pointer transition-all focus:outline-none"
                  tabIndex={0}
                  onMouseEnter={() => setHoveredIdx(idx)}
                  onMouseLeave={() => setHoveredIdx(null)}
                  onFocus={() => setHoveredIdx(idx)}
                  onBlur={() => setHoveredIdx(null)}
                  aria-label={`${item.name}: ${valueFormatter(item.value)}`}
                />
              );
            })}
          </svg>

          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center px-4 text-center">
            {activeDatum ? (
              <>
                <span className="max-w-[90px] truncate text-[10px] font-medium text-[#4E5C48]">
                  {activeDatum.name}
                </span>
                <span className="font-display text-base font-semibold text-[#182418] tabular-nums">
                  {valueFormatter(activeDatum.value)}
                </span>
              </>
            ) : (
              <>
                {centerLabel && (
                  <span className="text-[10px] font-medium text-[#6B756B]">
                    {centerLabel}
                  </span>
                )}
                {centerValue && (
                  <span className="font-display text-base font-semibold text-[#182418] tabular-nums">
                    {centerValue}
                  </span>
                )}
              </>
            )}
          </div>
        </div>

        <div className="flex-1 space-y-2.5">
          {valid.map((item, idx) => {
            const swatch =
              item.color || SIKKA_DONUT_PALETTE[idx % SIKKA_DONUT_PALETTE.length];
            const isActive = hoveredIdx === idx;
            return (
              <div
                key={item.name}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                className={cn(
                  "flex items-center justify-between gap-3 rounded-xl px-2.5 py-1.5 text-xs transition-colors",
                  isActive ? "bg-[#F7F7F2]" : ""
                )}
              >
                <span className="flex items-center gap-2 min-w-0">
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: swatch }}
                  />
                  <span className="truncate capitalize text-[#4E5C48]">
                    {item.name}
                  </span>
                </span>
                <span className="shrink-0 font-semibold text-[#182418] tabular-nums">
                  {item.amountInr !== undefined && item.amountInr > 0
                    ? `${amountFormatter(item.amountInr)} (${valueFormatter(item.value)})`
                    : valueFormatter(item.value)}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {sourceLabel && (
        <p className="text-[11px] text-[#6B756B]">{sourceLabel}</p>
      )}
    </div>
  );
}

export interface BarChartItem {
  label: string;
  regularValue: number;
  directValue: number;
  sublabel?: string;
}

interface BarChartProps {
  data: BarChartItem[];
  regularLabel?: string;
  directLabel?: string;
  valueFormatter?: (value: number) => string;
  sourceLabel?: string;
  className?: string;
}

export function BarChart({
  data,
  regularLabel = "Regular Plan (~1.0%–1.5% trail)",
  directLabel = "Direct Plan (0.00% commission)",
  valueFormatter = (v) => `₹${Math.round(v).toLocaleString("en-IN")}`,
  sourceLabel = "As per your CAS",
  className,
}: BarChartProps) {
  const reduceMotion = useReducedMotion();
  const maxValue = Math.max(
    1,
    ...data.flatMap((d) => [d.regularValue, d.directValue])
  );

  return (
    <div className={cn("space-y-4", className)}>
      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-[11px] text-[#4E5C48]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-[#C68B4B]" />
          {regularLabel}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-[#182418]" />
          {directLabel}
        </span>
      </div>

      <div className="space-y-4">
        {data.map((row) => {
          const regWidth = Math.max(
            row.regularValue > 0 ? 4 : 0,
            Math.round((row.regularValue / maxValue) * 100)
          );
          const dirWidth = Math.max(
            row.directValue > 0 ? 4 : 2,
            Math.round((row.directValue / maxValue) * 100)
          );

          return (
            <div key={row.label} className="space-y-2">
              <div className="flex items-baseline justify-between gap-2 text-xs">
                <span className="font-medium text-[#182418]">{row.label}</span>
                {row.sublabel && (
                  <span className="text-[11px] text-[#6B756B]">
                    {row.sublabel}
                  </span>
                )}
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center gap-3">
                  <div className="h-3 flex-1 overflow-hidden rounded-full bg-[#ECEEE7]">
                    <motion.div
                      className="h-full rounded-full bg-[#C68B4B]"
                      initial={reduceMotion ? false : { width: 0 }}
                      animate={{ width: `${regWidth}%` }}
                      transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
                    />
                  </div>
                  <span className="w-24 shrink-0 text-right text-xs font-semibold text-[#9A5B13] tabular-nums">
                    {valueFormatter(row.regularValue)}
                  </span>
                </div>

                <div className="flex items-center gap-3">
                  <div className="h-3 flex-1 overflow-hidden rounded-full bg-[#ECEEE7]">
                    <motion.div
                      className="h-full rounded-full bg-[#182418]"
                      initial={reduceMotion ? false : { width: 0 }}
                      animate={{ width: `${dirWidth}%` }}
                      transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
                    />
                  </div>
                  <span className="w-24 shrink-0 text-right text-xs font-semibold text-[#182418] tabular-nums">
                    {valueFormatter(row.directValue)}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {sourceLabel && (
        <p className="text-[11px] text-[#6B756B]">{sourceLabel}</p>
      )}
    </div>
  );
}
