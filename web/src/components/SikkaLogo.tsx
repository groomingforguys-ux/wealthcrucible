"use client";

interface SikkaLogoProps {
  size?: number;
  showWordmark?: boolean;
  darkSurface?: boolean;
  className?: string;
}

/**
 * Sikka Wealth Official Exponential Compounding Emblem:
 * Three bold ascending geometric ribbons representing Mutual Funds,
 * Multi-Asset, and Equity moving in lockstep—starting steady and
 * sweeping upward in an exponential compounding curve.
 * Pure mathematical vector SVG for infinite zoom clarity.
 */
export function SikkaLogo({
  size = 28,
  showWordmark = true,
  darkSurface = false,
  className = "",
}: SikkaLogoProps) {
  const baseFill = darkSurface ? "#FFFFFF" : "#182418";
  const accentFill = darkSurface ? "#DFF264" : "#C68B4B";
  const primaryText = darkSurface ? "text-[#FFFFFF]" : "text-[#182418]";
  const secondaryText = darkSurface ? "text-[#D4DAD2]" : "text-[#4E5C48]";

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
        {/* Top Breakout Compounding Curve (Zero-Commission Uplift) */}
        <path
          d="M 8 24.5 L 15 24.5 C 30 24.5 41 18.5 48.8 7.6 L 55.6 11.4 C 46.6 24.4 33.4 32.5 15 32.5 L 8 32.5 Z"
          fill={accentFill}
        />

        {/* Middle Ascending Pillar */}
        <path
          d="M 8 36.5 L 15.5 36.5 C 32.5 36.5 43.2 30.8 50.2 21.8 L 56.4 26.6 C 48.2 37.2 35.6 44.5 15.5 44.5 L 8 44.5 Z"
          fill={baseFill}
        />

        {/* Bottom Foundation Pillar */}
        <path
          d="M 8 48.5 L 16 48.5 C 34 48.5 44.8 43.2 51.2 35.6 L 57.0 40.8 C 49.4 49.8 36.8 56.5 16 56.5 L 8 56.5 Z"
          fill={baseFill}
        />
      </svg>

      {showWordmark && (
        <span className="inline-flex items-baseline gap-1 text-[19px] leading-none">
          <span
            className={`font-display font-bold tracking-[-0.03em] ${primaryText}`}
          >
            Sikka
          </span>
          <span
            className={`font-sans font-normal tracking-[-0.015em] text-[17.5px] ${secondaryText}`}
          >
            Wealth
          </span>
        </span>
      )}
    </span>
  );
}

export default SikkaLogo;
