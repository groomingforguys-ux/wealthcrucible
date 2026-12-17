"use client";

import { useState } from "react";
import SikkaLogo from "@/components/SikkaLogo";

type InterestOption = "equity" | "mutual_funds" | "both";

export function PreLaunchWaitlistGate() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [interest, setInterest] = useState<InterestOption>("both");
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submittedMsg, setSubmittedMsg] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setSubmittedMsg(null);

    if (!name.trim() || !email.trim()) {
      setErrorMsg("Please enter your full name and email address.");
      return;
    }

    setSubmitting(true);
    try {
      const params =
        typeof window !== "undefined" ? new URLSearchParams(window.location.search) : null;
      const res = await fetch("/api/v1/waitlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          phone: phone.trim() || undefined,
          interest,
          utm_source: params?.get("utm_source") || undefined,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || "Unable to register right now. Please try again.");
      }
      setSubmittedMsg(data.message || "You are on the Sikka Wealth early-access waitlist.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Unable to register right now.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#16230F] flex flex-col justify-between font-sans">
      <header className="border-b border-[#16230F]/10 h-[68px] px-5 sm:px-10 flex items-center justify-between">
        <SikkaLogo size={28} showWordmark />
        <span className="text-[12px] font-medium text-[#5B6B54] tabular-nums">
          Pre-Launch Early Access
        </span>
      </header>

      <main className="flex-1 flex items-center justify-center px-5 py-14 sm:py-20">
        <div className="max-w-xl w-full bg-[#F5FCEB] border border-[#16230F]/12 rounded-[16px] p-6 sm:p-10 shadow-[0_14px_38px_rgba(22,35,15,0.06)]">
          <h1 className="font-display text-[clamp(2rem,4vw,2.85rem)] font-semibold tracking-[-0.03em] leading-[1.08] text-[#16230F]">
            Personalized Direct Equity &amp; Direct Mutual Funds
          </h1>
          <p className="mt-4 text-[15px] text-[#2D3B26] leading-[1.6]">
            Sikka Wealth is preparing to launch institutional-grade portfolio construction, tax-lot aware rebalancing, and direct-custody wealth tools built around your own Demat and mutual fund holdings.
          </p>

          <form onSubmit={handleSubmit} className="mt-7 space-y-4">
            <div>
              <label htmlFor="wl-name" className="block text-[12px] font-medium text-[#3B4C32] mb-1.5">
                Full Name
              </label>
              <input
                id="wl-name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Aarav Sharma"
                className="w-full h-11 rounded-[8px] bg-[#FFFFFF] border border-[#16230F]/20 px-3.5 text-[14px] text-[#16230F] focus:outline-none focus:border-[#16230F]"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              <div>
                <label htmlFor="wl-email" className="block text-[12px] font-medium text-[#3B4C32] mb-1.5">
                  Email Address
                </label>
                <input
                  id="wl-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="aarav@example.com"
                  className="w-full h-11 rounded-[8px] bg-[#FFFFFF] border border-[#16230F]/20 px-3.5 text-[14px] text-[#16230F] focus:outline-none focus:border-[#16230F]"
                />
              </div>
              <div>
                <label htmlFor="wl-phone" className="block text-[12px] font-medium text-[#3B4C32] mb-1.5">
                  Mobile Number (Optional)
                </label>
                <input
                  id="wl-phone"
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 98XXXXXXXX"
                  className="w-full h-11 rounded-[8px] bg-[#FFFFFF] border border-[#16230F]/20 px-3.5 text-[14px] text-[#16230F] tabular-nums focus:outline-none focus:border-[#16230F]"
                />
              </div>
            </div>

            <div>
              <span className="block text-[12px] font-medium text-[#3B4C32] mb-1.5">
                Primary Interest
              </span>
              <div className="grid grid-cols-3 gap-2">
                {(
                  [
                    { id: "equity", label: "Direct Equity" },
                    { id: "mutual_funds", label: "Direct MFs" },
                    { id: "both", label: "Both" },
                  ] as const
                ).map((opt) => {
                  const active = interest === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setInterest(opt.id)}
                      className={`h-10 rounded-[8px] text-[12.5px] font-semibold transition-colors cursor-pointer ${
                        active
                          ? "bg-[#192811] text-[#B8E970]"
                          : "bg-[#FFFFFF] text-[#3B4C32] border border-[#16230F]/15 hover:bg-[#EAEFE2]"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {errorMsg && (
              <div className="rounded-[8px] bg-[#FEF2F2] border border-[#DC2626]/25 px-3.5 py-2.5 text-[13px] text-[#991B1B]">
                {errorMsg}
              </div>
            )}

            {submittedMsg && (
              <div className="rounded-[8px] bg-[#DCFCE7] border border-[#16A34A]/25 px-3.5 py-2.5 text-[13px] text-[#166534] font-medium">
                {submittedMsg}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full h-12 rounded-[8px] bg-[#192811] hover:bg-[#253B1A] disabled:opacity-60 text-[#F5FCEB] text-[14px] font-semibold transition-colors cursor-pointer"
            >
              {submitting ? "Submitting..." : "Join Early-Access Waitlist"}
            </button>
          </form>
        </div>
      </main>

      <footer className="border-t border-[#16230F]/10 px-5 sm:px-10 py-6 bg-[#FFFFFF]">
        <div className="max-w-4xl mx-auto text-[11.5px] leading-relaxed text-[#5B6B54] space-y-1.5">
          <p>
            Disclaimer: Sikka Wealth is currently in pre-launch development and does not offer investment advice, portfolio management, or trade execution at this time.
          </p>
          <p>
            We do not accept client funds. Launch is strictly subject to requisite regulatory registrations and approvals.{" "}
            <a href="/disclosures" className="underline text-[#16230F] hover:opacity-80">
              Mandatory Disclosures &amp; Investor Charter
            </a>
          </p>
        </div>
      </footer>
    </div>
  );
}
