"use client";

import { useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { gsap, registerGsap } from "@/lib/gsap";

const BEAT_1_WORDS =
  "Mutual funds pool you with strangers—charging compounding fees while ignoring your tax lots.".split(
    " "
  );

const BEAT_2_WORDS =
  "Cookie-cutter baskets never adapt to your ESOP concentration, downside limit, or horizon.".split(
    " "
  );

const BEAT_3_PREFIX = "Direct Demat, whole shares, and a".split(" ");
const BEAT_3_ACCENT = "1-of-1 engine built around you.".split(" ");

export function ManifestoScroll() {
  const sectionRef = useRef<HTMLElement>(null);
  const beat1Ref = useRef<HTMLDivElement>(null);
  const beat2Ref = useRef<HTMLDivElement>(null);
  const beat3Ref = useRef<HTMLDivElement>(null);

  const [activeBeat, setActiveBeat] = useState<0 | 1 | 2>(0);

  useGSAP(
    () => {
      registerGsap();
      const section = sectionRef.current;
      if (!section) return;

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;

      if (prefersReducedMotion) {
        const allWords = section.querySelectorAll<HTMLElement>("[data-m-word]");
        gsap.set(allWords, { opacity: 1, y: 0 });
        return;
      }

      const words1 = beat1Ref.current?.querySelectorAll<HTMLElement>("[data-m-word]");
      const words2 = beat2Ref.current?.querySelectorAll<HTMLElement>("[data-m-word]");
      const words3 = beat3Ref.current?.querySelectorAll<HTMLElement>("[data-m-word]");

      if (words1) gsap.set(words1, { opacity: 0, y: 24 });
      if (words2) gsap.set(words2, { opacity: 0, y: 24 });
      if (words3) gsap.set(words3, { opacity: 0, y: 24 });

      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: section,
          start: "top top",
          end: "bottom bottom",
          scrub: 0.6,
          onUpdate: (self) => {
            const p = self.progress;
            const next: 0 | 1 | 2 = p < 0.33 ? 0 : p < 0.66 ? 1 : 2;
            setActiveBeat((prev) => (prev === next ? prev : next));
          },
        },
      });

      // Beat 1: 0.00 -> 0.18 in, 0.18 -> 0.25 hold, 0.25 -> 0.33 out
      if (words1 && words1.length > 0 && beat1Ref.current) {
        const w1Stagger = 0.015;
        const w1Dur = Math.max(0.04, 0.18 - w1Stagger * (words1.length - 1));
        tl.fromTo(
          words1,
          { opacity: 0, y: 24 },
          {
            opacity: 1,
            y: 0,
            duration: w1Dur,
            stagger: w1Stagger,
            ease: "power2.out",
          },
          0.0
        );
        tl.to(
          beat1Ref.current,
          {
            opacity: 0,
            y: -28,
            duration: 0.08,
            ease: "power2.in",
          },
          0.25
        );
      }

      // Beat 2: 0.33 -> 0.51 in, 0.51 -> 0.58 hold, 0.58 -> 0.66 out
      if (words2 && words2.length > 0 && beat2Ref.current) {
        const w2Stagger = 0.015;
        const w2Dur = Math.max(0.04, 0.18 - w2Stagger * (words2.length - 1));
        tl.fromTo(
          words2,
          { opacity: 0, y: 24 },
          {
            opacity: 1,
            y: 0,
            duration: w2Dur,
            stagger: w2Stagger,
            ease: "power2.out",
          },
          0.33
        );
        tl.to(
          beat2Ref.current,
          {
            opacity: 0,
            y: -28,
            duration: 0.08,
            ease: "power2.in",
          },
          0.58
        );
      }

      // Beat 3: 0.66 -> 0.86 in, 0.86 -> 1.00 hold
      if (words3 && words3.length > 0) {
        const w3Stagger = 0.018;
        const w3Dur = Math.max(0.04, 0.20 - w3Stagger * (words3.length - 1));
        tl.fromTo(
          words3,
          { opacity: 0, y: 24 },
          {
            opacity: 1,
            y: 0,
            duration: w3Dur,
            stagger: w3Stagger,
            ease: "power2.out",
          },
          0.66
        );
      }

      // Anchor timeline end at 1.00 so 0.86 -> 1.00 holds cleanly
      tl.set({}, {}, 1.0);
    },
    { scope: sectionRef }
  );

  return (
    <section
      ref={sectionRef}
      data-testid="manifesto-scroll-section"
      className="relative bg-[#FFFFFF] h-[280vh] w-full"
    >
      <div className="sticky top-0 h-screen w-full flex items-center justify-center px-6 overflow-hidden">
        {/* Beat 1 */}
        <div
          ref={beat1Ref}
          data-testid="manifesto-beat-1"
          className="absolute inset-0 flex items-center justify-center px-6 pointer-events-none"
        >
          <p className="max-w-3xl mx-auto text-center font-display text-[clamp(2rem,4.4vw,3.6rem)] font-medium tracking-[-0.035em] leading-[1.12] text-[#16230F]">
            {BEAT_1_WORDS.map((word, idx) => (
              <span
                key={idx}
                data-m-word
                className="opacity-0 inline-block mr-[0.26em] will-change-transform"
              >
                {word}
              </span>
            ))}
          </p>
        </div>

        {/* Beat 2 */}
        <div
          ref={beat2Ref}
          data-testid="manifesto-beat-2"
          className="absolute inset-0 flex items-center justify-center px-6 pointer-events-none"
        >
          <p className="max-w-3xl mx-auto text-center font-display text-[clamp(2rem,4.4vw,3.6rem)] font-medium tracking-[-0.035em] leading-[1.12] text-[#16230F]">
            {BEAT_2_WORDS.map((word, idx) => (
              <span
                key={idx}
                data-m-word
                className="opacity-0 inline-block mr-[0.26em] will-change-transform"
              >
                {word}
              </span>
            ))}
          </p>
        </div>

        {/* Beat 3 */}
        <div
          ref={beat3Ref}
          data-testid="manifesto-beat-3"
          className="absolute inset-0 flex items-center justify-center px-6 pointer-events-none"
        >
          <p className="max-w-3xl mx-auto text-center font-display text-[clamp(2rem,4.4vw,3.6rem)] font-medium tracking-[-0.035em] leading-[1.12] text-[#16230F]">
            {BEAT_3_PREFIX.map((word, idx) => (
              <span
                key={`p-${idx}`}
                data-m-word
                className="opacity-0 inline-block mr-[0.26em] will-change-transform"
              >
                {word}
              </span>
            ))}
            {BEAT_3_ACCENT.map((word, idx) => (
              <span
                key={`a-${idx}`}
                data-m-word
                className="opacity-0 inline-block mr-[0.26em] will-change-transform text-[#5F7A1E]"
              >
                {word}
              </span>
            ))}
          </p>
        </div>

        {/* Understated vertical progress indicator */}
        <div
          aria-hidden="true"
          className="hidden sm:flex flex-col gap-2 absolute right-8 top-1/2 -translate-y-1/2"
        >
          {[0, 1, 2].map((idx) => (
            <span
              key={idx}
              className={`w-[3px] h-5 rounded-full transition-colors duration-300 ${
                activeBeat === idx ? "bg-[#16230F]" : "bg-[#16230F]/15"
              }`}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

export default ManifestoScroll;
