"use client";

import { useState } from "react";
import Link from "next/link";
import SikkaLogo from "@/components/SikkaLogo";
import { GoogleInviteButton } from "@/components/GoogleInviteButton";

const BASKETS = [
  {
    id: "aggressive",
    badge: "Long-Term Growth",
    title: "Aggressive",
    mix: "100% Equity Mutual Funds (Direct Growth)",
    horizon: "5+ year horizon",
    accentBg: "bg-[#F5FCEB]",
    accentBorder: "border-[#182418]/12",
    dotColor: "bg-[#16A34A]",
    summary:
      "Built for long-term wealth creation. Pairs steady core flexi-cap funds with focused small-cap growth—without you having to chase market trends.",
    highlights: [
      "70% core quality & flexi-cap funds",
      "30% satellite small-cap growth funds",
      "Zero-commission Direct Growth plans only",
    ],
  },
  {
    id: "balanced",
    badge: "Most Popular · All-Weather",
    title: "Balanced",
    mix: "~50% Equity · 50% Gold, REITs & Stability",
    horizon: "3–5+ year horizon",
    accentBg: "bg-[#182418] text-white",
    accentBorder: "border-[#182418]",
    dotColor: "bg-[#DFF264]",
    dark: true,
    summary:
      "Built to grow smoothly through every market cycle. Balances equity growth with gold, silver, real-estate trusts, and low-volatility income funds.",
    highlights: [
      "50% diversified equity funds for compounding",
      "35% gold, silver & REITs to cushion downturns",
      "15% low-volatility arbitrage & income buffer",
    ],
  },
  {
    id: "conservative",
    badge: "Stability First",
    title: "Conservative",
    mix: "~30% Equity · 70% Arbitrage, Gold & Real Assets",
    horizon: "2–4 year horizon",
    accentBg: "bg-[#F7F7F2]",
    accentBorder: "border-[#182418]/12",
    dotColor: "bg-[#8C9A2E]",
    summary:
      "Built to protect what you have earned while aiming to beat traditional fixed deposits—keeping volatility low and your money liquid.",
    highlights: [
      "30% steady dividend & flexi-cap equity",
      "32.5% low-risk arbitrage & income funds",
      "37.5% gold, REITs & infrastructure yield",
    ],
  },
];

const STEPS = [
  {
    num: "01",
    title: "Request your invitation in one click",
    desc: "Continue with your Google account—nothing more. No long questionnaires or sales calls before you are ready.",
  },
  {
    num: "02",
    title: "We map a plan around your goals",
    desc: "When your invite opens, we look at your timeline, comfort with ups and downs, and what you already own to tailor your mix across our three baskets.",
  },
  {
    num: "03",
    title: "Invest in your own account, on your terms",
    desc: "Every rupee stays in your own Demat and Direct Mutual Fund accounts under your own name. Whenever a rebalance makes sense, you review and approve it in one tap.",
  },
];

const TRUST_PILLARS = [
  {
    title: "Your money stays in your own name",
    desc: "Sikka never pools or holds client funds. Every mutual fund unit and share sits directly in your own account.",
  },
  {
    title: "Zero commissions. Zero product pushing.",
    desc: "We never earn distributor commissions or kickbacks from fund houses. Every recommendation uses zero-commission Direct plans.",
  },
  {
    title: "You approve every single move",
    desc: "Nothing is bought or sold behind your back, and there are no lock-ins. Your portfolio stays 100% under your control.",
  },
  {
    title: "Plain English, not financial jargon",
    desc: "One clear view of what you own, where your funds overlap, what fees you are paying, and what to do next.",
  },
];

const FAQS = [
  {
    q: "Why is Sikka Wealth invitation-only right now?",
    a: "We are onboarding early members in small batches so our team can personally walk each investor through their portfolio check-in and app setup.",
  },
  {
    q: "What happens after I continue with Google?",
    a: "Your verified name and Google email go straight to our advisory desk. As soon as your batch opens, we will email you with your personal invite and app access link.",
  },
  {
    q: "Do I have to sell my existing mutual funds or stocks?",
    a: "No. Once invited, we review what you already hold—spotting overlap, hidden regular-plan commissions, and gaps—and build your personalized plan around your existing holdings.",
  },
  {
    q: "Does Sikka ever hold my money or securities?",
    a: "Never. All investments stay directly in your own Demat and Direct Mutual Fund accounts under your own PAN.",
  },
];

export function InvitationPortal() {
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#182418] selection:bg-[#DFF264] selection:text-[#182418]">
      {/* Minimal Sticky Header */}
      <header className="sticky top-0 z-40 border-b border-[#182418]/8 bg-[#FFFFFF]/90 backdrop-blur-md">
        <div className="mx-auto flex h-18 max-w-6xl items-center justify-between px-5 sm:px-8">
          <Link
            href="/"
            className="flex items-center gap-2.5 focus:outline-none"
            aria-label="Sikka Wealth Home"
          >
            <SikkaLogo />
          </Link>

          <nav
            aria-label="Primary"
            className="hidden md:flex items-center gap-8 text-sm font-medium text-[#4E5C48]"
          >
            <a
              href="#baskets"
              className="hover:text-[#182418] transition-colors"
            >
              The 3 Baskets
            </a>
            <a
              href="#how-it-works"
              className="hover:text-[#182418] transition-colors"
            >
              How It Works
            </a>
            <a href="#trust" className="hover:text-[#182418] transition-colors">
              Why Trust Us
            </a>
          </nav>

          <a
            href="#request-invite"
            className="inline-flex items-center justify-center rounded-full bg-[#182418] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#243A24]"
          >
            Request Invitation
          </a>
        </div>
      </header>

      <main>
        {/* Hero Section */}
        <section
          id="request-invite"
          className="relative overflow-hidden border-b border-[#182418]/8 bg-gradient-to-b from-[#F5FCEB]/70 via-[#FFFFFF] to-[#FFFFFF]"
        >
          <div className="mx-auto grid max-w-6xl grid-cols-1 gap-12 px-5 py-16 sm:px-8 sm:py-24 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7 space-y-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#182418]/12 bg-white px-3.5 py-1.5 text-xs font-semibold tracking-wide text-[#182418]">
                <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                INVITATION-ONLY EARLY ACCESS
              </div>

              <h1 className="text-4xl font-semibold tracking-tight text-[#182418] sm:text-5xl lg:text-[54px] lg:leading-[1.08]">
                Your personal wealth office—built around your goals.
              </h1>

              <p className="max-w-xl text-base leading-relaxed text-[#4E5C48] sm:text-lg">
                You service your car every six months. When did your investments
                last get a real check-up? Sikka gives you one clear plan built
                from three disciplined baskets—personalized around you, held in
                your own account, with zero commissions.
              </p>

              <div className="pt-1 space-y-3">
                <GoogleInviteButton variant="light" />
                <p className="text-xs text-[#6B756B]">
                  One tap with your Google account—nothing more. Our team will
                  reach out directly when your early-access invite is ready.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-2 text-xs font-medium text-[#4E5C48]">
                <span className="inline-flex items-center gap-1.5">
                  <span className="text-[#16A34A]">✓</span> Money stays in your
                  own account
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="text-[#16A34A]">✓</span> Zero hidden
                  commissions
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="text-[#16A34A]">✓</span> You approve every
                  action
                </span>
              </div>
            </div>

            {/* Calm Editorial Right Card */}
            <div className="lg:col-span-5">
              <div className="rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 shadow-[0_18px_50px_rgba(24,36,24,0.06)]">
                <div className="flex items-center justify-between border-b border-[#182418]/8 pb-4">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-[#5F7A1E]">
                      Inside Sikka Wealth
                    </p>
                    <p className="mt-1 text-lg font-semibold text-[#182418]">
                      What you get once invited
                    </p>
                  </div>
                  <span className="rounded-full bg-[#F5FCEB] px-3 py-1 text-xs font-semibold text-[#182418]">
                    App Access
                  </span>
                </div>

                <ul className="mt-5 space-y-4">
                  <li className="flex items-start gap-3.5">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#182418] text-xs font-semibold text-[#DFF264]">
                      1
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-[#182418]">
                        One clear view of your financial life
                      </p>
                      <p className="mt-0.5 text-xs leading-relaxed text-[#4E5C48]">
                        See what you own, where your funds overlap, what hidden
                        fees you pay, and what action to take next.
                      </p>
                    </div>
                  </li>

                  <li className="flex items-start gap-3.5">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#182418] text-xs font-semibold text-[#DFF264]">
                      2
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-[#182418]">
                        Three core baskets, tailored to you
                      </p>
                      <p className="mt-0.5 text-xs leading-relaxed text-[#4E5C48]">
                        Aggressive, Balanced, or Conservative—or a personalized
                        blend shaped around your goals and existing holdings.
                      </p>
                    </div>
                  </li>

                  <li className="flex items-start gap-3.5">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#182418] text-xs font-semibold text-[#DFF264]">
                      3
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-[#182418]">
                        Calm, ongoing check-ins
                      </p>
                      <p className="mt-0.5 text-xs leading-relaxed text-[#4E5C48]">
                        We watch your portfolio as markets move and alert you
                        only when a rebalance or tax check-up genuinely helps.
                      </p>
                    </div>
                  </li>
                </ul>

                <div className="mt-6 rounded-2xl bg-[#F5FCEB] px-4 py-3.5 text-xs leading-relaxed text-[#182418]">
                  <span className="font-semibold">No jargon, no pressure:</span>{" "}
                  You stay in full control inside your own Demat and Direct
                  Mutual Fund accounts.
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* The 3 Baskets Section */}
        <section id="baskets" className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5F7A1E]">
              The 3 Core Baskets
            </p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight text-[#182418] sm:text-4xl">
              Three disciplined portfolios. Personalized around you.
            </h2>
            <p className="mt-3 text-base leading-relaxed text-[#4E5C48]">
              Instead of handing you a confusing list of 500 funds, we start
              with three thoughtfully built portfolios—and adapt them to your
              goals, timeline, and existing investments.
            </p>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-3">
            {BASKETS.map((basket) => (
              <div
                key={basket.id}
                className={`flex flex-col justify-between rounded-3xl border p-7 transition-transform duration-200 hover:-translate-y-0.5 ${basket.accentBg} ${basket.accentBorder}`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${
                        basket.dark
                          ? "bg-[#243A24] text-[#DFF264]"
                          : "bg-white text-[#182418] border border-[#182418]/10"
                      }`}
                    >
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${basket.dotColor}`}
                      />
                      {basket.badge}
                    </span>
                    <span
                      className={`text-xs font-medium ${
                        basket.dark ? "text-[#D4DAD2]" : "text-[#6B756B]"
                      }`}
                    >
                      {basket.horizon}
                    </span>
                  </div>

                  <h3 className="mt-5 text-2xl font-semibold">
                    {basket.title}
                  </h3>
                  <p
                    className={`mt-1 text-xs font-medium ${
                      basket.dark ? "text-[#DFF264]" : "text-[#5F7A1E]"
                    }`}
                  >
                    {basket.mix}
                  </p>

                  <p
                    className={`mt-4 text-sm leading-relaxed ${
                      basket.dark ? "text-[#D4DAD2]" : "text-[#4E5C48]"
                    }`}
                  >
                    {basket.summary}
                  </p>

                  <ul className="mt-6 space-y-2.5 border-t border-current/10 pt-5 text-sm">
                    {basket.highlights.map((item) => (
                      <li key={item} className="flex items-start gap-2.5">
                        <span
                          className={`mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${basket.dotColor}`}
                        />
                        <span
                          className={
                            basket.dark ? "text-[#F5FCEB]" : "text-[#182418]"
                          }
                        >
                          {item}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-7 pt-2">
                  <a
                    href="#request-invite"
                    className={`inline-flex items-center gap-1.5 text-sm font-semibold transition-opacity hover:opacity-80 ${
                      basket.dark ? "text-[#DFF264]" : "text-[#182418]"
                    }`}
                  >
                    Request invitation to explore →
                  </a>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-8 rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] px-6 py-4 text-sm text-[#4E5C48]">
            <span className="font-semibold text-[#182418]">
              Not a one-size-fits-all template:
            </span>{" "}
            Once invited, we can blend these baskets around your personal goals,
            tax situation, and any mutual funds or stocks you already hold.
          </div>
        </section>

        {/* How It Works */}
        <section
          id="how-it-works"
          className="border-y border-[#182418]/8 bg-[#F7F7F2]/70"
        >
          <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#5F7A1E]">
                How Sikka Functions
              </p>
              <h2 className="mt-2 text-3xl font-semibold tracking-tight text-[#182418] sm:text-4xl">
                Simple from day one.
              </h2>
              <p className="mt-3 text-base leading-relaxed text-[#4E5C48]">
                No jargon, no pushy relationship managers, and no handing over
                custody of your money.
              </p>
            </div>

            <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
              {STEPS.map((step) => (
                <div
                  key={step.num}
                  className="rounded-3xl border border-[#182418]/10 bg-white p-7"
                >
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#F5FCEB] text-xs font-bold text-[#182418] border border-[#182418]/10">
                    {step.num}
                  </span>
                  <h3 className="mt-5 text-lg font-semibold text-[#182418]">
                    {step.title}
                  </h3>
                  <p className="mt-2.5 text-sm leading-relaxed text-[#4E5C48]">
                    {step.desc}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Built for Trust */}
        <section id="trust" className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5F7A1E]">
              Why Trust Sikka
            </p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight text-[#182418] sm:text-4xl">
              The process is ours. The investments are yours.
            </h2>
            <p className="mt-3 text-base leading-relaxed text-[#4E5C48]">
              Most portfolios quietly lose returns to hidden regular-plan
              commissions, overlapping funds, and neglect. We built Sikka to put
              transparency and your control first.
            </p>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2">
            {TRUST_PILLARS.map((pillar) => (
              <div
                key={pillar.title}
                className="rounded-3xl border border-[#182418]/10 bg-[#FFFFFF] p-7 hover:border-[#182418]/25 transition-colors"
              >
                <div className="h-2.5 w-2.5 rounded-full bg-[#DFF264] ring-4 ring-[#182418]" />
                <h3 className="mt-5 text-lg font-semibold text-[#182418]">
                  {pillar.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[#4E5C48]">
                  {pillar.desc}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Short FAQ */}
        <section className="mx-auto max-w-4xl px-5 pb-20 sm:px-8">
          <div className="text-center">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5F7A1E]">
              Questions
            </p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight text-[#182418] sm:text-3xl">
              Clear answers, no fine print.
            </h2>
          </div>

          <div className="mt-8 divide-y divide-[#182418]/10 rounded-3xl border border-[#182418]/10 bg-white">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div key={item.q} className="px-6 py-5">
                  <button
                    type="button"
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    className="flex w-full items-center justify-between gap-4 text-left cursor-pointer"
                  >
                    <span className="text-sm font-semibold text-[#182418] sm:text-base">
                      {item.q}
                    </span>
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#F7F7F2] text-sm font-semibold text-[#182418]">
                      {isOpen ? "−" : "+"}
                    </span>
                  </button>
                  {isOpen && (
                    <p className="mt-3 text-sm leading-relaxed text-[#4E5C48]">
                      {item.a}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* Closing Invitation CTA */}
        <section className="mx-auto max-w-6xl px-5 pb-20 sm:px-8">
          <div className="rounded-3xl bg-[#182418] px-7 py-12 text-white sm:px-12 sm:py-16">
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-7 space-y-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#DFF264]">
                  Early Access Invitations
                </p>
                <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                  Ready for calmer, clearer investing?
                </h2>
                <p className="max-w-xl text-sm leading-relaxed text-[#D4DAD2] sm:text-base">
                  Request your invitation in one tap with Google. We onboard new
                  members in batches and will email you directly with your
                  personal invite to the Sikka app.
                </p>
              </div>
              <div className="lg:col-span-5 lg:flex lg:justify-end">
                <GoogleInviteButton variant="dark" compact />
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Clean Footer */}
      <footer className="border-t border-[#182418]/10 bg-[#F7F7F2]/60">
        <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-2">
              <SikkaLogo />
              <p className="text-xs text-[#6B756B]">
                The process is ours. The investments are yours.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-6 text-xs font-medium text-[#4E5C48]">
              <Link
                href="/disclosures"
                className="hover:text-[#182418] transition-colors"
              >
                Disclosures
              </Link>
              <a
                href="mailto:support@sikkawealth.in"
                className="hover:text-[#182418] transition-colors"
              >
                support@sikkawealth.in
              </a>
            </div>
          </div>

          <div className="mt-6 border-t border-[#182418]/8 pt-5 text-[11px] leading-relaxed text-[#6B756B]">
            <p>
              Sikka Wealth is currently in invitation-only early access.
              Information on this site is for general educational awareness and
              early-access registration only and does not constitute
              personalized investment advice or a solicitation to buy or sell
              any security. Mutual fund and equity investments are subject to
              market risks; please read all scheme-related documents carefully.
            </p>
            <p className="mt-2">
              © {new Date().getFullYear()} Sikka Wealth. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
