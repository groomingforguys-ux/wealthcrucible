"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import SikkaLogo from "@/components/SikkaLogo";
import { useSikkaAppState } from "@/lib/sikkaAppStore";

interface NavItem {
  href: string;
  label: string;
  shortLabel: string;
  badge?: string;
  icon: (active: boolean) => ReactNode;
}

const NAV_ITEMS: NavItem[] = [
  {
    href: "/app",
    label: "Daily Pulse",
    shortLabel: "Home",
    icon: (active) => (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5.5v-6.5h-5V21H4a1 1 0 0 1-1-1v-9.5Z"
          stroke="currentColor"
          strokeWidth={active ? "2" : "1.6"}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    href: "/app/xray",
    label: "Portfolio X-Ray",
    shortLabel: "X-Ray",
    icon: (active) => (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M10.5 4.5a6 6 0 1 0 0 12 6 6 0 0 0 0-12ZM20 20l-4.2-4.2"
          stroke="currentColor"
          strokeWidth={active ? "2" : "1.6"}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    href: "/app/baskets",
    label: "My Plan & Baskets",
    shortLabel: "Plan",
    icon: (active) => (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M12 3a9 9 0 1 0 9 9h-9V3Z"
          stroke="currentColor"
          strokeWidth={active ? "2" : "1.6"}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M15 3.5A9 9 0 0 1 20.5 9H15V3.5Z"
          stroke="currentColor"
          strokeWidth={active ? "2" : "1.6"}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    href: "/app/actions",
    label: "Rebalance & Tax",
    shortLabel: "Actions",
    icon: (active) => (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M7 16V4m0 0-3 3m3-3 3 3M17 8v12m0 0-3-3m3 3 3-3"
          stroke="currentColor"
          strokeWidth={active ? "2" : "1.6"}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
  {
    href: "/app/family",
    label: "Family & Account",
    shortLabel: "Family",
    icon: (active) => (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M16 19v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 17.5V19M10 10a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7ZM20 19v-1.5a3.5 3.5 0 0 0-2.5-3.35M15.5 3.15a3.5 3.5 0 0 1 0 6.7"
          stroke="currentColor"
          strokeWidth={active ? "2" : "1.6"}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
  },
];

export function AppShell({
  title,
  subtitle,
  rightAction,
  children,
}: {
  title: string;
  subtitle?: string;
  rightAction?: ReactNode;
  children: ReactNode;
}) {
  const pathname = usePathname();
  const { state } = useSikkaAppState();

  const pendingActions =
    (state.rebalanceApprovedAt ? 0 : 1) +
    (state.taxHarvestQueued ? 0 : 1);

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#182418] selection:bg-[#DFF264] selection:text-[#182418] flex flex-col lg:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-[#182418]/10 bg-[#F7F7F2]/80 px-5 py-6 justify-between">
        <div className="space-y-8">
          <div className="flex items-center justify-between">
            <Link href="/" aria-label="Sikka Wealth Home">
              <SikkaLogo />
            </Link>
          </div>

          <nav aria-label="App Navigation" className="space-y-1.5">
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/app"
                  ? pathname === "/app" || pathname === "/app/"
                  : pathname?.startsWith(item.href);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center justify-between rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                    active
                      ? "bg-[#182418] text-[#DFF264] shadow-sm"
                      : "text-[#4E5C48] hover:bg-[#ECEEE7] hover:text-[#182418]"
                  }`}
                >
                  <span className="flex items-center gap-3">
                    {item.icon(Boolean(active))}
                    <span>{item.label}</span>
                  </span>
                  {item.href === "/app/actions" && pendingActions > 0 && (
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums ${
                        active
                          ? "bg-[#DFF264] text-[#182418]"
                          : "bg-[#182418] text-[#DFF264]"
                      }`}
                    >
                      {pendingActions}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="space-y-3 border-t border-[#182418]/10 pt-5">
          <div className="rounded-2xl border border-[#182418]/10 bg-white p-3.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#182418]">
                {state.userName || "Investor"}
              </span>
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#16A34A]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#16A34A]" />
                Own PAN
              </span>
            </div>
            <p className="mt-1 text-[11px] text-[#6B756B] capitalize">
              {state.selectedBasket} Plan · Risk {state.riskScore}/100
            </p>
            <Link
              href="/onboarding"
              className="mt-2.5 inline-block text-[11px] font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
            >
              Update profile &amp; goals
            </Link>
          </div>

          <Link
            href="/"
            className="block px-1 text-xs text-[#6B756B] hover:text-[#182418] transition-colors"
          >
            ← Back to sikkawealth.com
          </Link>
        </div>
      </aside>

      {/* Mobile Top Bar */}
      <header className="sticky top-0 z-40 flex items-center justify-between border-b border-[#182418]/10 bg-[#FFFFFF]/90 px-4 py-3 backdrop-blur-md lg:hidden">
        <Link href="/" aria-label="Sikka Wealth Home">
          <SikkaLogo />
        </Link>
        <Link
          href="/onboarding"
          className="rounded-full border border-[#182418]/15 px-3 py-1 text-xs font-medium text-[#182418]"
        >
          Update Plan
        </Link>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 lg:pl-64 pb-24 lg:pb-12">
        <div className="mx-auto max-w-5xl px-4 py-6 sm:px-8 sm:py-8 space-y-7">
          <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#182418]/8 pb-5">
            <div>
              <h1 className="font-display text-2xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-3xl">
                {title}
              </h1>
              {subtitle && (
                <p className="mt-1 text-sm text-[#4E5C48]">{subtitle}</p>
              )}
            </div>
            {rightAction && <div>{rightAction}</div>}
          </div>

          {children}
        </div>
      </main>

      {/* Mobile Bottom Tab Bar */}
      <nav
        aria-label="Mobile Navigation"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-[#182418]/10 bg-[#FFFFFF]/95 px-2 py-2 backdrop-blur-md lg:hidden"
      >
        {NAV_ITEMS.map((item) => {
          const active =
            item.href === "/app"
              ? pathname === "/app" || pathname === "/app/"
              : pathname?.startsWith(item.href);

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex flex-col items-center justify-center gap-1 rounded-xl py-1.5 text-[11px] font-medium transition-colors ${
                active ? "text-[#182418] font-semibold" : "text-[#6B756B]"
              }`}
            >
              <span
                className={`flex h-7 w-10 items-center justify-center rounded-full ${
                  active ? "bg-[#182418] text-[#DFF264]" : ""
                }`}
              >
                {item.icon(Boolean(active))}
              </span>
              <span>{item.shortLabel}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
