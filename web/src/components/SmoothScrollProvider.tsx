"use client";

import Lenis from "lenis";
import { type ReactNode, useEffect } from "react";
import { gsap, registerGsap, ScrollTrigger } from "@/lib/gsap";

declare global {
  interface Window {
    __sikkaLenis?: Lenis;
  }
}

interface SmoothScrollProviderProps {
  children: ReactNode;
}

/**
 * Provides weighted Lenis smooth scrolling synchronized with GSAP ticker and ScrollTrigger.
 * Exposes window.__sikkaLenis so modals can pause background scrolling cleanly.
 */
export function SmoothScrollProvider({ children }: SmoothScrollProviderProps) {
  useEffect(() => {
    registerGsap();

    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    if (prefersReducedMotion) {
      return;
    }

    const lenis = new Lenis({
      lerp: 0.07,
      wheelMultiplier: 0.85,
      smoothWheel: true,
    });
    window.__sikkaLenis = lenis;

    lenis.on("scroll", ScrollTrigger.update);

    const updateLenis = (time: number) => {
      lenis.raf(time * 1000);
    };

    gsap.ticker.add(updateLenis);
    gsap.ticker.lagSmoothing(0);

    return () => {
      gsap.ticker.remove(updateLenis);
      delete window.__sikkaLenis;
      lenis.destroy();
    };
  }, []);

  return <>{children}</>;
}
