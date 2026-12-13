"use client";

import { useEffect, useState } from "react";
import GlobeFaqFooter from "@/components/sections/GlobeFaqFooter";
import HeroSection from "@/components/sections/HeroSection";
import PillarGridAndComparison from "@/components/sections/PillarGridAndComparison";
import WealthSimulatorAndTrust from "@/components/sections/WealthSimulatorAndTrust";
import PersonalizedStudio from "@/components/sections/PersonalizedStudio";
import BasketPerformance from "@/components/sections/BasketPerformance";
import { PreLaunchWaitlistGate } from "@/components/PreLaunchWaitlistGate";
import { registerGsap, ScrollTrigger } from "@/lib/gsap";

const WAITLIST_ENABLED = process.env.NEXT_PUBLIC_WAITLIST_MODE === "true";
const DEMO_KEY = (process.env.NEXT_PUBLIC_DEMO_KEY || "").trim();
const DEMO_STORAGE_KEY = "sikka_demo_unlocked";

export default function HomePage() {
  const [demoUnlocked, setDemoUnlocked] = useState<boolean>(!WAITLIST_ENABLED);

  useEffect(() => {
    if (!WAITLIST_ENABLED) {
      setDemoUnlocked(true);
      return;
    }
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    const providedDemo = (params.get("demo") || "").trim();
    if (DEMO_KEY && providedDemo === DEMO_KEY) {
      window.sessionStorage.setItem(DEMO_STORAGE_KEY, "true");
      setDemoUnlocked(true);
      return;
    }
    if (window.sessionStorage.getItem(DEMO_STORAGE_KEY) === "true") {
      setDemoUnlocked(true);
    }
  }, []);

  useEffect(() => {
    if (!demoUnlocked) return;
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
  }, [demoUnlocked]);

  if (WAITLIST_ENABLED && !demoUnlocked) {
    return <PreLaunchWaitlistGate />;
  }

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
