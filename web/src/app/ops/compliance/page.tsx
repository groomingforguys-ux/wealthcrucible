"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");
const STORAGE_KEY = "sikka_ops_admin_key";

interface RestrictedItem {
  id: string;
  basket_version_id: string;
  symbol: string;
  isin: string;
  action_side: string;
  effective_from: string;
  restricted_until: string;
}

export default function OpsCompliancePage() {
  const [opsKey, setOpsKey] = useState("");
  const [unlocked, setUnlocked] = useState(false);
  const [restricted, setRestricted] = useState<RestrictedItem[]>([]);
  const [entityName, setEntityName] = useState("");
  const [sebiReg, setSebiReg] = useState("");
  const [baslId, setBaslId] = useState("");
  const [poName, setPoName] = useState("");
  const [poEmail, setPoEmail] = useState("");
  const [goName, setGoName] = useState("");
  const [goEmail, setGoEmail] = useState("");
  const [auditStatus, setAuditStatus] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const saved = typeof window !== "undefined" ? sessionStorage.getItem(STORAGE_KEY) : null;
    if (saved) {
      setOpsKey(saved);
      void loadData(saved);
    }
  }, []);

  async function loadData(key: string) {
    setError(null);
    try {
      const [res, discRes] = await Promise.all([
        fetch(`${API_BASE}/api/v1/compliance/ops/restricted-list`, {
          headers: { "X-Sikka-Ops-Key": key },
        }),
        fetch(`${API_BASE}/api/v1/compliance/disclosures`),
      ]);
      if (res.status === 401 || res.status === 403) {
        setUnlocked(false);
        setError("Unauthorized: invalid Ops Admin key.");
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      setRestricted(json.items || []);
      if (discRes.ok) {
        const d = await discRes.json();
        setEntityName(d.entity_name || "");
        setSebiReg(d.sebi_reg_number || "");
        setBaslId(d.basl_membership_id || "");
        setPoName(d.principal_officer_name || "");
        setPoEmail(d.principal_officer_email || "");
        setGoName(d.grievance_officer_name || "");
        setGoEmail(d.grievance_officer_email || "");
        setAuditStatus(d.last_audit_status || "");
      }
      sessionStorage.setItem(STORAGE_KEY, key);
      setUnlocked(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load compliance console");
    }
  }

  async function handleDownloadAuditPack() {
    setStatusMsg(null);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/compliance/ops/audit-pack`, {
        headers: { "X-Sikka-Ops-Key": opsKey },
      });
      if (!res.ok) {
        setError(`Audit pack download failed (HTTP ${res.status})`);
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "sikka_sebi_audit_pack.zip";
      a.click();
      URL.revokeObjectURL(url);
      setStatusMsg("FY Auditor Export Pack ZIP downloaded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Audit pack download failed");
    }
  }

  async function handleUpdateReg(e: React.FormEvent) {
    e.preventDefault();
    setStatusMsg(null);
    setError(null);
    try {
      const payload: Record<string, string> = {};
      if (entityName.trim()) payload.entity_name = entityName.trim();
      if (sebiReg.trim()) payload.sebi_reg_number = sebiReg.trim();
      if (baslId.trim()) payload.basl_membership_id = baslId.trim();
      if (poName.trim()) payload.principal_officer_name = poName.trim();
      if (poEmail.trim()) payload.principal_officer_email = poEmail.trim();
      if (goName.trim()) payload.grievance_officer_name = goName.trim();
      if (goEmail.trim()) payload.grievance_officer_email = goEmail.trim();
      if (auditStatus.trim()) payload.last_audit_status = auditStatus.trim();

      const res = await fetch(`${API_BASE}/api/v1/compliance/ops/disclosures`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "X-Sikka-Ops-Key": opsKey,
        },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        setError(`Update failed (HTTP ${res.status})`);
        return;
      }
      setStatusMsg(`Updated SEBI regulatory disclosures (${sebiReg || "saved"}).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update registration");
    }
  }

  return (
    <main className="min-h-screen bg-[#FAF8F4] text-[#0B1D39] px-6 py-12">
      <div className="max-w-5xl mx-auto space-y-8">
        <header className="flex items-center justify-between border-b border-[#0B1D39]/10 pb-6">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-[#0B1D39]/60">
              SEBI IA 2026 Ops Console
            </p>
            <h1 className="text-3xl font-serif mt-1">Compliance Vault & Auditor Export</h1>
          </div>
          <Link
            href="/ops/baskets"
            className="text-sm px-4 py-2 rounded-full border border-[#0B1D39]/20 hover:bg-[#0B1D39] hover:text-white transition"
          >
            Baskets Ops
          </Link>
        </header>

        {error && (
          <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
            {error}
          </div>
        )}
        {statusMsg && (
          <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-sm text-emerald-800">
            {statusMsg}
          </div>
        )}

        {!unlocked ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void loadData(opsKey);
            }}
            className="bg-white p-6 rounded-2xl border border-[#0B1D39]/10 max-w-md space-y-4"
          >
            <h2 className="text-lg font-serif">Ops Admin Authentication</h2>
            <input
              type="password"
              value={opsKey}
              onChange={(e) => setOpsKey(e.target.value)}
              placeholder="Enter X-Sikka-Ops-Key"
              className="w-full px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
              required
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#0B1D39] text-white text-sm font-medium"
            >
              Unlock Compliance Console
            </button>
          </form>
        ) : (
          <div className="space-y-6">
            <section className="bg-white p-6 rounded-2xl border border-[#0B1D39]/10 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-xl font-serif">1-Click CA/CS/CMA Annual Audit Pack</h2>
                <p className="text-sm text-[#0B1D39]/60 mt-1">
                  Exports Client Master, KRA/eSign proofs, WORM Ledger hashes, GST/CeFCoM invoices,
                  15-day restricted trades, and SCORES complaints.
                </p>
              </div>
              <button
                onClick={() => void handleDownloadAuditPack()}
                className="px-5 py-2.5 rounded-xl bg-[#0B1D39] text-white text-sm font-medium"
              >
                Download FY Audit Pack (ZIP)
              </button>
            </section>

            <section className="bg-white p-6 rounded-2xl border border-[#0B1D39]/10">
              <h2 className="text-xl font-serif mb-3">SEBI INA Registration & Officer Config</h2>
              <form onSubmit={(e) => void handleUpdateReg(e)} className="grid sm:grid-cols-2 gap-3">
                <input
                  type="text"
                  value={entityName}
                  onChange={(e) => setEntityName(e.target.value)}
                  placeholder="Registered Entity Name"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
                />
                <input
                  type="text"
                  value={sebiReg}
                  onChange={(e) => setSebiReg(e.target.value)}
                  placeholder="SEBI Reg No (INA0000XXXXX)"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm font-mono"
                  required
                />
                <input
                  type="text"
                  value={baslId}
                  onChange={(e) => setBaslId(e.target.value)}
                  placeholder="BASL Membership ID"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm font-mono"
                />
                <input
                  type="text"
                  value={auditStatus}
                  onChange={(e) => setAuditStatus(e.target.value)}
                  placeholder="Last Annual Audit Status"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
                />
                <input
                  type="text"
                  value={poName}
                  onChange={(e) => setPoName(e.target.value)}
                  placeholder="Principal Officer Name"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
                />
                <input
                  type="email"
                  value={poEmail}
                  onChange={(e) => setPoEmail(e.target.value)}
                  placeholder="Principal Officer Email"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
                />
                <input
                  type="text"
                  value={goName}
                  onChange={(e) => setGoName(e.target.value)}
                  placeholder="Grievance Officer Name"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
                />
                <input
                  type="email"
                  value={goEmail}
                  onChange={(e) => setGoEmail(e.target.value)}
                  placeholder="Grievance Officer Email"
                  className="px-3 py-2 rounded-lg border border-[#0B1D39]/20 text-sm"
                />
                <div className="sm:col-span-2 pt-1">
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-lg bg-[#0B1D39] text-white text-sm font-medium"
                  >
                    Save Regulatory Disclosures
                  </button>
                </div>
              </form>
            </section>

            <section className="bg-white p-6 rounded-2xl border border-[#0B1D39]/10">
              <h2 className="text-xl font-serif mb-4">15-Day Proprietary Trading Blackout Log</h2>
              {restricted.length === 0 ? (
                <p className="text-sm text-[#0B1D39]/60">No active 15-day restricted securities.</p>
              ) : (
                <table className="w-full text-sm text-left tabular-nums">
                  <thead>
                    <tr className="border-b border-[#0B1D39]/10 text-[#0B1D39]/60">
                      <th className="py-2">Symbol</th>
                      <th className="py-2">ISIN</th>
                      <th className="py-2">Side</th>
                      <th className="py-2">Effective</th>
                      <th className="py-2">Restricted Until</th>
                    </tr>
                  </thead>
                  <tbody>
                    {restricted.map((item) => (
                      <tr key={item.id} className="border-b border-[#0B1D39]/5">
                        <td className="py-2 font-medium">{item.symbol}</td>
                        <td className="py-2 font-mono">{item.isin}</td>
                        <td className="py-2">{item.action_side}</td>
                        <td className="py-2">{item.effective_from}</td>
                        <td className="py-2">{item.restricted_until}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </div>
        )}
      </div>
    </main>
  );
}
