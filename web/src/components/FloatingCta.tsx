"use client";

import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";

export default function FloatingCta() {
  const [inStudio, setInStudio] = useState(false);
  const [inBaskets, setInBaskets] = useState(false);
  const [inFaq, setInFaq] = useState(false);

  useEffect(() => {
    const observers: IntersectionObserver[] = [];

    const observeSection = (
      id: string,
      onChange: (intersecting: boolean) => void,
      options: IntersectionObserverInit
    ) => {
      const el = document.getElementById(id);
      if (!el) return;
      const obs = new IntersectionObserver((entries) => {
        const entry = entries[0];
        if (entry) {
          onChange(entry.isIntersecting);
        }
      }, options);
      obs.observe(el);
      observers.push(obs);
    };

    observeSection("baskets", setInBaskets, {
      root: null,
      threshold: 0.01,
    });
    observeSection("studio", setInStudio, {
      root: null,
      threshold: 0.04,
      rootMargin: "-8% 0px -8% 0px",
    });
    observeSection("faq", setInFaq, {
      root: null,
      threshold: 0.02,
      rootMargin: "0px 0px -24px 0px",
    });

    return () => {
      observers.forEach((obs) => obs.disconnect());
    };
  }, []);

  const isVisible = inStudio && !inBaskets && !inFaq;

  return (
    <div
      className={`fixed bottom-6 left-1/2 -translate-x-1/2 z-50 transition-all duration-300 ease-out ${
        isVisible
          ? "opacity-100 translate-y-0 pointer-events-auto"
          : "opacity-0 translate-y-2 pointer-events-none"
      }`}
      aria-hidden={!isVisible}
    >
      <div className="bg-[#182418]/95 backdrop-blur-md border border-[#DFF264]/25 rounded-full pl-4 pr-1.5 py-1.5 shadow-2xl flex items-center gap-3">
        <div className="flex items-center gap-2 whitespace-nowrap">
          <svg
            width="16"
            height="16"
            viewBox="0 0 20 20"
            fill="none"
            aria-hidden="true"
            className="shrink-0"
          >
            <rect
              x="2"
              y="2"
              width="16"
              height="16"
              rx="4"
              stroke="#DFF264"
              strokeWidth="1.75"
            />
            <path
              d="M6.5 13.5L13.5 6.5M8.5 6.5H13.5V11.5"
              stroke="#FFFFFF"
              strokeWidth="1.75"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          <span className="text-xs font-medium text-[#B4C0B4]">
            Direct Demat Wealth
          </span>
        </div>

        <a
          href="#studio"
          tabIndex={isVisible ? 0 : -1}
          className="group inline-flex items-center gap-2 rounded-full bg-[#DFF264] text-[#182418] px-4 py-2 text-xs sm:text-sm font-medium whitespace-nowrap transition-all duration-200 hover:bg-[#e8f686] active:scale-[0.98]"
        >
          <span>Build My Portfolio</span>
          <span
            aria-hidden="true"
            className="relative inline-flex h-4 w-4 overflow-hidden"
          >
            <ArrowRight className="h-4 w-4 transition-transform duration-300 ease-out group-hover:translate-x-full" />
            <ArrowRight className="absolute inset-0 h-4 w-4 -translate-x-full transition-transform duration-300 ease-out group-hover:translate-x-0" />
          </span>
        </a>
      </div>
    </div>
  );
}
