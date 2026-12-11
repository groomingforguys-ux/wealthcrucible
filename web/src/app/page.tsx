"use client";

import { useEffect } from "react";
import GlobeFaqFooter from "@/components/sections/GlobeFaqFooter";
import HeroSection from "@/components/sections/HeroSection";
import PillarGridAndComparison from "@/components/sections/PillarGridAndComparison";
import WealthSimulatorAndTrust from "@/components/sections/WealthSimulatorAndTrust";
import PersonalizedStudio from "@/components/sections/PersonalizedStudio";
import BasketPerformance from "@/components/sections/BasketPerformance";
import { registerGsap, ScrollTrigger } from "@/lib/gsap";

export default function HomePage() {
  useEffect(() => {
    registerGsap();

    let cancelled = false;

    if (typeof document !== "undefined" && document.fonts?.ready) {
      document.fonts.ready.then(() => {
        if (!cancelled) {
          ScrollTrigger.refresh();
        }
      });
    } else {
      ScrollTrigger.refresh();
    }

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="min-h-screen bg-[#FFFFFF] text-[#182418] overflow-x-clip">
      <HeroSection />
      <PillarGridAndComparison />
      <WealthSimulatorAndTrust />
      <PersonalizedStudio />
      <BasketPerformance />
      <GlobeFaqFooter />
    </main>
  );
}
