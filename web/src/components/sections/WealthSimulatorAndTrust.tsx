"use client";

import { useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { MotionConfig } from "motion/react";
import {
  Landmark,
  Layers,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import { SpotlightCard } from "@/components/ui/Primitives";
import { formatINR } from "@/data/baskets";
import { gsap, registerGsap } from "@/lib/gsap";

const DISCIPLINE_PILLARS = [
  {
    icon: Landmark,
    title: "Direct Broker Integration",
    description:
      "Connects to Zerodha, Dhan, Angel One, and Upstox via official OAuth—never holds your money.",
  },
  {
    icon: Layers,
    title: "2 Personalized Portfolios",
    description:
      "Pick Stocks + ETFs in your Demat or zero-commission Direct Mutual Funds—built from your 7-question profile.",
  },
  {
    icon: SlidersHorizontal,
    title: "Personalized Drift Rebalancing",
    description:
      "Automated alerts tuned to your risk band and the Sec 112A ₹1.25L tax-free LTCG limit.",
  },
  {
    icon: ShieldCheck,
    title: "Explicit 2FA Consent",
    description:
      "Zero pooled funds, zero exit loads, and zero surprise trades—you approve every rebalance with 1 tap.",
  },
];

export function WealthSimulatorAndTrust() {
  const [capital, setCapital] = useState<number>(1_000_000);
  const trustSectionRef = useRef<HTMLElement>(null);

  useGSAP(
    () => {
      registerGsap();
      if (!trustSectionRef.current) return;

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;
      if (prefersReducedMotion) return;

      const cards = trustSectionRef.current.querySelectorAll(
        "[data-trust-card]"
      );
      if (!cards.length) return;

      gsap.from(cards, {
        y: 26,
        opacity: 0,
        duration: 0.75,
        stagger: 0.08,
        ease: "power3.out",
        clearProps: "transform,opacity",
        scrollTrigger: {
          trigger: trustSectionRef.current,
          start: "top 82%",
          once: true,
        },
      });
    },
    { scope: trustSectionRef }
  );

  // Purely deterministic structural fee & tax arithmetic (no assumed future market returns)
  const regularPlanAnnualFee = Math.round(capital * 0.011); // ~1.10% distributor trail/TER spread
  const directPlanAnnualFee = Math.round(capital * 0.0041); // ~0.41% direct plan weighted TER
  const annualTerSpread = regularPlanAnnualFee - directPlanAnnualFee;
  const sellChurnTaxCost = Math.round(capital * 0.05 * 0.2); // 5% annual sell churn taxed at 20% STCG
  const sec112aExemptionLimit = 125_000;
  const sliderPct = ((capital - 200_000) / (10_000_000 - 200_000)) * 100;

  return (
    <MotionConfig reducedMotion="user">
      <div className="bg-[#FFFFFF] text-[#182418] overflow-x-clip">
        {/* Section 5: Section 14 Compliant Methodology & Structural Friction Comparison */}
        <section
          id="simulator"
          className="max-w-5xl mx-auto px-6 py-20 overflow-x-clip"
        >
          <SpotlightCard
            spotlightColor="rgba(223, 242, 100, 0.16)"
            className="!bg-[#F7F7F2] !rounded-[32px] p-8 md:p-12 !border-[#182418]/[0.06]"
          >
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
              {/* Left Column: Structural Cost Arithmetic */}
              <div className="lg:col-span-5">
                <p className="text-xs font-semibold uppercase tracking-[0.06em] text-[#526052]">
                  Structural Friction Audit
                </p>
                <h2 className="font-display text-3xl font-medium tracking-[-0.025em] text-[#182418] mt-2">
                  Arithmetic, not projections.
                </h2>
                <p className="text-sm text-[#6B756B] mt-2 leading-relaxed">
                  Compare known annual expense and tax-friction mechanics on your
                  capital—with zero assumed future market returns.
                </p>

                <div className="mt-6 bg-[#EAECE5] rounded-2xl p-4">
                  <div className="flex items-baseline justify-between gap-3 mb-2">
                    <label
                      htmlFor="goldsand-capital-slider"
                      className="text-xs font-medium text-[#526052]"
                    >
                      Reference portfolio capital
                    </label>
                    <span className="font-sans text-base font-medium text-[#182418] tabular-nums">
                      {formatINR(capital)}
                    </span>
                  </div>

                  <div className="py-3">
                    <input
                      id="goldsand-capital-slider"
                      type="range"
                      min={200_000}
                      max={10_000_000}
                      step={100_000}
                      value={capital}
                      onChange={(e) => setCapital(Number(e.target.value))}
                      style={{
                        background: `linear-gradient(to right, #16A34A 0%, #16A34A ${sliderPct}%, #D4DAD2 ${sliderPct}%, #D4DAD2 100%)`,
                      }}
                      className="w-full h-2 rounded-full appearance-none cursor-pointer accent-[#16A34A] touch-pan-y"
                    />
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-[#6B756B] tabular-nums">
                    <span>₹2L</span>
                    <span>Annual TER spread saved: {formatINR(annualTerSpread)}/yr</span>
                    <span>₹1Cr</span>
                  </div>
                </div>
              </div>

              {/* Right Column: Three Deterministic Structural Comparisons */}
              <div className="lg:col-span-7 space-y-4">
                <div className="rounded-2xl bg-white border border-[#182418]/[0.08] p-5">
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-sm font-semibold text-[#182418]">
                      1. Direct Plan vs. Regular Distributor Plan (TER Drag)
                    </span>
                    <span className="text-xs font-semibold text-[#16A34A] tabular-nums">
                      -{formatINR(annualTerSpread)}/yr drag
                    </span>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-3 text-xs tabular-nums">
                    <div className="rounded-xl bg-[#F7F7F2] p-3">
                      <div className="text-[#6B756B]">Regular Plan (~1.10% TER)</div>
                      <div className="text-base font-semibold text-[#9B4D1A] mt-0.5">
                        {formatINR(regularPlanAnnualFee)} / yr
                      </div>
                    </div>
                    <div className="rounded-xl bg-[#F5FCEB] p-3">
                      <div className="text-[#526052]">Direct Growth (~0.41% TER)</div>
                      <div className="text-base font-semibold text-[#182418] mt-0.5">
                        {formatINR(directPlanAnnualFee)} / yr
                      </div>
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl bg-white border border-[#182418]/[0.08] p-5">
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-sm font-semibold text-[#182418]">
                      2. Cash-Flow Smart SIP vs. Sell-Triggered Rebalancing
                    </span>
                    <span className="text-xs font-semibold text-[#16A34A] tabular-nums">
                      ₹0 STCG on cash-flow buys
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-[#6B756B] leading-relaxed tabular-nums">
                    Directing new SIP inflows to underweight sleeves avoids
                    unnecessary sells inside 12 months. By contrast, a 5% annual
                    sell churn realizing short-term equity gains costs{" "}
                    <span className="font-semibold text-[#182418]">
                      {formatINR(sellChurnTaxCost)}/yr
                    </span>{" "}
                    at the 20% STCG rate, while long-term equity harvesting uses
                    the{" "}
                    <span className="font-semibold text-[#182418]">
                      {formatINR(sec112aExemptionLimit)}/yr
                    </span>{" "}
                    Sec 112A exemption.
                  </p>
                </div>

                <div className="rounded-2xl bg-white border border-[#182418]/[0.08] p-5">
                  <div className="text-sm font-semibold text-[#182418]">
                    3. SEBI RIA Fiduciary &amp; Non-Custodial Guardrails
                  </div>
                  <p className="mt-1.5 text-xs text-[#6B756B] leading-relaxed">
                    Zero distributor commissions, zero lock-ins, and explicit
                    1-tap 2FA client approval on every trade. Past performance
                    may or may not be sustained in future; no future returns are
                    projected or guaranteed.
                  </p>
                </div>
              </div>
            </div>
          </SpotlightCard>
        </section>

        {/* Section 6: "Designed with discipline in mind." 2x2 Trust Grid */}
        <section ref={trustSectionRef} className="max-w-5xl mx-auto px-6 py-28">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12">
            <div className="lg:col-span-4">
              <h2 className="font-display text-3xl md:text-4xl font-medium tracking-[-0.03em] leading-[1.08] text-[#182418]">
                Designed with discipline in mind.
              </h2>
              <p className="mt-4 text-sm sm:text-base text-[#6B756B] leading-relaxed">
                Built on direct Demat rails, transparent rules, and client-first
                custody.
              </p>
            </div>

            <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 gap-x-10 gap-y-10">
              {DISCIPLINE_PILLARS.map((item) => {
                const Icon = item.icon;
                return (
                  <div key={item.title} data-trust-card>
                    <Icon
                      className="h-5 w-5 text-[#182418]"
                      strokeWidth={1.5}
                    />
                    <h3 className="mt-4 font-sans text-lg font-medium text-[#182418]">
                      {item.title}
                    </h3>
                    <p className="mt-1.5 text-sm text-[#6B756B] leading-relaxed">
                      {item.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      </div>
    </MotionConfig>
  );
}

export default WealthSimulatorAndTrust;
