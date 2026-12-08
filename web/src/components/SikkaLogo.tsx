"use client";

interface SikkaLogoProps {
  size?: number;
  showWordmark?: boolean;
  darkSurface?: boolean;
  className?: string;
}

/**
 * Bespoke SikkaWealth Emblem:
 * An octagonal minted coin seal framing an interlocking crucible-diamond & S-mint
 * facet—symbolizing sovereign coin craft and precision portfolio balance.
 */
export function SikkaLogo({
  size = 28,
  showWordmark = true,
  darkSurface = false,
  className = "",
}: SikkaLogoProps) {
  const outerFill = darkSurface ? "#B8E970" : "#182418";
  const innerStroke = darkSurface ? "#182418" : "#B8E970";
  const goldAccent = "#C58B4B";
  const textColor = darkSurface ? "text-[#F5FCEB]" : "text-[#16230F]";

  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 36 36"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        {/* Minted Octagonal Coin Seal */}
        <path
          d="M12.5 2.5H23.5L33.5 12.5V23.5L23.5 33.5H12.5L2.5 23.5V12.5L12.5 2.5Z"
          fill={outerFill}
        />
        {/* Inner Precision Coin Rim */}
        <path
          d="M13.6 5.2H22.4L30.8 13.6V22.4L22.4 30.8H13.6L5.2 22.4V13.6L13.6 5.2Z"
          stroke={goldAccent}
          strokeOpacity="0.65"
          strokeWidth="1"
        />
        {/* Interlocking S-Mint & Balance Facets */}
        <path
          d="M22.5 11.8H15.8C13.9 11.8 12.6 13.1 12.6 14.8C12.6 16.5 13.9 17.7 15.8 17.7H20.2C22.1 17.7 23.4 18.9 23.4 20.6C23.4 22.3 22.1 23.6 20.2 23.6H13.5"
          stroke={innerStroke}
          strokeWidth="2.35"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Center Crucible Axis Mint Mark */}
        <path
          d="M18 8.4V11.2M18 24.4V27.2"
          stroke={goldAccent}
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
      {showWordmark && (
        <span
          className={`font-display font-semibold tracking-[-0.03em] text-[19px] leading-none ${textColor}`}
        >
          SikkaWealth
        </span>
      )}
    </span>
  );
}

export default SikkaLogo;
