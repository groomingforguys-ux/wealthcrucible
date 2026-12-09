"use client";

interface SikkaLogoProps {
  size?: number;
  showWordmark?: boolean;
  darkSurface?: boolean;
  className?: string;
}

/**
 * Primary SikkaWealth Emblem:
 * A double-ringed minted coin seal framing an Ashtadala (8-fold) sacred-geometry
 * construction grid, centered with an architectural S-monogram and a luminous
 * lime-chartreuse spine curve.
 */
export function SikkaLogo({
  size = 28,
  showWordmark = true,
  darkSurface = false,
  className = "",
}: SikkaLogoProps) {
  const strokeColor = darkSurface ? "#F5FCEB" : "#182418";
  const sFill = darkSurface ? "#182418" : "#FFFFFF";
  const limeSpine = darkSurface ? "#DFF264" : "#9CD434";
  const textColor = darkSurface ? "text-[#F5FCEB]" : "text-[#16230F]";

  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 200 200"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        {/* Outer Minted Coin Seal */}
        <circle
          cx="100"
          cy="100"
          r="90"
          stroke={strokeColor}
          strokeWidth="4.8"
        />
        <circle
          cx="100"
          cy="100"
          r="81.5"
          stroke={strokeColor}
          strokeWidth="2.8"
        />

        {/* Sacred Geometry & Compass Construction Grid */}
        <g
          stroke={strokeColor}
          strokeWidth="1.8"
          strokeOpacity="0.72"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <line x1="100" y1="18.5" x2="100" y2="181.5" />
          <line x1="18.5" y1="100" x2="181.5" y2="100" />
          <line x1="42.4" y1="42.4" x2="157.6" y2="157.6" />
          <line x1="157.6" y1="42.4" x2="42.4" y2="157.6" />

          {/* {8/3} Ashtadala Octagram Star */}
          <polygon points="100,18.5 157.6,157.6 18.5,100 157.6,42.4 100,181.5 42.4,42.4 181.5,100 42.4,157.6" />

          {/* Inscribed Cardinal Diamond & Axis Square */}
          <polygon points="100,18.5 181.5,100 100,181.5 18.5,100" />
          <rect x="42.4" y="42.4" width="115.2" height="115.2" />
        </g>

        {/* Central Architectural S-Monogram (Double-Line Ribbon) */}
        <path
          d="M 122 68 L 136 56 C 122 38, 74 38, 62 64 C 52 84, 68 98, 96 108 C 114 114, 120 122, 116 132 C 112 142, 90 142, 78 132 L 64 144 C 78 162, 126 162, 138 136 C 148 116, 132 102, 104 92 C 86 86, 80 78, 84 68 C 88 58, 110 58, 122 68 Z"
          fill={sFill}
          fillOpacity="0.62"
          stroke={strokeColor}
          strokeWidth="4.2"
          strokeLinejoin="round"
        />

        {/* Signature Lime-Chartreuse Inner Spine */}
        <path
          d="M 78 64 C 66 76, 76 90, 100 100 C 124 110, 134 124, 122 136"
          stroke={limeSpine}
          strokeWidth="4"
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
