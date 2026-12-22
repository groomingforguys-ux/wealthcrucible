"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowUpRight, ShieldCheck } from "lucide-react";
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from "@/lib/mfdConfig";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");

interface DisclosurePayload {
  entity_name: string;
  sebi_reg_number: string;
  basl_membership_id: string;
  principal_officer_name: string;
  principal_officer_email: string;
  grievance_officer_name: string;
  grievance_officer_email: string;
  scores_url: string;
  smart_odr_url: string;
  investor_charter_md: string;
  last_audit_status: string;
  monthly_complaints: Array<{
    month: string;
    received: number;
    resolved: number;
    pending: number;
  }>;
}

export default function DisclosuresPage() {
  const [isRiaMode, setIsRiaMode] = useState(false);
  const [data, setData] = useState<DisclosurePayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    const ria = params.get("mode") === "ria";
    setIsRiaMode(ria);
    if (!ria) return;

    setLoading(true);
    fetch(`${API_BASE}/api/v1/compliance/disclosures`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((payload: DisclosurePayload) => {
        setData(payload);
        setLoading(false);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load disclosures");
        setLoading(false);
      });
  }, []);

  if (!isRiaMode) {
    return (
      <main className="min-h-screen bg-[#FFFFFF] font-sans text-[#182418] antialiased">
        <header className="border-b border-[#182418]/10 bg-[#F5FCEB]">
          <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-6 py-6">
            <div>
              <Link
                href="/"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-[#6B756B] transition hover:text-[#182418]"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Sikka Wealth
              </Link>
              <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#182418] sm:text-3xl">
                AMFI Disclosures &amp; Commission Structure
              </h1>
              <p className="mt-1 text-sm text-[#6B756B]">
                {MFD_ROLE_LABEL} · Regular Growth Mutual Fund Distribution
              </p>
            </div>
            <div className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#DFF264]">
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>₹0 Client Advisory Fee</span>
            </div>
          </div>
        </header>

        <div className="mx-auto max-w-5xl space-y-10 px-6 py-10">
          <section>
            <h2 className="mb-4 border-b border-[#182418]/10 pb-3 text-base font-semibold tracking-tight text-[#182418]">
              Distributor Registration Details
            </h2>
            <dl className="grid divide-y divide-[#182418]/[0.06] border-b border-[#182418]/10 sm:grid-cols-2 sm:divide-y-0">
              <div className="py-4 sm:border-b sm:border-r sm:border-[#182418]/[0.06] sm:pr-6">
                <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                  Distributor Name
                </dt>
                <dd className="mt-1.5 text-sm font-medium text-[#182418]">
                  {MFD_NAME}
                </dd>
              </div>
              <div className="py-4 sm:border-b sm:border-[#182418]/[0.06] sm:pl-6">
                <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                  AMFI Registration Number (ARN)
                </dt>
                <dd className="mt-1.5 text-sm font-medium tabular-nums text-[#182418]">
                  {MFD_ARN}
                </dd>
              </div>
              <div className="py-4 sm:border-r sm:border-[#182418]/[0.06] sm:pr-6">
                <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                  Capacity
                </dt>
                <dd className="mt-1.5 text-sm text-[#182418]">
                  {MFD_ROLE_LABEL} (Distribution of Mutual Fund schemes only)
                </dd>
              </div>
              <div className="py-4 sm:pl-6">
                <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                  Client Fee
                </dt>
                <dd className="mt-1.5 text-sm font-medium text-[#182418]">
                  ₹0 client advisory fee (Regular Growth plans)
                </dd>
              </div>
            </dl>
          </section>

          <section className="space-y-3">
            <h2 className="border-b border-[#182418]/10 pb-3 text-base font-semibold tracking-tight text-[#182418]">
              Trail Commission Disclosure
            </h2>
            <div className="rounded-2xl border border-[#182418]/10 bg-[#F5FCEB]/55 p-6 space-y-3 text-sm leading-relaxed text-[#182418]/85">
              <p>
                {MFD_NAME} charges <strong>₹0 client advisory fee</strong>. Mutual
                fund schemes are offered under <strong>Regular Growth plans</strong>.
                In accordance with SEBI and AMFI circulars, {MFD_NAME} receives
                ongoing trail commissions directly from Asset Management Companies
                (AMCs) out of the scheme&apos;s Total Expense Ratio (TER), as
                disclosed in each AMC&apos;s Scheme Information Document (SID) and
                Statement of Additional Information (SAI).
              </p>
              <p>
                Indicative annual trail commission ranges vary by scheme category
                (for example, Debt/Arbitrage funds typically carry lower trail rates
                than Equity/Hybrid funds) and are disclosed in full prior to
                transaction execution. Investors may also choose Direct Plans
                directly with AMCs if they prefer to invest without distributor
                services.
              </p>
            </div>
          </section>

          <section className="space-y-3">
            <h2 className="border-b border-[#182418]/10 pb-3 text-base font-semibold tracking-tight text-[#182418]">
              Investor Grievance Redressal
            </h2>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <a
                href="https://www.amfiindia.com/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#DFF264] transition hover:opacity-90"
              >
                <span>AMFI India Portal</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </a>
              <a
                href="https://scores.sebi.gov.in/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-4 py-2 text-xs font-medium text-[#182418] transition hover:border-[#182418]/40"
              >
                <span>SEBI SCORES 2.0 Portal</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </a>
              <a
                href="https://smartodr.in/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-4 py-2 text-xs font-medium text-[#182418] transition hover:border-[#182418]/40"
              >
                <span>SMART ODR Dispute Resolution</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </a>
            </div>
          </section>

          <footer className="border-t border-[#182418]/10 pt-6 text-xs leading-relaxed text-[#6B756B]">
            Mutual Fund investments are subject to market risks, read all scheme
            related documents carefully. Past performance is not indicative of
            future results. {MFD_NAME} acts solely as an {MFD_ROLE_LABEL} ({MFD_ARN}).
          </footer>
        </div>
      </main>
    );
  }

  const scoresHref =
    data?.scores_url?.startsWith("https://") ? data.scores_url : "https://scores.sebi.gov.in/";
  const odrHref =
    data?.smart_odr_url?.startsWith("https://") ? data.smart_odr_url : "https://smartodr.in/";

  return (
    <main className="min-h-screen bg-[#FFFFFF] font-sans text-[#182418] antialiased">
      {/* Top Bar */}
      <header className="border-b border-[#182418]/10 bg-[#F5FCEB]">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-6 py-6">
          <div>
            <Link
              href="/ria/"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#6B756B] transition hover:text-[#182418]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Sikka Wealth
            </Link>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#182418] sm:text-3xl">
              Regulatory Disclosures &amp; Investor Charter
            </h1>
            <p className="mt-1 text-sm text-[#6B756B]">
              SEBI (Investment Advisers) Regulations · Fee-Only Non-Discretionary Advisory
            </p>
          </div>
          <div className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#DFF264]">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Zero Commission · Direct Demat</span>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-5xl space-y-12 px-6 py-10">
        {loading && (
          <div className="py-12 text-sm text-[#6B756B]">
            Loading live regulatory disclosures…
          </div>
        )}

        {error && (
          <div className="rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-800">
            Unable to load regulatory disclosures: {error}
          </div>
        )}

        {data && (
          <>
            {/* Entity & Officer Table */}
            <section>
              <div className="mb-4 flex items-baseline justify-between border-b border-[#182418]/10 pb-3">
                <h2 className="text-base font-semibold tracking-tight text-[#182418]">
                  Registration &amp; Statutory Officers
                </h2>
                <span className="rounded-full bg-[#F5FCEB] px-3 py-1 text-xs font-medium text-[#182418]">
                  Audit Status: {data.last_audit_status}
                </span>
              </div>

              <dl className="grid divide-y divide-[#182418]/[0.06] border-b border-[#182418]/10 sm:grid-cols-2 sm:divide-y-0">
                <div className="py-4 sm:border-b sm:border-r sm:border-[#182418]/[0.06] sm:pr-6">
                  <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                    Registered Entity
                  </dt>
                  <dd className="mt-1.5 text-sm font-medium text-[#182418]">
                    {data.entity_name}
                  </dd>
                </div>

                <div className="py-4 sm:border-b sm:border-[#182418]/[0.06] sm:pl-6">
                  <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                    SEBI Registration / BASL Membership
                  </dt>
                  <dd className="mt-1.5 text-sm font-medium tabular-nums text-[#182418]">
                    {data.sebi_reg_number} · {data.basl_membership_id}
                  </dd>
                </div>

                <div className="py-4 sm:border-r sm:border-[#182418]/[0.06] sm:pr-6">
                  <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                    Principal Officer
                  </dt>
                  <dd className="mt-1.5 text-sm text-[#182418]">
                    <span className="font-medium">{data.principal_officer_name}</span>
                    <span className="ml-2 text-[#6B756B]">{data.principal_officer_email}</span>
                  </dd>
                </div>

                <div className="py-4 sm:pl-6">
                  <dt className="text-xs font-medium uppercase tracking-[0.12em] text-[#6B756B]">
                    Grievance Redressal Officer
                  </dt>
                  <dd className="mt-1.5 text-sm text-[#182418]">
                    <span className="font-medium">{data.grievance_officer_name}</span>
                    <span className="ml-2 text-[#6B756B]">{data.grievance_officer_email}</span>
                  </dd>
                </div>
              </dl>

              <div className="mt-5 flex flex-wrap items-center gap-3">
                <a
                  href={scoresHref}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#DFF264] transition hover:opacity-90"
                >
                  <span>SEBI SCORES 2.0 Portal</span>
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </a>
                <a
                  href={odrHref}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-4 py-2 text-xs font-medium text-[#182418] transition hover:border-[#182418]/40"
                >
                  <span>SMART ODR Dispute Resolution</span>
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </a>
              </div>
            </section>

            {/* Investor Charter */}
            <section>
              <h2 className="mb-4 border-b border-[#182418]/10 pb-3 text-base font-semibold tracking-tight text-[#182418]">
                Investor Charter
              </h2>
              <div className="rounded-2xl border border-[#182418]/10 bg-[#F5FCEB]/45 p-6">
                <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-[#182418]/85">
                  {data.investor_charter_md}
                </pre>
              </div>
            </section>

            {/* Monthly Complaint Tracker */}
            <section>
              <div className="mb-4 flex items-baseline justify-between border-b border-[#182418]/10 pb-3">
                <h2 className="text-base font-semibold tracking-tight text-[#182418]">
                  Monthly Complaint Tracker
                </h2>
                <span className="text-xs text-[#6B756B]">
                  Published by the 7th of every month per SEBI circular
                </span>
              </div>

              {data.monthly_complaints.length === 0 ? (
                <div className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] px-5 py-6 text-sm text-[#6B756B]">
                  Zero investor complaints received to date.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-2xl border border-[#182418]/10">
                  <table className="w-full text-left text-sm tabular-nums">
                    <thead>
                      <tr className="border-b border-[#182418]/10 bg-[#F5FCEB]/60 text-xs font-medium uppercase tracking-[0.08em] text-[#6B756B]">
                        <th className="px-5 py-3">Month</th>
                        <th className="px-5 py-3">Received</th>
                        <th className="px-5 py-3">Resolved</th>
                        <th className="px-5 py-3">Pending</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#182418]/[0.06]">
                      {data.monthly_complaints.map((row) => (
                        <tr key={row.month} className="bg-[#FFFFFF]">
                          <td className="px-5 py-3 font-medium text-[#182418]">{row.month}</td>
                          <td className="px-5 py-3 text-[#182418]">{row.received}</td>
                          <td className="px-5 py-3 text-[#182418]">{row.resolved}</td>
                          <td className="px-5 py-3 text-[#182418]">{row.pending}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Statutory Risk Notice */}
            <footer className="border-t border-[#182418]/10 pt-6 text-xs leading-relaxed text-[#6B756B]">
              Investments in securities market are subject to market risks. Read all the related
              documents carefully before investing. Registration granted by SEBI, membership of
              BASL, and certification from NISM in no way guarantee performance of the intermediary
              or provide any assurance of returns to investors.
            </footer>
          </>
        )}
      </div>
    </main>
  );
}
