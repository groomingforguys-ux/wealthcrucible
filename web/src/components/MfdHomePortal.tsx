"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, RefreshCw, ShieldCheck } from "lucide-react";
import { SikkaLogo } from "@/components/SikkaLogo";
import { FreePortfolioXray } from "@/components/FreePortfolioXray";
import { RevealSection } from "@/components/ui/MotionPrimitives";
import {
  MFD_ARN,
  MFD_BASKETS,
  MFD_NAME,
  MFD_ROLE_LABEL,
} from "@/lib/mfdConfig";

const PROCESS_STEPS = [
  {
    step: "01",
    title: "Complete the 7-question risk profile",
    description:
      "Share your horizon, liquidity needs, and drawdown comfort in two minutes. We map you to one of three curated Regular Growth mutual fund baskets.",
  },
  {
    step: "02",
    title: "Invest directly in your own PAN & folios",
    description:
      "Every mutual fund unit is held directly in your name with the AMC and RTA. ₹0 client advisory fee—distribution is compensated through Regular Plan trail commission.",
  },
  {
    step: "03",
    title: "Periodic drift review & client-approved rebalancing",
    description:
      "When equity or debt weights drift beyond target bands, we send a clear rebalance summary. Nothing moves without your explicit approval.",
  },
];

export function MfdHomePortal() {
  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#182418] selection:bg-[#DFF264] selection:text-[#182418]">
      {/* Selectable AMFI MFD Identity Strip */}
      <div className="border-b border-[#182418]/10 bg-[#182418] text-[#D4DAD2]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-5 py-2 text-[11px] sm:px-8">
          <span className="font-medium text-[#F5FCEB] select-text">
            {MFD_NAME} · {MFD_ROLE_LABEL} · {MFD_ARN}
          </span>
          <Link
            href="/disclosures/"
            className="underline underline-offset-2 text-[#DFF264] hover:text-white"
          >
            AMFI &amp; Commission Disclosures
          </Link>
        </div>
      </div>

      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-[#182418]/10 bg-[#FFFFFF]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <Link href="/" aria-label="Sikka Wealth Home">
            <SikkaLogo />
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-[#4E5C48] md:flex">
            <a href="#baskets" className="transition-colors hover:text-[#182418]">
              Mutual Fund Baskets
            </a>
            <a href="#xray" className="transition-colors hover:text-[#182418]">
              Portfolio X-Ray
            </a>
            <a href="#how-it-works" className="transition-colors hover:text-[#182418]">
              How it works
            </a>
            <Link
              href="/disclosures/"
              className="transition-colors hover:text-[#182418]"
            >
              Disclosures
            </Link>
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              href="/app/"
              className="hidden rounded-full border border-[#182418]/15 px-4 py-2 text-xs font-medium text-[#182418] transition-all hover:bg-[#F7F7F2] active:scale-[0.98] sm:inline-flex"
            >
              Client Desk
            </Link>
            <Link
              href="/onboarding/"
              className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98]"
            >
              <span>Take Risk Profile</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="border-b border-[#182418]/8 bg-[#F5FCEB]">
          <div className="mx-auto grid max-w-6xl grid-cols-1 gap-10 px-5 py-16 sm:px-8 sm:py-24 lg:grid-cols-12 lg:items-end">
            <div className="space-y-6 lg:col-span-8">
              <p className="text-xs font-medium tracking-[0.04em] text-[#4E5C48]">
                {MFD_ROLE_LABEL} · {MFD_ARN}
              </p>

              <h1 className="font-display text-4xl font-semibold leading-[1.08] tracking-[-0.03em] text-[#182418] sm:text-6xl">
                Curated mutual fund baskets, built around your comfort with risk.
              </h1>

              <p className="max-w-[60ch] text-base leading-relaxed text-[#4E5C48] sm:text-lg">
                Three disciplined Regular Growth mutual fund baskets—Conservative,
                Moderate, and Aggressive—matched through a 7-question risk profile,
                with periodic drift review and client-approved rebalancing.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                <a
                  href="#xray"
                  className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-6 py-3.5 text-sm font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98]"
                >
                  <span>Mutual Fund Portfolio Check</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </a>
                <Link
                  href="/onboarding/"
                  className="inline-flex items-center gap-2 rounded-full border border-[#182418]/18 bg-[#FFFFFF] px-6 py-3.5 text-sm font-semibold text-[#182418] transition-all hover:bg-[#F7F7F2] active:scale-[0.98]"
                >
                  Match a Basket
                </Link>
              </div>
            </div>

            <div className="rounded-3xl border border-[#182418]/12 bg-[#FFFFFF] p-6 lg:col-span-4 space-y-4">
              <div className="flex items-start justify-between gap-3 border-b border-[#182418]/10 pb-4">
                <div>
                  <p className="text-xs font-medium text-[#6B756B]">Client Fee</p>
                  <p className="mt-1 font-display text-3xl font-semibold text-[#182418] tabular-nums">
                    ₹0
                  </p>
                </div>
                <ShieldCheck className="h-5 w-5 text-[#182418]" aria-hidden="true" />
              </div>
              <p className="text-xs leading-relaxed text-[#4E5C48]">
                ₹0 client advisory fee. Mutual fund schemes are distributed under
                Regular Growth plans, where trail commission is paid by the AMC.{" "}
                <Link
                  href="/disclosures/"
                  className="font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
                >
                  Commission disclosure
                </Link>
                .
              </p>
            </div>
          </div>
        </section>

        {/* Three Curated Mutual Fund Baskets */}
        <section id="baskets" className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-24">
          <RevealSection className="space-y-10">
            <div className="flex flex-col justify-between gap-4 border-b border-[#182418]/10 pb-6 md:flex-row md:items-end">
              <div className="space-y-2">
                <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  Three Mutual Fund Baskets
                </h2>
                <p className="max-w-[60ch] text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                  Strictly mutual funds in Regular Growth plans. Matched to your
                  profile and monitored for allocation drift.
                </p>
              </div>
              <Link
                href="/onboarding/"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
              >
                <span>Take the 7-question risk profile</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
              {MFD_BASKETS.map((basket) => {
                const isFeatured = basket.id === "moderate";
                return (
                  <article
                    key={basket.id}
                    className={`flex flex-col justify-between rounded-3xl border p-6 sm:p-7 ${
                      isFeatured
                        ? "border-[#182418] bg-[#182418] text-white"
                        : "border-[#182418]/12 bg-[#F7F7F2] text-[#182418]"
                    }`}
                  >
                    <div className="space-y-5">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <h3 className="font-display text-2xl font-semibold tracking-[-0.02em]">
                            {basket.name}
                          </h3>
                          <p
                            className={`mt-1 text-xs font-medium ${
                              isFeatured ? "text-[#DFF264]" : "text-[#C68B4B]"
                            }`}
                          >
                            {basket.planLabel}
                          </p>
                        </div>
                        <span
                          className={`text-xs font-medium tabular-nums ${
                            isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                          }`}
                        >
                          {basket.horizon}
                        </span>
                      </div>

                      <p
                        className={`text-sm leading-relaxed ${
                          isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                        }`}
                      >
                        {basket.description}
                      </p>

                      <div
                        className={`space-y-2.5 border-t pt-4 ${
                          isFeatured ? "border-white/15" : "border-[#182418]/10"
                        }`}
                      >
                        {basket.allocation.map((item) => (
                          <div
                            key={item.label}
                            className="flex items-center justify-between gap-3 text-xs"
                          >
                            <span
                              className={
                                isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                              }
                            >
                              {item.label}
                            </span>
                            <span className="font-semibold tabular-nums">
                              {item.pct}%
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div
                      className={`mt-6 flex items-center justify-between gap-3 border-t pt-4 ${
                        isFeatured ? "border-white/15" : "border-[#182418]/10"
                      }`}
                    >
                      <span
                        className={`inline-flex items-center gap-1.5 text-xs ${
                          isFeatured ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                        }`}
                      >
                        <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{basket.rebalanceCadence}</span>
                      </span>
                      <Link
                        href="/onboarding/"
                        className={`inline-flex items-center gap-1 text-xs font-semibold underline underline-offset-4 ${
                          isFeatured
                            ? "text-[#DFF264] hover:text-white"
                            : "text-[#182418] hover:text-[#4E5C48]"
                        }`}
                      >
                        <span>Check fit</span>
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>
          </RevealSection>
        </section>

        {/* Mutual Fund Portfolio Check (MFD Mode) */}
        <section
          id="xray"
          className="border-y border-[#182418]/10 bg-[#F7F7F2] py-16 sm:py-24"
        >
          <div className="mx-auto max-w-5xl px-5 sm:px-8">
            <RevealSection className="space-y-8">
              <div className="space-y-2">
                <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                  Mutual Fund Portfolio Check
                </h2>
                <p className="max-w-[65ch] text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                  Upload your CAMS, KFintech, or MFCentral Summary CAS PDF to view
                  total portfolio value, active schemes, duplicate folios,
                  asset-class skew, and overlap observations. Processed strictly in
                  memory—your PDF and password are never stored.
                </p>
              </div>

              <div className="rounded-3xl border border-[#182418]/12 bg-[#FFFFFF] p-5 sm:p-8">
                <FreePortfolioXray mode="mfd" />
              </div>
            </RevealSection>
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-24">
          <RevealSection className="space-y-10">
            <div className="space-y-2">
              <h2 className="font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
                Calm, client-approved execution
              </h2>
              <p className="max-w-[60ch] text-sm leading-relaxed text-[#4E5C48] sm:text-base">
                Every allocation change requires your approval. Holdings stay
                directly in your own PAN with the AMC and RTA.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
              {PROCESS_STEPS.map((item) => (
                <div
                  key={item.step}
                  className="rounded-3xl border border-[#182418]/10 bg-[#FFFFFF] p-6 space-y-3"
                >
                  <span className="font-display text-lg font-semibold text-[#C68B4B] tabular-nums">
                    {item.step}
                  </span>
                  <h3 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
                    {item.title}
                  </h3>
                  <p className="text-sm leading-relaxed text-[#4E5C48]">
                    {item.description}
                  </p>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-[#182418]/12 bg-[#F5FCEB] p-6 sm:p-8">
              <div className="space-y-1">
                <p className="inline-flex items-center gap-2 text-sm font-semibold text-[#182418]">
                  <CheckCircle2 className="h-4 w-4 text-[#182418]" aria-hidden="true" />
                  <span>Ready to check which basket fits your profile?</span>
                </p>
                <p className="text-xs text-[#4E5C48]">
                  Takes under two minutes. ₹0 client advisory fee.
                </p>
              </div>
              <Link
                href="/onboarding/"
                className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-6 py-3 text-sm font-semibold text-[#DFF264] transition-all hover:bg-[#243A24] active:scale-[0.98]"
              >
                <span>Start 7-Question Risk Profile</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </RevealSection>
        </section>
      </main>

      {/* AMFI-Compliant Footer */}
      <footer className="border-t border-[#182418]/10 bg-[#182418] text-[#D4DAD2]">
        <div className="mx-auto max-w-6xl space-y-8 px-5 py-12 sm:px-8">
          <div className="flex flex-col justify-between gap-6 md:flex-row md:items-start">
            <div className="space-y-2.5">
              <SikkaLogo darkSurface />
              <p className="text-xs leading-relaxed text-[#9AA69A]">
                {MFD_NAME} · {MFD_ROLE_LABEL} · {MFD_ARN}
              </p>
              <p className="text-xs text-[#D4DAD2]">
                ₹0 client advisory fee. Distributed under Regular Plans.
              </p>
            </div>

            <div className="flex flex-wrap gap-6 text-xs font-medium text-[#D4DAD2]">
              <Link href="/onboarding/" className="hover:text-[#DFF264]">
                Risk Profile
              </Link>
              <a href="#baskets" className="hover:text-[#DFF264]">
                Mutual Fund Baskets
              </a>
              <a href="#xray" className="hover:text-[#DFF264]">
                Portfolio X-Ray
              </a>
              <Link href="/disclosures/" className="hover:text-[#DFF264]">
                Commission &amp; AMFI Disclosures
              </Link>
            </div>
          </div>

          <p className="border-t border-white/12 pt-6 text-[11px] leading-relaxed text-[#9AA69A]">
            Mutual Fund investments are subject to market risks, read all scheme
            related documents carefully. {MFD_NAME} acts as an {MFD_ROLE_LABEL} ({MFD_ARN})
            and distributes Mutual Fund schemes under Regular Growth plans with ₹0
            client advisory fee. Trail commissions are paid by Asset Management
            Companies (AMCs) as per applicable scheme offer documents. Past
            performance is not indicative of future results.
          </p>
        </div>
      </footer>
    </div>
  );
}
