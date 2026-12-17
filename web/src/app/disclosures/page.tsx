"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";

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
  const [data, setData] = useState<DisclosurePayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/v1/compliance/disclosures`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load disclosures"));
  }, []);

  return (
    <main className="min-h-screen bg-[#FAF8F4] text-[#0B1D39] px-6 py-12">
      <div className="max-w-4xl mx-auto space-y-8">
        <header className="flex items-center justify-between border-b border-[#0B1D39]/10 pb-6">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-[#0B1D39]/60">
              SEBI IA 2026 Regulatory Transparency
            </p>
            <h1 className="text-3xl font-serif mt-1">Mandatory Disclosures & Investor Charter</h1>
          </div>
          <Link
            href="/"
            className="text-sm px-4 py-2 rounded-full border border-[#0B1D39]/20 hover:bg-[#0B1D39] hover:text-white transition"
          >
            Back to Sikka Wealth
          </Link>
        </header>

        {error && (
          <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
            Unable to load regulatory disclosures: {error}
          </div>
        )}

        {data && (
          <>
            <section className="grid sm:grid-cols-2 gap-4 bg-white p-6 rounded-2xl border border-[#0B1D39]/10 shadow-sm">
              <div>
                <p className="text-xs uppercase text-[#0B1D39]/50">Registered Entity</p>
                <p className="font-medium mt-1">{data.entity_name}</p>
              </div>
              <div>
                <p className="text-xs uppercase text-[#0B1D39]/50">SEBI Registration / BASL</p>
                <p className="font-mono text-sm mt-1">
                  {data.sebi_reg_number} / {data.basl_membership_id}
                </p>
              </div>
              <div>
                <p className="text-xs uppercase text-[#0B1D39]/50">Principal Officer</p>
                <p className="text-sm mt-1">
                  {data.principal_officer_name} ({data.principal_officer_email})
                </p>
              </div>
              <div>
                <p className="text-xs uppercase text-[#0B1D39]/50">Grievance Officer</p>
                <p className="text-sm mt-1">
                  {data.grievance_officer_name} ({data.grievance_officer_email})
                </p>
              </div>
              <div className="sm:col-span-2 pt-2 border-t border-[#0B1D39]/10 flex flex-wrap gap-4 text-sm">
                <a
                  href={data.scores_url.startsWith("https://") ? data.scores_url : "https://scores.sebi.gov.in/"}
                  target="_blank"
                  rel="noreferrer"
                  className="underline text-[#0B1D39]"
                >
                  SEBI SCORES 2.0 Portal
                </a>
                <a
                  href={data.smart_odr_url.startsWith("https://") ? data.smart_odr_url : "https://smartodr.in/"}
                  target="_blank"
                  rel="noreferrer"
                  className="underline text-[#0B1D39]"
                >
                  SMART ODR Dispute Resolution
                </a>
                <span className="text-[#0B1D39]/70">Audit Status: {data.last_audit_status}</span>
              </div>
            </section>

            <section className="bg-white p-6 rounded-2xl border border-[#0B1D39]/10 shadow-sm">
              <h2 className="text-xl font-serif mb-3">Investor Charter</h2>
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-[#0B1D39]/80">
                {data.investor_charter_md}
              </pre>
            </section>

            <section className="bg-white p-6 rounded-2xl border border-[#0B1D39]/10 shadow-sm">
              <h2 className="text-xl font-serif mb-4">Monthly Complaint Tracker</h2>
              {data.monthly_complaints.length === 0 ? (
                <p className="text-sm text-[#0B1D39]/60">
                  Zero investor complaints received to date.
                </p>
              ) : (
                <table className="w-full text-sm text-left tabular-nums">
                  <thead>
                    <tr className="border-b border-[#0B1D39]/10 text-[#0B1D39]/60">
                      <th className="py-2">Month</th>
                      <th className="py-2">Received</th>
                      <th className="py-2">Resolved</th>
                      <th className="py-2">Pending</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.monthly_complaints.map((row) => (
                      <tr key={row.month} className="border-b border-[#0B1D39]/5">
                        <td className="py-2 font-mono">{row.month}</td>
                        <td className="py-2">{row.received}</td>
                        <td className="py-2">{row.resolved}</td>
                        <td className="py-2">{row.pending}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </>
        )}
      </div>
    </main>
  );
}
