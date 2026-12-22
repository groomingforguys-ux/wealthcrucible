export const MFD_NAME = (
  process.env.NEXT_PUBLIC_MFD_NAME || "Sikka Wealth"
).trim();

export const MFD_ARN = (
  process.env.NEXT_PUBLIC_MFD_ARN || "ARN registration in progress"
).trim();

export const MFD_ROLE_LABEL = "AMFI-registered Mutual Fund Distributor";

export interface MfdBasketSpec {
  id: "conservative" | "moderate" | "aggressive";
  name: string;
  planLabel: string;
  riskProfile: string;
  horizon: string;
  description: string;
  allocation: Array<{ label: string; pct: number }>;
  rebalanceCadence: string;
}

export const MFD_BASKETS: MfdBasketSpec[] = [
  {
    id: "conservative",
    name: "Conservative",
    planLabel: "Regular Growth Plans",
    riskProfile: "Lower volatility",
    horizon: "2 – 4 years",
    description:
      "Built for capital stability and steadier compounding through short-duration debt, arbitrage, and measured large-cap equity exposure.",
    allocation: [
      { label: "Short-Duration & Corporate Debt MFs", pct: 55 },
      { label: "Arbitrage & Hybrid Stability MFs", pct: 25 },
      { label: "Large-Cap & Flexi-Cap Equity MFs", pct: 20 },
    ],
    rebalanceCadence: "Semi-annual drift review",
  },
  {
    id: "moderate",
    name: "Moderate",
    planLabel: "Regular Growth Plans",
    riskProfile: "Balanced growth",
    horizon: "5 – 7 years",
    description:
      "Balances long-term equity compounding with debt and hybrid cushions to dampen drawdowns across market cycles.",
    allocation: [
      { label: "Core Flexi-Cap & Large-Cap Equity MFs", pct: 45 },
      { label: "Mid-Cap Equity MFs", pct: 15 },
      { label: "Debt & Dynamic Asset Hybrid MFs", pct: 40 },
    ],
    rebalanceCadence: "Quarterly drift review",
  },
  {
    id: "aggressive",
    name: "Aggressive",
    planLabel: "Regular Growth Plans",
    riskProfile: "Higher growth potential",
    horizon: "7+ years",
    description:
      "Focused on long-horizon wealth creation across diversified core equity, mid-cap, and small-cap mutual fund categories with a disciplined liquidity buffer.",
    allocation: [
      { label: "Core Flexi-Cap & Large-Cap Equity MFs", pct: 50 },
      { label: "Mid-Cap & Small-Cap Equity MFs", pct: 35 },
      { label: "Short-Duration Debt Cushion MFs", pct: 15 },
    ],
    rebalanceCadence: "Quarterly drift review",
  },
];
