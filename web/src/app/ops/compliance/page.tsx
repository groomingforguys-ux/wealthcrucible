"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  BellRing,
  CheckCircle2,
  Download,
  FileText,
  KeyRound,
  Lock,
  ReceiptIndianRupee,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";
import { verifyOpsAdminKey } from "@/lib/threeBasketsApi";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");
const OPS_KEY_STORAGE = "sikka_ops_admin_key";

type TabId = "overview" | "unlock" | "billing" | "grievances";

interface RestrictedRow {
  id: string;
  isin: string;
  symbol: string;
  basket_slug: string | null;
  advised_at: string;
  restricted_until: string;
  actor_id: string;
}

export default function OpsCompliancePage() {
  const [opsKey, setOpsKey] = useState("");
  const [keyInput, setKeyInput] = useState("");
  const [authorized, setAuthorized] = useState(false);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Overview & Disclosures state
  const [fy, setFy] = useState("FY2026-27");
  const [sebiReg, setSebiReg] = useState("");
  const [baslId, setBaslId] = useState("");
  const [entityName, setEntityName] = useState("");
  const [auditStatus, setAuditStatus] = useState("");
  const [runningAlerts, setRunningAlerts] = useState(false);

  // Client Onboarding Unlock state
  const [unlockClientId, setUnlockClientId] = useState("");
  const [unlockStep, setUnlockStep] = useState<"KRA" | "ESIGN" | "IPS">("KRA");
  const [unlockProvider, setUnlockProvider] = useState("CVL_KRA");
  const [unlockRef, setUnlockRef] = useState("");
  const [unlockEmail, setUnlockEmail] = useState("");

  // Billing & Fee Cap state
  const [subHouseholdId, setSubHouseholdId] = useState("");
  const [subClientId, setSubClientId] = useState("");
  const [subFeeMode, setSubFeeMode] = useState<"FIXED" | "AUA_PCT">("FIXED");
  const [subAnnualFee, setSubAnnualFee] = useState("25000");
  const [subAuaBps, setSubAuaBps] = useState("0");
  const [subAuaSnapshot, setSubAuaSnapshot] = useState("0");
  const [subStart, setSubStart] = useState("2026-04-01");
  const [subEnd, setSubEnd] = useState("2027-03-31");
  const [subMandateRef, setSubMandateRef] = useState("");

  const [invHouseholdId, setInvHouseholdId] = useState("");
  const [invSubId, setInvSubId] = useState("");
  const [invBaseFee, setInvBaseFee] = useState("25000");
  const [invFy, setInvFy] = useState("FY2026-27");
  const [invCefcomRef, setInvCefcomRef] = useState("");

  // Grievances & Restricted List state
  const [restricted, setRestricted] = useState<RestrictedRow[]>([]);
  const [cmpSource, setCmpSource] = useState<"DIRECT" | "SCORES" | "SMART_ODR">("DIRECT");
  const [cmpMonth, setCmpMonth] = useState(new Date().toISOString().slice(0, 7));
  const [cmpStatus, setCmpStatus] = useState<"OPEN" | "RESOLVED">("OPEN");
  const [cmpSummary, setCmpSummary] = useState("");

  const opsHeaders = useCallback(
    (json = true): Record<string, string> => {
      const h: Record<string, string> = {};
      if (json) h["Content-Type"] = "application/json";
      if (opsKey) h["X-Sikka-Ops-Key"] = opsKey;
      return h;
    },
    [opsKey]
  );

  const loadComplianceData = useCallback(async () => {
    try {
      const [rlRes, discRes] = await Promise.all([
        fetch(`${API_BASE}/api/v1/compliance/ops/restricted-list`, {
          credentials: "include",
          headers: opsHeaders(false),
        }),
        fetch(`${API_BASE}/api/v1/compliance/disclosures`),
      ]);
      if (rlRes.ok) {
        const body = await rlRes.json();
        setRestricted(body.restricted_securities || []);
      }
      if (discRes.ok) {
        const d = await discRes.json();
        setEntityName(d.entity_name || "");
        setSebiReg(d.sebi_reg_number || "");
        setBaslId(d.basl_membership_id || "");
        setAuditStatus(d.last_audit_status || "");
      }
    } catch {
      // Non-fatal initial load failure
    }
  }, [opsHeaders]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const saved = window.sessionStorage.getItem(OPS_KEY_STORAGE) || "";
    if (saved) setOpsKey(saved);
    verifyOpsAdminKey(saved || undefined)
      .then((ok) => {
        setAuthorized(ok);
        if (!ok && saved) {
          window.sessionStorage.removeItem(OPS_KEY_STORAGE);
          setOpsKey("");
          setAuthError("Stored Ops Admin key was rejected.");
        }
      })
      .catch(() => setAuthorized(false))
      .finally(() => setCheckingAuth(false));
  }, []);

  useEffect(() => {
    if (authorized) {
      loadComplianceData();
    }
  }, [authorized, loadComplianceData]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setAuthError(null);
    setCheckingAuth(true);
    try {
      const trimmed = keyInput.trim();
      const ok = await verifyOpsAdminKey(trimmed);
      if (!ok) {
        setAuthError("Unauthorized (401/403): Invalid X-Sikka-Ops-Key.");
        return;
      }
      window.sessionStorage.setItem(OPS_KEY_STORAGE, trimmed);
      setOpsKey(trimmed);
      setAuthorized(true);
    } catch {
      setAuthError("Failed to verify Ops Admin key against backend.");
    } finally {
      setCheckingAuth(false);
    }
  }

  function clearBanners() {
    setStatus(null);
    setError(null);
  }

  async function downloadAuditPack() {
    clearBanners();
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/compliance/ops/audit-pack?fy=${encodeURIComponent(fy)}`,
        {
          credentials: "include",
          headers: opsHeaders(false),
        }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `sikka-sebi-audit-${fy}.zip`;
      a.click();
      URL.revokeObjectURL(url);
      setStatus(`Downloaded SEBI 5-Year Audit Pack for ${fy}.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to export audit pack.");
    }
  }

  async function triggerDailyAlerts() {
    clearBanners();
    setRunningAlerts(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/retention/ops/evaluate-alerts`, {
        method: "POST",
        credentials: "include",
        headers: opsHeaders(true),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `HTTP ${res.status}`);
      setStatus(
        `Evaluated alerts: ${body.alerts_created ?? 0} created, ${body.push_dispatched ?? 0} Expo pushes, ${body.email_dispatched ?? 0} SES emails dispatched.`
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Alert evaluation failed.");
    } finally {
      setRunningAlerts(false);
    }
  }

  async function updateDisclosures(e: React.FormEvent) {
    e.preventDefault();
    clearBanners();
    try {
      const res = await fetch(`${API_BASE}/api/v1/compliance/ops/disclosures`, {
        method: "PUT",
        credentials: "include",
        headers: opsHeaders(true),
        body: JSON.stringify({
          entity_name: entityName || undefined,
          sebi_reg_number: sebiReg || undefined,
          basl_membership_id: baslId || undefined,
          last_audit_status: auditStatus || undefined,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `HTTP ${res.status}`);
      setStatus(`Updated regulatory disclosure record (${body.sebi_reg_number}).`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to update disclosures.");
    }
  }

  async function handleUnlockStep(e: React.FormEvent) {
    e.preventDefault();
    clearBanners();
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/compliance/ops/clients/${encodeURIComponent(unlockClientId.trim())}/unlock-step`,
        {
          method: "POST",
          credentials: "include",
          headers: opsHeaders(true),
          body: JSON.stringify({
            step: unlockStep,
            provider_or_agency: unlockProvider.trim(),
            reference_id: unlockRef.trim(),
            recipient_email: unlockStep === "IPS" && unlockEmail.trim() ? unlockEmail.trim() : undefined,
          }),
        }
      );
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `HTTP ${res.status}`);
      setStatus(
        `Unlocked ${unlockStep} for ${body.client_id} — current onboarding status: ${body.onboarding_status}.`
      );
      setUnlockRef("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to unlock onboarding step.");
    }
  }

  async function handleCreateSubscription(e: React.FormEvent) {
    e.preventDefault();
    clearBanners();
    try {
      const res = await fetch(`${API_BASE}/api/v1/compliance/ops/subscriptions`, {
        method: "POST",
        credentials: "include",
        headers: opsHeaders(true),
        body: JSON.stringify({
          household_id: subHouseholdId.trim(),
          client_id: subClientId.trim(),
          fee_mode: subFeeMode,
          annual_fee_inr: Number(subAnnualFee) || 0,
          aua_bps: Number(subAuaBps) || 0,
          aua_snapshot_inr: Number(subAuaSnapshot) || 0,
          billing_period_start: subStart,
          billing_period_end: subEnd,
          cefcom_mandate_ref: subMandateRef.trim() || undefined,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `HTTP ${res.status}`);
      setStatus(`Created subscription ${body.id} (${body.fee_mode}, status: ${body.status}).`);
      setInvHouseholdId(subHouseholdId.trim());
      setInvSubId(body.id || "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create subscription.");
    }
  }

  async function handleCreateInvoice(e: React.FormEvent) {
    e.preventDefault();
    clearBanners();
    try {
      const res = await fetch(`${API_BASE}/api/v1/compliance/ops/invoices`, {
        method: "POST",
        credentials: "include",
        headers: opsHeaders(true),
        body: JSON.stringify({
          household_id: invHouseholdId.trim(),
          subscription_id: invSubId.trim(),
          base_fee_inr: Number(invBaseFee) || 0,
          fy_label: invFy.trim() || undefined,
          cefcom_txn_ref: invCefcomRef.trim() || undefined,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `HTTP ${res.status}`);
      setStatus(
        `Issued SEBI-capped invoice ${body.id} (${body.fy_label}): ₹${Number(body.total_inr ?? 0).toLocaleString("en-IN")} incl. GST.`
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to issue invoice.");
    }
  }

  async function handleLogComplaint(e: React.FormEvent) {
    e.preventDefault();
    clearBanners();
    try {
      const res = await fetch(`${API_BASE}/api/v1/compliance/ops/complaints`, {
        method: "POST",
        credentials: "include",
        headers: opsHeaders(true),
        body: JSON.stringify({
          source: cmpSource,
          month_label: cmpMonth.trim(),
          status: cmpStatus,
          summary: cmpSummary.trim(),
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `HTTP ${res.status}`);
      setStatus(`Logged complaint ${body.id} (${body.status}) — reflected live on /disclosures.`);
      setCmpSummary("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to log complaint.");
    }
  }

  if (!authorized) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#F5FCEB]/45 px-6 font-sans text-[#182418]">
        <div className="w-full max-w-md rounded-2xl border border-[#182418]/12 bg-[#FFFFFF] p-8">
          <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#182418] text-[#DFF264]">
            <Lock className="h-5 w-5" />
          </div>
          <h1 className="mt-4 text-xl font-semibold tracking-tight text-[#182418]">
            Compliance Vault Access
          </h1>
          <p className="mt-1.5 text-xs leading-relaxed text-[#6B756B]">
            Sign in via the main{" "}
            <a href="/ops" className="font-medium text-[#182418] underline">
              Ops Console
            </a>{" "}
            (Google OIDC) or enter your <code className="font-mono">SIKKA_OPS_ADMIN_KEY</code>.
          </p>
          {authError && (
            <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
              {authError}
            </div>
          )}
          <form onSubmit={handleLogin} className="mt-5 space-y-3">
            <input
              type="password"
              required
              value={keyInput}
              onChange={(e) => setKeyInput(e.target.value)}
              placeholder="X-Sikka-Ops-Key"
              className="w-full rounded-xl border border-[#182418]/15 px-3.5 py-2.5 text-sm outline-none focus:border-[#182418]"
            />
            <button
              type="submit"
              disabled={checkingAuth}
              className="w-full rounded-full bg-[#182418] py-2.5 text-xs font-semibold text-[#DFF264] transition hover:opacity-90 disabled:opacity-50"
            >
              {checkingAuth ? "Verifying session…" : "Unlock Compliance Vault"}
            </button>
          </form>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#FFFFFF] font-sans text-[#182418] antialiased">
      {/* Shared Sikka Ops Header */}
      <header className="border-b border-[#182418]/10 bg-[#F5FCEB]">
        <div className="mx-auto max-w-6xl px-6 py-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.14em] text-[#6B756B]">
                <span>Sikka Ops Terminal</span>
                <span aria-hidden="true">·</span>
                <span>SEBI IA 2026 Audit Vault</span>
              </div>
              <h1 className="mt-1.5 text-2xl font-semibold tracking-tight text-[#182418]">
                Compliance, Onboarding Gate &amp; Fee Governance
              </h1>
            </div>
            <nav className="flex flex-wrap items-center gap-2 text-xs font-medium">
              <a
                href="/ops"
                className="rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3.5 py-1.5 text-[#182418] transition hover:border-[#182418]/40"
              >
                Ops Console
              </a>
              <Link
                href="/ops/baskets"
                className="rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3.5 py-1.5 text-[#182418] transition hover:border-[#182418]/40"
              >
                Baskets Lab
              </Link>
              <Link
                href="/ops/compliance"
                className="rounded-full bg-[#182418] px-3.5 py-1.5 text-[#DFF264]"
              >
                Compliance Vault
              </Link>
              <Link
                href="/disclosures"
                className="rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3.5 py-1.5 text-[#182418] transition hover:border-[#182418]/40"
              >
                Disclosures
              </Link>
            </nav>
          </div>

          {/* Section Tabs */}
          <div className="mt-5 flex flex-wrap gap-2">
            {(
              [
                { id: "overview", label: "Audit Pack & Disclosures", icon: ShieldCheck },
                { id: "unlock", label: "Client Onboarding Gate", icon: KeyRound },
                { id: "billing", label: "Subscriptions & Fee Cap", icon: ReceiptIndianRupee },
                { id: "grievances", label: "Complaints & 15d Restricted", icon: FileText },
              ] as const
            ).map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                onClick={() => {
                  setActiveTab(id);
                  clearBanners();
                }}
                className={`inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-medium transition ${
                  activeTab === id
                    ? "bg-[#182418] text-[#DFF264]"
                    : "border border-[#182418]/12 bg-[#FFFFFF] text-[#6B756B] hover:text-[#182418]"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{label}</span>
              </button>
            ))}
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        {status && (
          <div className="flex items-center gap-2 rounded-2xl border border-[#182418]/15 bg-[#F5FCEB] px-4 py-3 text-xs font-medium text-[#182418]">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-[#182418]" />
            <span>{status}</span>
          </div>
        )}
        {error && (
          <div className="flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-800">
            <AlertTriangle className="h-4 w-4 shrink-0 text-red-700" />
            <span>{error}</span>
          </div>
        )}

        {/* TAB 1: AUDIT PACK, ALERTS & DISCLOSURES */}
        {activeTab === "overview" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold text-[#182418]">
                SEBI 5-Year WORM Audit Pack
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-[#6B756B]">
                Exports SHA-256 hash-chained advisory ledger, IPS snapshots, KYC/eSign proofs, and
                CeFCoM invoices for the selected financial year.
              </p>
              <div className="mt-5 flex flex-wrap items-center gap-3">
                <input
                  value={fy}
                  onChange={(e) => setFy(e.target.value)}
                  className="w-36 rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                  placeholder="FY2026-27"
                />
                <button
                  type="button"
                  onClick={downloadAuditPack}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>Download Audit ZIP</span>
                </button>
              </div>

              <div className="mt-8 border-t border-[#182418]/10 pt-6">
                <h3 className="text-sm font-semibold text-[#182418]">
                  Proactive Retention &amp; Notification Dispatch
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-[#6B756B]">
                  Evaluates all 5 daily triggers (drift &gt; 5%, LTCG tax-free window, IPS renewal,
                  missed SIP, dividend) and dispatches pending Expo Push &amp; AWS SES alerts.
                </p>
                <button
                  type="button"
                  onClick={triggerDailyAlerts}
                  disabled={runningAlerts}
                  className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-[#182418]/20 bg-[#F5FCEB] px-4 py-2 text-xs font-semibold text-[#182418] transition hover:border-[#182418] disabled:opacity-50"
                >
                  <BellRing className="h-3.5 w-3.5" />
                  <span>{runningAlerts ? "Evaluating & dispatching…" : "Run Alert Evaluation Now"}</span>
                </button>
              </div>
            </section>

            <section className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold text-[#182418]">
                SEBI INA Regulatory Config
              </h2>
              <p className="mt-1 text-xs text-[#6B756B]">
                Live source for <Link href="/disclosures" className="underline">/disclosures</Link>{" "}
                and mobile app statutory footer.
              </p>
              <form onSubmit={updateDisclosures} className="mt-5 space-y-3.5">
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Registered Entity</label>
                  <input
                    value={entityName}
                    onChange={(e) => setEntityName(e.target.value)}
                    placeholder="Sikka Wealth Advisory Pvt. Ltd."
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">SEBI INA Number</label>
                    <input
                      value={sebiReg}
                      onChange={(e) => setSebiReg(e.target.value)}
                      placeholder="INA0000XXXXX"
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">BASL Membership ID</label>
                    <input
                      value={baslId}
                      onChange={(e) => setBaslId(e.target.value)}
                      placeholder="BASL-XXXXX"
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Annual Audit Status</label>
                  <input
                    value={auditStatus}
                    onChange={(e) => setAuditStatus(e.target.value)}
                    placeholder="FY2025-26 Compliance Audit Completed — Zero Adverse Remarks"
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <button
                  type="submit"
                  className="rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
                >
                  Save Regulatory Config
                </button>
              </form>
            </section>
          </div>
        )}

        {/* TAB 2: CLIENT ONBOARDING GATE UNLOCK */}
        {activeTab === "unlock" && (
          <section className="max-w-2xl rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
            <h2 className="text-base font-semibold text-[#182418]">
              Manual Compliance Gate Unlock (WEBHOOK_ONLY Override)
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-[#6B756B]">
              Use when Principal Officer or Compliance Ops verifies KRA KYC, Digio eSign, or IPS
              delivery offline. Every unlock is written to the immutable SHA-256 WORM ledger.
            </p>
            <form onSubmit={handleUnlockStep} className="mt-5 space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Client Profile ID</label>
                  <input
                    required
                    value={unlockClientId}
                    onChange={(e) => setUnlockClientId(e.target.value)}
                    placeholder="cli-..."
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Gate Step</label>
                  <select
                    value={unlockStep}
                    onChange={(e) => {
                      const next = e.target.value as "KRA" | "ESIGN" | "IPS";
                      setUnlockStep(next);
                      setUnlockProvider(next === "KRA" ? "CVL_KRA" : next === "ESIGN" ? "DIGIO" : "AWS_SES");
                    }}
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 bg-[#FFFFFF] px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  >
                    <option value="KRA">KRA KYC Verification</option>
                    <option value="ESIGN">Advisory Agreement eSign</option>
                    <option value="IPS">IPS PDF Email Delivery</option>
                  </select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Provider / Agency</label>
                  <input
                    required
                    value={unlockProvider}
                    onChange={(e) => setUnlockProvider(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Reference / Doc ID</label>
                  <input
                    required
                    value={unlockRef}
                    onChange={(e) => setUnlockRef(e.target.value)}
                    placeholder="KRA-2026-88412 or DID-..."
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
              </div>
              {unlockStep === "IPS" && (
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">
                    Recipient Email (for AWS SES IPS PDF dispatch)
                  </label>
                  <input
                    type="email"
                    required
                    value={unlockEmail}
                    onChange={(e) => setUnlockEmail(e.target.value)}
                    placeholder="client@example.com"
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
              )}
              <button
                type="submit"
                className="rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
              >
                Verify &amp; Unlock Step
              </button>
            </form>
          </section>
        )}

        {/* TAB 3: SUBSCRIPTIONS & SEBI FEE-CAP INVOICES */}
        {activeTab === "billing" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold text-[#182418]">
                Create Household Subscription
              </h2>
              <p className="mt-1 text-xs text-[#6B756B]">
                Enforces SEBI IA family-level fee cap (₹1,51,000 Fixed or 2.5% AUA, mutually
                exclusive per FY).
              </p>
              <form onSubmit={handleCreateSubscription} className="mt-5 space-y-3.5">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Household ID</label>
                    <input
                      required
                      value={subHouseholdId}
                      onChange={(e) => setSubHouseholdId(e.target.value)}
                      placeholder="hh-..."
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Primary Client ID</label>
                    <input
                      required
                      value={subClientId}
                      onChange={(e) => setSubClientId(e.target.value)}
                      placeholder="cli-..."
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                    />
                  </div>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Fee Mode</label>
                    <select
                      value={subFeeMode}
                      onChange={(e) => setSubFeeMode(e.target.value as "FIXED" | "AUA_PCT")}
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 bg-[#FFFFFF] px-3 py-2 text-sm outline-none focus:border-[#182418]"
                    >
                      <option value="FIXED">FIXED (₹1,51,000/yr cap)</option>
                      <option value="AUA_PCT">AUA_PCT (250 bps cap)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">
                      {subFeeMode === "FIXED" ? "Annual Fee (₹)" : "AUA Fee (bps)"}
                    </label>
                    {subFeeMode === "FIXED" ? (
                      <input
                        type="number"
                        value={subAnnualFee}
                        onChange={(e) => setSubAnnualFee(e.target.value)}
                        className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                      />
                    ) : (
                      <input
                        type="number"
                        value={subAuaBps}
                        onChange={(e) => setSubAuaBps(e.target.value)}
                        className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                      />
                    )}
                  </div>
                </div>
                {subFeeMode === "AUA_PCT" && (
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">AUA Snapshot (₹)</label>
                    <input
                      type="number"
                      value={subAuaSnapshot}
                      onChange={(e) => setSubAuaSnapshot(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                )}
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Period Start</label>
                    <input
                      type="date"
                      required
                      value={subStart}
                      onChange={(e) => setSubStart(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Period End</label>
                    <input
                      type="date"
                      required
                      value={subEnd}
                      onChange={(e) => setSubEnd(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">
                    CeFCoM Mandate Ref (optional)
                  </label>
                  <input
                    value={subMandateRef}
                    onChange={(e) => setSubMandateRef(e.target.value)}
                    placeholder="CEFCOM-MND-..."
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <button
                  type="submit"
                  className="rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
                >
                  Create Subscription
                </button>
              </form>
            </section>

            <section className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold text-[#182418]">
                Issue SEBI-Capped Fee Invoice
              </h2>
              <p className="mt-1 text-xs text-[#6B756B]">
                Automatically computes 18% GST and blocks issuance if the household FY cap would be
                breached.
              </p>
              <form onSubmit={handleCreateInvoice} className="mt-5 space-y-3.5">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Household ID</label>
                    <input
                      required
                      value={invHouseholdId}
                      onChange={(e) => setInvHouseholdId(e.target.value)}
                      placeholder="hh-..."
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Subscription ID</label>
                    <input
                      required
                      value={invSubId}
                      onChange={(e) => setInvSubId(e.target.value)}
                      placeholder="sub-..."
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                    />
                  </div>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Base Fee (₹, ex-GST)</label>
                    <input
                      type="number"
                      required
                      value={invBaseFee}
                      onChange={(e) => setInvBaseFee(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#6B756B]">Financial Year</label>
                    <input
                      value={invFy}
                      onChange={(e) => setInvFy(e.target.value)}
                      placeholder="FY2026-27"
                      className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">
                    CeFCoM Transaction Ref (optional)
                  </label>
                  <input
                    value={invCefcomRef}
                    onChange={(e) => setInvCefcomRef(e.target.value)}
                    placeholder="CEFCOM-TXN-..."
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <button
                  type="submit"
                  className="rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
                >
                  Issue Invoice
                </button>
              </form>
            </section>
          </div>
        )}

        {/* TAB 4: GRIEVANCES & 15-DAY RESTRICTED LIST */}
        {activeTab === "grievances" && (
          <div className="space-y-6">
            <section className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold text-[#182418]">
                Log Investor Complaint (SCORES / SMART ODR / Direct)
              </h2>
              <p className="mt-1 text-xs text-[#6B756B]">
                Immediately updates the public monthly complaint table on{" "}
                <Link href="/disclosures" className="underline">
                  /disclosures
                </Link>
                .
              </p>
              <form onSubmit={handleLogComplaint} className="mt-5 grid gap-3 sm:grid-cols-3">
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Source</label>
                  <select
                    value={cmpSource}
                    onChange={(e) => setCmpSource(e.target.value as "DIRECT" | "SCORES" | "SMART_ODR")}
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 bg-[#FFFFFF] px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  >
                    <option value="DIRECT">DIRECT</option>
                    <option value="SCORES">SCORES</option>
                    <option value="SMART_ODR">SMART_ODR</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Month (YYYY-MM)</label>
                  <input
                    required
                    value={cmpMonth}
                    onChange={(e) => setCmpMonth(e.target.value)}
                    placeholder="2026-12"
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm tabular-nums outline-none focus:border-[#182418]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#6B756B]">Status</label>
                  <select
                    value={cmpStatus}
                    onChange={(e) => setCmpStatus(e.target.value as "OPEN" | "RESOLVED")}
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 bg-[#FFFFFF] px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  >
                    <option value="OPEN">OPEN</option>
                    <option value="RESOLVED">RESOLVED</option>
                  </select>
                </div>
                <div className="sm:col-span-3">
                  <label className="block text-xs font-medium text-[#6B756B]">Summary</label>
                  <input
                    required
                    value={cmpSummary}
                    onChange={(e) => setCmpSummary(e.target.value)}
                    placeholder="Concise description of complaint and resolution status"
                    className="mt-1 w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
                  />
                </div>
                <div className="sm:col-span-3">
                  <button
                    type="submit"
                    className="rounded-full bg-[#182418] px-5 py-2 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
                  >
                    Log Complaint Record
                  </button>
                </div>
              </form>
            </section>

            <section className="rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] p-6">
              <h2 className="text-base font-semibold text-[#182418]">
                Employee 15-Day Restricted Securities List
              </h2>
              <p className="mt-1 text-xs text-[#6B756B]">
                Auto-populated whenever a model basket is published or advised (SEBI Reg 15(10)).
              </p>
              {restricted.length === 0 ? (
                <p className="mt-4 text-sm text-[#6B756B]">
                  No securities currently under 15-day personal trading restriction.
                </p>
              ) : (
                <div className="mt-4 overflow-x-auto rounded-xl border border-[#182418]/10">
                  <table className="w-full text-left text-xs tabular-nums">
                    <thead>
                      <tr className="border-b border-[#182418]/10 bg-[#F5FCEB]/60 font-medium uppercase tracking-[0.06em] text-[#6B756B]">
                        <th className="px-4 py-2.5">Symbol</th>
                        <th className="px-4 py-2.5">ISIN</th>
                        <th className="px-4 py-2.5">Basket</th>
                        <th className="px-4 py-2.5">Restricted Until</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#182418]/[0.06]">
                      {restricted.map((r) => (
                        <tr key={r.id}>
                          <td className="px-4 py-2.5 font-semibold text-[#182418]">{r.symbol}</td>
                          <td className="px-4 py-2.5 text-[#6B756B]">{r.isin}</td>
                          <td className="px-4 py-2.5 text-[#182418]">{r.basket_slug || "—"}</td>
                          <td className="px-4 py-2.5 text-[#182418]">
                            {r.restricted_until.slice(0, 10)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}
      </div>
    </main>
  );
}
