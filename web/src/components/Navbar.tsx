"use client";

import { ArrowRight } from "lucide-react";

const NAV_LINKS = [
  { label: "3 Baskets", href: "#baskets" },
  { label: "Personalized Engine", href: "#studio" },
  { label: "Demat Advantage", href: "#advantage" },
  { label: "FAQ", href: "#faq" },
] as const;

export function Navbar() {
  return (
    <header className="sticky top-0 z-50 w-full bg-[#F7F7F2]/85 backdrop-blur-md border-b border-[#182418]/10">
      <div className="max-w-[1380px] mx-auto px-6 md:px-12 h-16 flex items-center justify-between gap-4">
        <a
          href="#"
          className="inline-flex items-center gap-2.5 text-[#182418] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#182418]/40 rounded-sm"
          aria-label="SikkaWealth Home"
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
            className="shrink-0"
          >
            <rect
              x="2.25"
              y="2.25"
              width="19.5"
              height="19.5"
              rx="5"
              stroke="#182418"
              strokeWidth="1.75"
            />
            <circle cx="12" cy="12" r="4.5" stroke="#182418" strokeWidth="1.75" />
            <circle cx="12" cy="12" r="1.5" fill="#182418" />
          </svg>
          <span className="font-display text-lg font-bold tracking-[-0.03em] text-[#182418]">
            SikkaWealth
          </span>
        </a>

        <nav
          aria-label="Primary Navigation"
          className="hidden md:flex items-center gap-8"
        >
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-[#526052] hover:text-[#182418] transition-colors duration-200 whitespace-nowrap"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <a
          href="#studio"
          className="group inline-flex items-center gap-2 bg-[#182418] text-[#DFF264] rounded-full px-5 py-2.5 text-sm font-medium transition-all duration-150 hover:bg-[#223222] active:scale-[0.98] whitespace-nowrap shrink-0"
        >
          <span>Build My Portfolio</span>
          <span
            aria-hidden="true"
            className="relative inline-flex h-4 w-4 overflow-hidden items-center justify-center"
          >
            <ArrowRight className="h-3.5 w-3.5 transition-transform duration-300 ease-out group-hover:translate-x-4" />
            <ArrowRight className="h-3.5 w-3.5 absolute -translate-x-4 transition-transform duration-300 ease-out group-hover:translate-x-0" />
          </span>
        </a>
      </div>
    </header>
  );
}

export default Navbar;
