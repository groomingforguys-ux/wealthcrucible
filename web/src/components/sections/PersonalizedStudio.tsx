"use client";

import { FormEvent, useMemo, useState } from "react";
import { ArrowRight, CheckCircle2 } from "lucide-react";

type RiskProfile = "conservative" | "balanced" | "growth";
type HorizonYears = 3 | 5 | 10;

const BROKERS = ["Zerodha", "Dhan", "Angel One", "Upstox", "Other CDSL/NSDL"] as const;

const CAPITAL_PRESETS = [
  { label: "₹5L", value: 500000 },
  { label: "₹15L", value: 1500000 },
  { label: "₹50L", value: 5000000 },
  { label: "₹1Cr+", value: 10000000 },
] as const;

export default function PersonalizedStudio() {
  const [capital, setCapital] = useState<number>(1500000);
  const [horizon, setHorizon] = useState<HorizonYears>(5);
  const [risk, setRisk] = useState<RiskProfile>("balanced");
  const [driftPct, setDriftPct] = useState<number>(5);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [broker, setBroker] = useState<string>("Zerodha");
  const [consent, setConsent] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [submittedLeadId, setSubmittedLeadId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const allocation = useMemo(() => {
    let equity = 55;
    let gold = 20;
    let debt = 25;

    if (risk === "conservative") {
      equity = horizon >= 10 ? 45 : 35;
      gold = 25;
      debt = 100 - equity - gold;
    } else if (risk === "balanced") {
      equity = horizon >= 10 ? 65 : horizon === 5 ? 55 : 45;
      gold = 20;
      debt = 100 - equity - gold;
    } else {
      equity = horizon >= 10 ? 80 : horizon === 5 ? 70 : 60;
      gold = 15;
      debt = 100 - equity - gold;
    }

    // Illustrative annual Sec 112A harvestable gain capped at Rs 1,25,000 exemption (12.5% LTCG saved)
    const estAnnualGain = capital * (equity / 100) * 0.14;
    const harvestable = Math.min(125000, Math.round(estAnnualGain));
    const estTaxSaved = Math.round(harvestable * 0.125);

    return { equity, gold, debt, estTaxSaved };
  }, [capital, horizon, risk]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    if (!fullName.trim() || !email.trim()) {
      setErrorMsg("Please enter your full name and email address.");
      return;
    }
    if (!consent) {
      setErrorMsg("Please confirm consent so we can send your charter invite.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await fetch("/api/v1/waitlist/join", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: fullName.trim(),
          email: email.trim(),
          phone: phone.trim() || null,
          portfolio_size_inr: capital,
          current_broker: broker,
          contact_consent: consent,
          notes: `Studio 1-of-1: ${allocation.equity}% Equity / ${allocation.gold}% Gold / ${allocation.debt}% Debt | Horizon ${horizon}Y | Drift ${driftPct}%`,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setErrorMsg(data.detail || "Could not submit your request. Please check your details.");
      } else {
        setSubmittedLeadId(data.lead_id || "CONFIRMED");
      }
    } catch {
      setErrorMsg("Network error while connecting to SikkaWealth. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section
      id="studio"
      className="bg-surface-pistachio py-16 md:py-24 px-5 sm:px-8 border-t border-ink/10"
    >
      <div className="max-w-[1120px] mx-auto">
        <div className="max-w-2xl">
          <p className="text-sm font-medium text-olive-accent">
            1-of-1 Portfolio Studio
          </p>
          <h2 className="mt-2 font-display text-[clamp(2rem,4vw,3.1rem)] font-medium tracking-[-0.03em] leading-[1.08] text-ink">
            Calibrate your direct Demat blueprint
          </h2>
          <p className="mt-3 text-base text-ink-muted leading-relaxed">
            Set your horizon, risk comfort, and rebalance drift threshold. Inspect how your three asset plates snap back into balance before requesting charter access.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Left column: Drift Calibration & Live Split */}
          <div className="lg:col-span-6 space-y-5">
            <div className="rounded-xl border border-ink/10 bg-surface-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-medium text-ink">
                  Drift threshold: {driftPct}%
                </span>
                <span className="text-xs font-mono text-ink-muted tabular-nums">
                  SIKKA-PERS-1OF1
                </span>
              </div>
              <div className="py-3">
                <input
                  type="range"
                  min={0}
                  max={10}
                  step={1}
                  value={driftPct}
                  onChange={(e) => setDriftPct(Number(e.target.value))}
                  aria-label="Portfolio drift threshold percentage"
                  className="w-full h-2 rounded-full bg-surface-tint accent-forest-deep cursor-pointer touch-pan-y focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest-deep"
                />
              </div>
              <p className="text-xs text-ink-muted">
                Drag the drift slider to inspect how equity, gold, and debt weights rebalance.
              </p>

              <div className="mt-5 grid grid-cols-3 gap-3 pt-4 border-t border-ink/10">
                <div>
                  <div className="text-xs text-ink-muted">Equity</div>
                  <div className="mt-0.5 text-xl font-semibold text-ink tabular-nums">
                    {allocation.equity}%
                  </div>
                </div>
                <div>
                  <div className="text-xs text-ink-muted">Sovereign Gold</div>
                  <div className="mt-0.5 text-xl font-semibold text-ink tabular-nums">
                    {allocation.gold}%
                  </div>
                </div>
                <div>
                  <div className="text-xs text-ink-muted">Short Debt</div>
                  <div className="mt-0.5 text-xl font-semibold text-ink tabular-nums">
                    {allocation.debt}%
                  </div>
                </div>
              </div>

              <div className="mt-4 rounded-lg bg-surface-tint px-3.5 py-2.5 text-xs text-ink-muted flex items-center justify-between gap-2">
                <span>Illustrative Sec 112A LTCG tax saved/yr</span>
                <span className="font-semibold text-ink tabular-nums">
                  ₹{allocation.estTaxSaved.toLocaleString("en-IN")}
                </span>
              </div>
            </div>
          </div>

          {/* Right column: Calibrator Inputs + Early Access Form */}
          <div className="lg:col-span-6 rounded-xl border border-ink/10 bg-surface-white p-6 sm:p-8">
            <div className="space-y-5">
              {/* Capital */}
              <div>
                <span className="block text-sm font-medium text-ink">
                  Target portfolio capital
                </span>
                <div className="mt-2 grid grid-cols-4 gap-2">
                  {CAPITAL_PRESETS.map((preset) => (
                    <button
                      key={preset.label}
                      type="button"
                      onClick={() => setCapital(preset.value)}
                      className={`min-h-[44px] rounded-lg border text-sm font-medium transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep ${
                        capital === preset.value
                          ? "bg-forest-deep text-surface-pistachio border-forest-deep"
                          : "bg-surface-white text-ink border-ink/15 hover:bg-surface-tint"
                      }`}
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Horizon + Risk */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <span className="block text-sm font-medium text-ink">
                    Investment horizon
                  </span>
                  <div className="mt-2 grid grid-cols-3 gap-2">
                    {([3, 5, 10] as const).map((yr) => (
                      <button
                        key={yr}
                        type="button"
                        onClick={() => setHorizon(yr)}
                        className={`min-h-[44px] rounded-lg border text-sm font-medium transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep ${
                          horizon === yr
                            ? "bg-forest-deep text-surface-pistachio border-forest-deep"
                            : "bg-surface-white text-ink border-ink/15 hover:bg-surface-tint"
                        }`}
                      >
                        {yr}Y{yr === 10 ? "+" : ""}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <span className="block text-sm font-medium text-ink">
                    Risk comfort
                  </span>
                  <div className="mt-2 grid grid-cols-3 gap-2">
                    {(["conservative", "balanced", "growth"] as const).map((mode) => (
                      <button
                        key={mode}
                        type="button"
                        onClick={() => setRisk(mode)}
                        className={`min-h-[44px] rounded-lg border text-xs sm:text-sm font-medium capitalize transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep ${
                          risk === mode
                            ? "bg-forest-deep text-surface-pistachio border-forest-deep"
                            : "bg-surface-white text-ink border-ink/15 hover:bg-surface-tint"
                        }`}
                      >
                        {mode === "conservative" ? "Shield" : mode === "balanced" ? "Core" : "Edge"}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Non-custodial 3-step execution clarity */}
              <div className="rounded-lg border border-ink/10 bg-surface-tint p-4">
                <div className="text-xs font-medium text-ink">
                  Non-custodial execution flow
                </div>
                <ol className="mt-2 grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs text-ink-muted">
                  <li>1. Held in your CDSL/NSDL Demat</li>
                  <li>2. Connected via official broker OAuth</li>
                  <li>3. Executed only on your 2FA approval</li>
                </ol>
              </div>

              {/* Waitlist Form */}
              {submittedLeadId ? (
                <div className="rounded-xl border border-olive-accent/30 bg-surface-pistachio p-5 text-ink">
                  <div className="flex items-start gap-3">
                    <CheckCircle2 className="w-5 h-5 text-olive-accent shrink-0 mt-0.5" aria-hidden="true" />
                    <div>
                      <div className="font-medium text-sm">
                        Charter request recorded ({submittedLeadId})
                      </div>
                      <p className="mt-1 text-xs text-ink-muted">
                        Your calibrated {allocation.equity}/{allocation.gold}/{allocation.debt} blueprint has been saved for {broker}. We will reach out to {email}.
                      </p>
                    </div>
                  </div>
                </div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-3.5 pt-2 border-t border-ink/10">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label htmlFor="studio-name" className="block text-xs font-medium text-ink mb-1">
                        Full name
                      </label>
                      <input
                        id="studio-name"
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Aarav Mehta"
                        className="w-full min-h-[44px] rounded-lg border border-ink/15 bg-surface-white px-3 text-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                      />
                    </div>
                    <div>
                      <label htmlFor="studio-email" className="block text-xs font-medium text-ink mb-1">
                        Email address
                      </label>
                      <input
                        id="studio-email"
                        type="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        placeholder="aarav@example.com"
                        className="w-full min-h-[44px] rounded-lg border border-ink/15 bg-surface-white px-3 text-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label htmlFor="studio-phone" className="block text-xs font-medium text-ink mb-1">
                        Mobile (optional)
                      </label>
                      <input
                        id="studio-phone"
                        type="tel"
                        value={phone}
                        onChange={(e) => setPhone(e.target.value)}
                        placeholder="+91 98765 43210"
                        className="w-full min-h-[44px] rounded-lg border border-ink/15 bg-surface-white px-3 text-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                      />
                    </div>
                    <div>
                      <label htmlFor="studio-broker" className="block text-xs font-medium text-ink mb-1">
                        Primary Demat broker
                      </label>
                      <select
                        id="studio-broker"
                        value={broker}
                        onChange={(e) => setBroker(e.target.value)}
                        className="w-full min-h-[44px] rounded-lg border border-ink/15 bg-surface-white px-3 text-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                      >
                        {BROKERS.map((b) => (
                          <option key={b} value={b}>
                            {b}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <label className="flex items-start gap-2.5 text-xs text-ink-muted cursor-pointer">
                    <input
                      type="checkbox"
                      checked={consent}
                      onChange={(e) => setConsent(e.target.checked)}
                      className="mt-0.5 h-4 w-4 rounded border-ink/25 accent-forest-deep focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                    />
                    <span>
                      I consent to SikkaWealth contacting me with early charter access for my direct Demat portfolio.
                    </span>
                  </label>

                  {errorMsg && (
                    <p role="alert" className="text-xs font-medium text-red-700">
                      {errorMsg}
                    </p>
                  )}

                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full min-h-[48px] rounded-lg bg-forest-deep text-surface-pistachio text-sm font-medium px-5 inline-flex items-center justify-center gap-2 hover:bg-forest-deep/90 active:scale-[0.99] transition-transform cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep"
                  >
                    {submitting ? "Saving blueprint..." : "Request charter access with this blueprint"}
                    <ArrowRight className="w-4 h-4" aria-hidden="true" />
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
