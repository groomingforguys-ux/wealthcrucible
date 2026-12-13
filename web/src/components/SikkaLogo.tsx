"use client";

import { useId } from "react";

interface SikkaLogoProps {
  size?: number;
  showWordmark?: boolean;
  darkSurface?: boolean;
  className?: string;
}

/**
 * SikkaWealth Bespoke Coin-Ribbon Emblem:
 * Interlocking circular coin arcs in Midnight Forest framing a brushed
 * Antique Gold S-spine—engineered for optical clarity from 24px to 200px.
 */
export function SikkaLogo({
  size = 28,
  showWordmark = true,
  darkSurface = false,
  className = "",
}: SikkaLogoProps) {
  const gradId = useId().replace(/:/g, "");
  const primary = darkSurface ? "#F5FCEB" : "#16230F";
  const primaryText = darkSurface ? "text-[#F5FCEB]" : "text-[#16230F]";
  const secondaryText = darkSurface ? "text-[#B8E970]/85" : "text-[#4E5C48]";

  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <defs>
          <linearGradient id={`gold-${gradId}`} x1="14" y1="12" x2="50" y2="52" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#DFAD6B" />
            <stop offset="50%" stopColor="#C58B4B" />
            <stop offset="100%" stopColor="#A66D2E" />
          </linearGradient>
        </defs>

        {/* Upper-left & Lower-right Minted Coin Outer Arcs */}
        <path
          d="M 11.2 44.6 A 26 26 0 0 1 46.8 10.6 L 41.9 16.5 A 18.4 18.4 0 0 0 17.1 39.8 Z"
          fill={primary}
        />
        <path
          d="M 52.8 19.4 A 26 26 0 0 1 17.2 53.4 L 22.1 47.5 A 18.4 18.4 0 0 0 46.9 24.2 Z"
          fill={primary}
        />

        {/* Interlocking Inner Structural Ribbon Arms */}
        <path
          d="M 24.5 14.5 C 32.8 11.8 41.8 15.2 46.2 22.8 L 39.6 26.6 C 36.8 21.8 31.1 19.8 26.2 21.8 L 37.8 33.4 L 32.6 38.6 L 19.8 25.8 C 17.4 23.4 18.9 16.3 24.5 14.5 Z"
          fill={primary}
        />
        <path
          d="M 39.5 49.5 C 31.2 52.2 22.2 48.8 17.8 41.2 L 24.4 37.4 C 27.2 42.2 32.9 44.2 37.8 42.2 L 26.2 30.6 L 31.4 25.4 L 44.2 38.2 C 46.6 40.6 45.1 47.7 39.5 49.5 Z"
          fill={primary}
        />

        {/* Brushed Antique Gold Diagonal S-Spine */}
        <path
          d="M 18.5 17.8 C 14.6 22.6 15.8 29.2 21.4 32.2 L 42.6 43.2 C 45.6 44.8 46.6 48.2 44.6 50.8 C 48.8 46.2 47.8 39.4 42.2 36.4 L 21.2 25.4 C 18.4 23.9 17.4 20.6 18.5 17.8 Z"
          fill={`url(#gold-${gradId})`}
        />
        <path
          d="M 20.2 21.2 C 20.2 21.2 28.4 28.8 32 32 C 35.6 35.2 43.8 42.8 43.8 42.8"
          stroke={`url(#gold-${gradId})`}
          strokeWidth="5.2"
          strokeLinecap="round"
        />
      </svg>

      {showWordmark && (
        <span className="inline-flex items-baseline gap-1 text-[19px] leading-none">
          <span className={`font-display font-semibold tracking-[-0.03em] ${primaryText}`}>
            Sikka
          </span>
          <span className={`font-sans font-normal tracking-[-0.015em] text-[17.5px] ${secondaryText}`}>
            Wealth
          </span>
        </span>
      )}
    </span>
  );
}

export default SikkaLogo;
