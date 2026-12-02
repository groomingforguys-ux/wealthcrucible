"use client";

import gsap from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { Flip } from "gsap/Flip";
import { MorphSVGPlugin } from "gsap/MorphSVGPlugin";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

let isRegistered = false;

/**
 * Registers core GSAP plugins once on the client.
 */
export function registerGsap(): void {
  if (typeof window === "undefined" || isRegistered) return;
  gsap.registerPlugin(
    ScrollTrigger,
    SplitText,
    Flip,
    MorphSVGPlugin,
    DrawSVGPlugin
  );
  isRegistered = true;
}

export { DrawSVGPlugin, Flip, gsap, MorphSVGPlugin, ScrollTrigger, SplitText };
