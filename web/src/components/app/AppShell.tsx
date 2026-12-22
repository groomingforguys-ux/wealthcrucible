"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowLeft,
  ArrowLeftRight,
  Home,
  PieChart,
  ScanSearch,
  Users,
} from "lucide-react";
import SikkaLogo from "@/components/SikkaLogo";
import { useSikkaAppState } from "@/lib/sikkaAppStore";
import { MFD_ARN, MFD_ROLE_LABEL } from "@/lib/mfdConfig";

interface NavItem {
  href: string;
  label: string;
  shortLabel: string;
  icon: (active: boolean) => ReactNode;
}

const NAV_ITEMS: NavItem[] = [
  {
    href: "/app",
    label: "Overview",
    shortLabel: "Home",
    icon: (active) => (
      <Home className="h-[18px] w-[18px]" strokeWidth={active ? 2.1 : 1.65} />
    ),
  },
  {
    href: "/app/xray",
    label: "Portfolio X-Ray",
    shortLabel: "X-Ray",
    icon: (active) => (
      <ScanSearch className="h-[18px] w-[18px]" strokeWidth={active ? 2.1 : 1.65} />
    ),
  },
  {
    href: "/app/baskets",
    label: "Plan & Baskets",
    shortLabel: "Baskets",
    icon: (active) => (
      <PieChart className="h-[18px] w-[18px]" strokeWidth={active ? 2.1 : 1.65} />
    ),
  },
  {
    href: "/app/actions",
    label: "Rebalance & Tax",
    shortLabel: "Actions",
    icon: (active) => (
      <ArrowLeftRight className="h-[18px] w-[18px]" strokeWidth={active ? 2.1 : 1.65} />
    ),
  },
  {
    href: "/app/family",
    label: "Family & PAN",
    shortLabel: "Family",
    icon: (active) => (
      <Users className="h-[18px] w-[18px]" strokeWidth={active ? 2.1 : 1.65} />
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
  const [isRiaMode, setIsRiaMode] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    setIsRiaMode(params.get("mode") === "ria");
  }, []);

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

        <div className="space-y-4 border-t border-[#182418]/10 pt-5">
          <div className="rounded-2xl border border-[#182418]/10 bg-white p-4">
            <div className="flex items-center justify-between gap-2">
              <span className="truncate text-xs font-semibold text-[#182418]">
                {state.userName || "Primary account"}
              </span>
              <span className="inline-flex shrink-0 items-center gap-1.5 text-[11px] font-medium text-[#16A34A]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#16A34A]" />
                Own PAN
              </span>
            </div>
            <p className="mt-1.5 text-[11px] text-[#6B756B] capitalize">
              {state.selectedBasket} plan, risk {state.riskScore}/100
            </p>
            <Link
              href="/onboarding"
              className="mt-3 inline-block text-[11px] font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
            >
              Update profile and goals
            </Link>
          </div>

          <Link
            href="/"
            className="inline-flex items-center gap-1.5 px-1 text-xs text-[#6B756B] hover:text-[#182418] transition-colors"
          >
            <ArrowLeft className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Back to sikkawealth.com</span>
          </Link>
        </div>
      </aside>

      {/* Mobile Top Bar */}
      <header className="sticky top-0 z-40 flex items-center justify-between border-b border-[#182418]/10 bg-[#FFFFFF]/95 px-4 py-3 backdrop-blur-md lg:hidden">
        <Link href="/" aria-label="Sikka Wealth Home">
          <SikkaLogo />
        </Link>
        <Link
          href="/onboarding"
          className="rounded-full border border-[#182418]/15 px-3.5 py-1.5 text-xs font-medium text-[#182418] active:scale-[0.98] transition-transform"
        >
          Update plan
        </Link>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 lg:pl-64 pb-24 lg:pb-14">
        <div className="mx-auto max-w-5xl px-4 py-6 sm:px-8 sm:py-10 space-y-8">
          <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#182418]/10 pb-6">
            <div>
              <h1 className="font-display text-2xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-3xl">
                {title}
              </h1>
              {subtitle && (
                <p className="mt-1.5 text-sm text-[#4E5C48] max-w-[65ch]">{subtitle}</p>
              )}
            </div>
            {rightAction && <div>{rightAction}</div>}
          </div>

          {children}

          {!isRiaMode && (
            <footer className="border-t border-[#182418]/10 pt-5 text-[11px] leading-relaxed text-[#6B756B]">
              {MFD_ROLE_LABEL} ({MFD_ARN}) · ₹0 client advisory fee; distributed
              under Regular Growth plans.{" "}
              <Link
                href="/disclosures/"
                className="font-medium text-[#182418] underline underline-offset-4 hover:text-[#4E5C48]"
              >
                Disclosures
              </Link>
              . Mutual fund investments are subject to market risks.
            </footer>
          )}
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
