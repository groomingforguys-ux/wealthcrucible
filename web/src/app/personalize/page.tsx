"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  ShieldCheck,
  Sliders,
  Sparkles,
} from "lucide-react";
import {
  computeDynamicSip,
  generateTransitionPlan,
  previewTaxHarvest,
  proposeWithConsent,
  runPortfolioXRay,
  SAMPLE_CONCENTRATED_IT_DEMAT,
  SAMPLE_REGULAR_MF_PORTFOLIO,
  solvePersonalizedTarget,
  submitRiskProfile,
  uploadCasPdf,
} from "@/lib/personalizationApi";
import {
  clearWebClientSession,
  executeWebProposal,
  fetchWebOnboardingStatus,
  loadWebClientSession,
  signInWebCognito,
  signUpWebCognito,
  type WebClientSession,
  type WebOnboardingGate,
} from "@/lib/cognitoAuth";
import type {
  ClientRegulatoryMode,
  ExternalHoldingLot,
  HouseholdContext,
  RiskProfileResponse,
  SolveTargetResponse,
  TaxHarvestResponse,
  TransitionPlanResponse,
  XRayResponse,
} from "@/types/personalization";
import type { SimulationLeg } from "@/types/threeBaskets";

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString("en-IN")}`;
}

function PersonalizeStudioContent() {
  const searchParams = useSearchParams();
  const initialBasket = searchParams.get("basket") || "multi-asset-balanced";

  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Step 1: X-Ray & CAS Upload
  const [lots, setLots] = useState<ExternalHoldingLot[]>(SAMPLE_REGULAR_MF_PORTFOLIO);
  const [xray, setXray] = useState<XRayResponse | null>(null);
  const [casPassword, setCasPassword] = useState<string>("");
  const [casStatus, setCasStatus] = useState<string | null>(null);

  // Step 2: Risk & Household
  const [regulatoryMode, setRegulatoryMode] = useState<ClientRegulatoryMode>("ADVISORY");
  const [horizonYears, setHorizonYears] = useState(8);
  const [drawdownTol, setDrawdownTol] = useState(20);
  const [household, setHousehold] = useState<HouseholdContext>({
    physical_real_estate_inr: 3500000,
    employer_tickers: ["INFY"],
    employer_stock_inr: 1128000,
    existing_sgb_gold_inr: 400000,
    liquid_cash_fd_inr: 600000,
  });
  const [riskResult, setRiskResult] = useState<RiskProfileResponse | null>(null);

  // Step 3: Overlay Solver
  const [basketSlug, setBasketSlug] = useState(initialBasket);
  const [capitalInr, setCapitalInr] = useState(500000);
  const [monthlySipInr, setMonthlySipInr] = useState(25000);
  const [excludedIsins, setExcludedIsins] = useState<string[]>(["INFY"]);
  const [doNotSellIsins, setDoNotSellIsins] = useState<string[]>([]);
  const [glidePathDate, setGlidePathDate] = useState<string>("");
  const [allowOverride, setAllowOverride] = useState(false);
  const [solvedTarget, setSolvedTarget] = useState<SolveTargetResponse | null>(null);
  const [dynamicSipLegs, setDynamicSipLegs] = useState<SimulationLeg[]>([]);

  // Step 4: Transition, Tax Harvest & Consent
  const [transitionPlan, setTransitionPlan] = useState<TransitionPlanResponse | null>(null);
  const [taxHarvest, setTaxHarvest] = useState<TaxHarvestResponse | null>(null);
  const [kycVerified, setKycVerified] = useState(true);
  const [mitcAccepted, setMitcAccepted] = useState(false);
  const [agreementSigned, setAgreementSigned] = useState(false);
  const [consentResult, setConsentResult] = useState<{
    proposal_id: string;
    order_count: number;
    dry_run: boolean;
    is_preview?: boolean;
  } | null>(null);
  const [execResult, setExecResult] = useState<string | null>(null);
  const [executing, setExecuting] = useState(false);

  const [clientSession, setClientSession] = useState<WebClientSession | null>(null);
  const [onboardingGate, setOnboardingGate] = useState<WebOnboardingGate | null>(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authMsg, setAuthMsg] = useState<string | null>(null);
  const [authBusy, setAuthBusy] = useState(false);

  useEffect(() => {
    const stored = loadWebClientSession();
    if (stored) {
      setClientSession(stored);
      fetchWebOnboardingStatus(stored.token).then(setOnboardingGate).catch(() => null);
    }
  }, []);

  useEffect(() => {
    runPortfolioXRay({ lots, household })
      .then((res) => {
        setXray(res);
        setErrorMsg(null);
      })
      .catch((err: unknown) => setErrorMsg(err instanceof Error ? err.message : "X-Ray failed"));
  }, [lots, household]);

  async function handleCasFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg(null);
    setCasStatus("Parsing CAS PDF in memory...");
    try {
      const res = await uploadCasPdf(file, casPassword, basketSlug);
      setLots(res.lots);
      setXray(res.xray);
      const regCount = res.lots.filter((l) => l.plan_type === "REGULAR").length;
      const dirCount = res.lots.filter((l) => l.plan_type === "DIRECT").length;
      setCasStatus(`Parsed ${res.lot_count} holdings (${regCount} Regular, ${dirCount} Direct) in-memory.`);
    } catch (err: unknown) {
      setCasStatus(null);
      setErrorMsg(err instanceof Error ? err.message : "CAS PDF parse failed");
    }
  }

  async function handleRunRiskProfile() {
    setErrorMsg(null);
    const clientJwt =
      typeof window !== "undefined" ? window.sessionStorage.getItem("sikka_client_jwt") || "" : "";
    if (clientJwt) {
      try {
        const res = await submitRiskProfile(
          {
            external_user_id: "sikka-studio-demo",
            full_name: "Aarav Mehta",
            pan: "ABCDE1234F",
            regulatory_mode: regulatoryMode,
            household,
            answers: {
              horizon_years: horizonYears,
              max_drawdown_tolerance_pct: drawdownTol,
              liquidity_need_12m_pct: 10,
              income_stability: "HIGH",
              leverage_or_emi_pct: 15,
              equity_experience_years: 5,
            },
          },
          clientJwt
        );
        setRiskResult(res);
        if (regulatoryMode === "DISTRIBUTOR") {
          setBasketSlug("mf-wealth-core");
        } else if (res.recommended_mf_basket && !searchParams.get("basket")) {
          setBasketSlug(res.recommended_mf_basket);
        } else if (basketSlug === "mf-wealth-core") {
          setBasketSlug(res.recommended_mf_basket || "mf-balanced-direct");
        }
      } catch (err: unknown) {
        setErrorMsg(err instanceof Error ? err.message : "Risk profile failed");
        return;
      }
    } else {
      // Anonymous preview mode: compute deterministic Risk & IPS locally without unauthenticated DB write
      const score = Math.max(1, Math.min(100, Math.round(horizonYears * 2.5 + (drawdownTol / 50) * 30 + 13.5 + 15 + 6.25)));
      const tier = score < 40 ? "CONSERVATIVE" : score < 70 ? "BALANCED" : "AGGRESSIVE";
      const recommendedMf =
        regulatoryMode === "DISTRIBUTOR"
          ? "mf-wealth-core"
          : tier === "CONSERVATIVE"
            ? "mf-conservative-direct"
            : tier === "BALANCED"
              ? "mf-balanced-direct"
              : "mf-aggressive-direct";
      setRiskResult({
        client_id: "preview-client",
        risk_score: score,
        risk_tier: tier,
        recommended_mf_basket: recommendedMf,
        allowed_baskets:
          regulatoryMode === "DISTRIBUTOR"
            ? ["mf-wealth-core"]
            : [
                "mf-aggressive-direct",
                "mf-balanced-direct",
                "mf-conservative-direct",
                "equity-core",
                "multi-asset-balanced",
                "mf-wealth-core-direct",
              ],
        ips_json: {
          client_name: "Preview Client",
          regulatory_mode: regulatoryMode,
          risk_tier: tier,
          target_volatility_band_pct: tier === "CONSERVATIVE" ? "5% – 9% annualized" : tier === "BALANCED" ? "8% – 13% annualized" : "12% – 20% annualized",
          max_drawdown_expectation_pct: tier === "CONSERVATIVE" ? "-6% to -10%" : tier === "BALANCED" ? "-10% to -16%" : "-15% to -25%",
          rebalance_cadence: tier === "CONSERVATIVE" ? "MONTHLY" : tier === "BALANCED" ? "QUARTERLY" : "ANNUAL",
          sebi_disclosure: regulatoryMode === "DISTRIBUTOR" ? "AMFI MFD Regular Plan Mandate" : "SEBI RIA/RA Advisory Mandate",
        },
        expires_at: new Date(Date.now() + 365 * 86400000).toISOString(),
      });
      if (regulatoryMode === "DISTRIBUTOR") {
        setBasketSlug("mf-wealth-core");
      } else if (!searchParams.get("basket") || basketSlug === "mf-wealth-core") {
        setBasketSlug(recommendedMf);
      }
    }
    setStep(3);
  }

  async function handleSolveTarget() {
    setErrorMsg(null);
    try {
      const score = riskResult?.risk_score ?? 62;
      const tier = riskResult?.risk_tier ?? "BALANCED";
      const res = await solvePersonalizedTarget({
        client_id: riskResult?.client_id,
        basket_slug: basketSlug,
        regulatory_mode: regulatoryMode,
        risk_score: score,
        risk_tier: tier,
        household,
        constraints: {
          capital_inr: capitalInr,
          monthly_sip_inr: monthlySipInr,
          excluded_isins: excludedIsins,
          excluded_sectors: [],
          do_not_sell_isins: doNotSellIsins,
          max_single_weight_bps: 1200,
          annual_ltcg_tax_budget_inr: 125000,
          glide_path_target_date: glidePathDate || null,
          allow_suitability_override: allowOverride,
          override_acknowledgement: allowOverride
            ? { acknowledged_at: new Date().toISOString(), reason: "Client confirmed higher drawdown risk" }
            : null,
        },
      });
      setSolvedTarget(res);
      if (monthlySipInr > 0) {
        const sipRes = await computeDynamicSip({
          basket_slug: basketSlug,
          monthly_sip_inr: monthlySipInr,
          current_holdings_inr: {},
        });
        setDynamicSipLegs(sipRes.legs);
      }
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Target solve failed");
    }
  }

  async function handleBuildTransitionAndHarvest() {
    if (!solvedTarget) return;
    setErrorMsg(null);
    try {
      const [tp, th] = await Promise.all([
        generateTransitionPlan({
          client_id: riskResult?.client_id ?? "demo-client",
          target_allocation_id: solvedTarget.target_allocation_id,
          legacy_lots: lots,
          target_weights: solvedTarget.target_weights,
          do_not_sell_isins: doNotSellIsins,
          annual_ltcg_tax_budget_inr: 125000,
        }),
        previewTaxHarvest({ lots, ltcg_used_ytd_inr: 0 }),
      ]);
      setTransitionPlan(tp);
      setTaxHarvest(th);
      setStep(4);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Transition planner failed");
    }
  }

  async function handleWebSignIn(e: React.FormEvent) {
    e.preventDefault();
    setAuthMsg(null);
    setAuthBusy(true);
    try {
      const sess = await signInWebCognito(authEmail.trim(), authPassword);
      setClientSession(sess);
      setAuthPassword("");
      setAuthModalOpen(false);
      fetchWebOnboardingStatus(sess.token).then(setOnboardingGate).catch(() => null);
    } catch (err: unknown) {
      setAuthMsg(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleWebSignUp() {
    setAuthMsg(null);
    setAuthBusy(true);
    try {
      await signUpWebCognito(authEmail.trim(), authPassword);
      setAuthMsg("Account created in AWS Cognito. Confirm your email/OTP, then sign in.");
    } catch (err: unknown) {
      setAuthMsg(err instanceof Error ? err.message : "Sign-up failed");
    } finally {
      setAuthBusy(false);
    }
  }

  function handleWebSignOut() {
    clearWebClientSession();
    setClientSession(null);
    setOnboardingGate(null);
    setExecResult(null);
  }

  async function handleSubmitConsent() {
    if (!solvedTarget) return;
    setErrorMsg(null);
    setExecResult(null);
    const clientJwt = clientSession?.token || "";
    if (!clientJwt) {
      setConsentResult({
        proposal_id: `preview-prop-${Date.now().toString(36)}`,
        order_count: solvedTarget.order_plan.legs.length,
        dry_run: true,
        is_preview: true,
      });
      return;
    }
    try {
      const res = await proposeWithConsent(
        {
          client_id: onboardingGate?.client_id ?? riskResult?.client_id ?? "demo-client",
          basket_slug: basketSlug,
          regulatory_mode: regulatoryMode,
          kyc_verified: kycVerified,
          mitc_accepted: mitcAccepted,
          agreement_signed: agreementSigned,
          legs: solvedTarget.order_plan.legs,
          target_weights: Object.fromEntries(
            solvedTarget.target_weights.map((w) => [w.instrument_id, w.target_weight_bps / 10000])
          ),
        },
        clientJwt
      );
      setConsentResult({ ...res, is_preview: false });
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Consent proposal failed");
    }
  }

  async function handleExecuteProposal() {
    if (!consentResult || consentResult.is_preview || !clientSession) return;
    setExecuting(true);
    setErrorMsg(null);
    try {
      const res = await executeWebProposal(consentResult.proposal_id, clientSession.token);
      setExecResult(`Executed proposal ${res.proposal_id} (status: ${res.status}).`);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Proposal execution failed");
    } finally {
      setExecuting(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#FFFFFF] text-[#182418]">
      <header className="border-b border-[#192811]/10 bg-[#F7F7F2]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-5">
          <div>
            <Link href="/baskets" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#4E5C48] hover:text-[#182418]">
              ← 3-Basket Showcase
            </Link>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#182418]">
              Sikka Personalized Portfolio Studio
            </h1>
            <p className="mt-0.5 text-xs text-[#4E5C48]">
              4-step SEBI-compliant personalization across Equity, Multi-Asset, and Mutual Funds
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex gap-1.5">
              {([
                [1, "1. X-Ray"],
                [2, "2. Risk & IPS"],
                [3, "3. Overlay Solver"],
                [4, "4. Transition & Consent"],
              ] as const).map(([idx, label]) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setStep(idx)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition active:scale-[0.98] ${
                    step === idx
                      ? "bg-[#182418] text-[#DFF264]"
                      : "border border-[#192811]/15 bg-[#FFFFFF] text-[#4E5C48]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
            {clientSession ? (
              <div className="flex items-center gap-2 rounded-full border border-[#182418]/15 bg-[#FFFFFF] px-3 py-1 text-xs">
                <span className="font-medium text-[#182418]">{clientSession.email || "Signed In"}</span>
                <button
                  type="button"
                  onClick={handleWebSignOut}
                  className="text-[#6B756B] underline hover:text-[#182418]"
                >
                  Sign out
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setAuthModalOpen(true)}
                className="rounded-full bg-[#182418] px-3.5 py-1.5 text-xs font-semibold text-[#DFF264] transition hover:opacity-90"
              >
                Client Sign In
              </button>
            )}
          </div>
        </div>
      </header>

      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#182418]/40 px-4">
          <div className="w-full max-w-sm rounded-2xl border border-[#182418]/12 bg-[#FFFFFF] p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-[#182418]">Client Sign In (AWS Cognito)</h2>
              <button
                type="button"
                onClick={() => setAuthModalOpen(false)}
                className="text-xs text-[#6B756B] hover:text-[#182418]"
              >
                Close
              </button>
            </div>
            <p className="mt-1 text-xs text-[#6B756B]">
              Sign in with your Sikka Wealth account to create live SEBI-gated proposals and execute orders.
            </p>
            {authMsg && (
              <div className="mt-3 rounded-xl border border-[#182418]/15 bg-[#F5FCEB] px-3 py-2 text-xs text-[#182418]">
                {authMsg}
              </div>
            )}
            <form onSubmit={handleWebSignIn} className="mt-4 space-y-3">
              <input
                type="email"
                required
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
                placeholder="Email"
                className="w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
              />
              <input
                type="password"
                required
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
                placeholder="Password"
                className="w-full rounded-xl border border-[#182418]/15 px-3 py-2 text-sm outline-none focus:border-[#182418]"
              />
              <div className="flex gap-2">
                <button
                  type="submit"
                  disabled={authBusy}
                  className="flex-1 rounded-full bg-[#182418] py-2 text-xs font-semibold text-[#DFF264] disabled:opacity-50"
                >
                  {authBusy ? "Signing in…" : "Sign In"}
                </button>
                <button
                  type="button"
                  disabled={authBusy}
                  onClick={handleWebSignUp}
                  className="rounded-full border border-[#182418]/20 px-4 py-2 text-xs font-medium text-[#182418] disabled:opacity-50"
                >
                  Sign Up
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        {errorMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-xs font-medium text-red-800">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            {errorMsg}
          </div>
        )}

        {/* STEP 1: PORTFOLIO X-RAY */}
        {step === 1 && (
          <section className="space-y-6 rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Step 1 — Portfolio X-Ray Diagnostic</h2>
                <p className="text-xs text-[#4E5C48]">
                  Load a sample CAS / Demat portfolio to inspect Regular-plan TER drag, concentration, and asset skew.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setLots(SAMPLE_REGULAR_MF_PORTFOLIO)}
                  className="rounded-full border border-[#192811]/20 bg-[#F7F7F2] px-3.5 py-1.5 text-xs font-medium hover:bg-[#F4F6F0]"
                >
                  Sample Regular MF Portfolio (₹18L)
                </button>
                <button
                  type="button"
                  onClick={() => setLots(SAMPLE_CONCENTRATED_IT_DEMAT)}
                  className="rounded-full border border-[#192811]/20 bg-[#F7F7F2] px-3.5 py-1.5 text-xs font-medium hover:bg-[#F4F6F0]"
                >
                  Sample Concentrated IT Demat Portfolio (₹25L)
                </button>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-dashed border-[#192811]/25 bg-[#F7F7F2]/60 p-4 text-xs">
              <div>
                <div className="font-semibold text-[#182418]">Upload CAS PDF (CAMS / KFintech / CDSL / NSDL)</div>
                <div className="text-[#4E5C48]">Parsed strictly in-memory; PDF &amp; password are never stored or logged.</div>
                {casStatus && <div className="mt-1 font-medium text-[#0D9468]">{casStatus}</div>}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="password"
                  value={casPassword}
                  onChange={(e) => setCasPassword(e.target.value)}
                  placeholder="CAS PAN / Password"
                  className="w-40 rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-3 py-1.5 text-xs"
                />
                <label className="cursor-pointer rounded-full bg-[#182418] px-3.5 py-1.5 font-medium text-[#F5FCEB]">
                  Choose PDF
                  <input type="file" accept="application/pdf" onChange={handleCasFileChange} className="hidden" />
                </label>
              </div>
            </div>

            {xray && (
              <>
                <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                  <div className="rounded-xl bg-[#F7F7F2] p-4 text-xs">
                    <div className="text-[#6B756B]">Imported Value</div>
                    <div className="mt-1 text-lg font-semibold tabular-nums">{formatINR(xray.total_value_inr)}</div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-4 text-xs">
                    <div className="text-[#6B756B]">Annual Commission Drag</div>
                    <div className="mt-1 text-lg font-semibold text-amber-700 tabular-nums">
                      {formatINR(xray.annual_commission_drag_inr)}/yr
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-4 text-xs">
                    <div className="text-[#6B756B]">5Y Compounded Drag</div>
                    <div className="mt-1 text-lg font-semibold text-red-700 tabular-nums">
                      {formatINR(xray.five_year_compounded_drag_inr)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-4 text-xs">
                    <div className="text-[#6B756B]">TRI Benchmark Gap</div>
                    <div className="mt-1 text-lg font-semibold tabular-nums">{xray.tri_benchmark_gap_pct}%</div>
                  </div>
                </div>

                {(xray.concentration_alerts.length > 0 || xray.overlap_alerts.length > 0) && (
                  <div className="space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
                    <div className="font-semibold">Diagnostic Alerts</div>
                    {xray.concentration_alerts.map((a) => (
                      <div key={a.isin}>
                        • {a.name} ({a.weight_pct}%): {a.reason}
                      </div>
                    ))}
                    {xray.overlap_alerts.map((msg, i) => (
                      <div key={i}>• {msg}</div>
                    ))}
                  </div>
                )}
              </>
            )}

            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setStep(2)}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#F5FCEB] active:scale-[0.98]"
              >
                Continue to Risk &amp; Household Profile
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </section>
        )}

        {/* STEP 2: RISK PROFILE & HOUSEHOLD CONTEXT */}
        {step === 2 && (
          <section className="space-y-6 rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <h2 className="text-lg font-semibold">Step 2 — Risk Profile, Household Context &amp; SEBI Mode</h2>
            <div className="grid gap-6 md:grid-cols-2">
              <div className="space-y-4 text-xs">
                <div>
                  <label className="font-medium text-[#4E5C48]">SEBI Regulatory Mode</label>
                  <div className="mt-2 flex gap-2">
                    {(["ADVISORY", "DISTRIBUTOR"] as ClientRegulatoryMode[]).map((m) => (
                      <button
                        key={m}
                        type="button"
                        onClick={() => setRegulatoryMode(m)}
                        className={`rounded-full px-4 py-2 font-medium ${
                          regulatoryMode === m
                            ? "bg-[#182418] text-[#DFF264]"
                            : "border border-[#192811]/15 bg-[#F7F7F2] text-[#4E5C48]"
                        }`}
                      >
                        {m === "ADVISORY" ? "ADVISORY (SEBI RIA/RA Direct)" : "DISTRIBUTOR (AMFI MFD Regular)"}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="font-medium text-[#4E5C48]">Goal Horizon (Years): {horizonYears}y</label>
                  <input
                    type="range"
                    min={1}
                    max={25}
                    value={horizonYears}
                    onChange={(e) => setHorizonYears(Number(e.target.value))}
                    className="mt-1 w-full"
                  />
                </div>

                <div>
                  <label className="font-medium text-[#4E5C48]">Max Drawdown Tolerance: {drawdownTol}%</label>
                  <input
                    type="range"
                    min={5}
                    max={45}
                    value={drawdownTol}
                    onChange={(e) => setDrawdownTol(Number(e.target.value))}
                    className="mt-1 w-full"
                  />
                </div>
              </div>

              <div className="space-y-3 rounded-xl bg-[#F7F7F2] p-4 text-xs">
                <div className="font-semibold text-[#182418]">Household Balance Sheet Context</div>
                <label className="block">
                  Physical Real Estate (₹):
                  <input
                    type="number"
                    value={household.physical_real_estate_inr}
                    onChange={(e) =>
                      setHousehold((h) => ({ ...h, physical_real_estate_inr: Number(e.target.value) || 0 }))
                    }
                    className="mt-1 w-full rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-3 py-1.5 tabular-nums"
                  />
                </label>
                <label className="block">
                  Existing SGB / Gold (₹):
                  <input
                    type="number"
                    value={household.existing_sgb_gold_inr}
                    onChange={(e) =>
                      setHousehold((h) => ({ ...h, existing_sgb_gold_inr: Number(e.target.value) || 0 }))
                    }
                    className="mt-1 w-full rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-3 py-1.5 tabular-nums"
                  />
                </label>
                <label className="block">
                  Employer Stock / ESOP Value (₹):
                  <input
                    type="number"
                    value={household.employer_stock_inr}
                    onChange={(e) =>
                      setHousehold((h) => ({ ...h, employer_stock_inr: Number(e.target.value) || 0 }))
                    }
                    className="mt-1 w-full rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-3 py-1.5 tabular-nums"
                  />
                </label>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={handleRunRiskProfile}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#F5FCEB] active:scale-[0.98]"
              >
                Generate Risk Score &amp; IPS
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </section>
        )}

        {/* STEP 3: CONSTRAINT OVERLAY & TARGET SOLVER */}
        {step === 3 && (
          <section className="space-y-6 rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Step 3 — Constraint Overlay &amp; Live Target Solver</h2>
                {riskResult && (
                  <p className="text-xs text-[#0D9468]">
                    IPS Active: Score {riskResult.risk_score}/100 ({riskResult.risk_tier}) • {riskResult.ips_json.target_volatility_band_pct}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={handleSolveTarget}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-4 py-2 text-xs font-semibold text-[#DFF264] active:scale-[0.98]"
              >
                <Sliders className="h-3.5 w-3.5" />
                Solve Personalized Target
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-4 text-xs">
              <label className="block">
                Target Basket:
                <select
                  value={basketSlug}
                  onChange={(e) => setBasketSlug(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#192811]/20 bg-[#FFFFFF] px-3 py-2"
                >
                  {regulatoryMode === "ADVISORY" ? (
                    <>
                      <option value="mf-aggressive-direct">Sikka Aggressive MF (Direct — 80% Equity)</option>
                      <option value="mf-balanced-direct">Sikka Balanced MF (Direct — 55% Equity)</option>
                      <option value="mf-conservative-direct">Sikka Conservative MF (Direct — 35% Equity)</option>
                      <option value="equity-core">Sikka Equity Core (Pure Sleeve Blend — Direct Stocks)</option>
                      <option value="multi-asset-balanced">Sikka Multi-Asset (RIA Direct)</option>
                      <option value="mf-wealth-core-direct">Sikka MF Core (Direct)</option>
                    </>
                  ) : (
                    <option value="mf-wealth-core">Sikka MF Core (MFD Regular)</option>
                  )}
                </select>
              </label>

              <label className="block">
                Investment Capital (₹):
                <input
                  type="number"
                  value={capitalInr}
                  onChange={(e) => setCapitalInr(Number(e.target.value) || 100000)}
                  className="mt-1 w-full rounded-lg border border-[#192811]/20 px-3 py-2 tabular-nums"
                />
              </label>

              <label className="block">
                Monthly SIP (₹):
                <input
                  type="number"
                  value={monthlySipInr}
                  onChange={(e) => setMonthlySipInr(Number(e.target.value) || 0)}
                  className="mt-1 w-full rounded-lg border border-[#192811]/20 px-3 py-2 tabular-nums"
                />
              </label>

              <label className="block">
                Glide-Path Goal Date (Optional):
                <input
                  type="date"
                  value={glidePathDate}
                  onChange={(e) => setGlidePathDate(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#192811]/20 px-3 py-2"
                />
              </label>
            </div>

            <div className="flex flex-wrap items-center gap-4 text-xs">
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={excludedIsins.includes("INFY")}
                  onChange={(e) =>
                    setExcludedIsins(e.target.checked ? ["INFY"] : [])
                  }
                />
                Exclude Employer Stock (INFY)
              </label>
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={doNotSellIsins.includes("HDFCBANK")}
                  onChange={(e) =>
                    setDoNotSellIsins(e.target.checked ? ["HDFCBANK"] : [])
                  }
                />
                Lock HDFCBANK (Do-Not-Sell)
              </label>
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={allowOverride}
                  onChange={(e) => setAllowOverride(e.target.checked)}
                />
                Log Suitability Override (if Conservative)
              </label>
            </div>

            {solvedTarget && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
                  <div className="rounded-xl bg-[#F7F7F2] p-3">
                    <div className="text-[#6B756B]">Suitability</div>
                    <div className="mt-0.5 font-semibold">{solvedTarget.suitability_status}</div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-3">
                    <div className="text-[#6B756B]">Tracking Error</div>
                    <div className="mt-0.5 font-semibold tabular-nums">{solvedTarget.tracking_error_bps} bps</div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-3">
                    <div className="text-[#6B756B]">Max Weight Error</div>
                    <div className="mt-0.5 font-semibold tabular-nums">±{solvedTarget.order_plan.max_weight_error_pct}%</div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-3">
                    <div className="text-[#6B756B]">Deployed / Buffer</div>
                    <div className="mt-0.5 font-semibold tabular-nums">
                      {formatINR(solvedTarget.order_plan.deployed_amount_inr)} / {formatINR(solvedTarget.order_plan.cash_buffer_inr)}
                    </div>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-[#192811]/10 p-4">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#192811]/10 text-[#6B756B]">
                        <th className="py-2 pr-3">Symbol</th>
                        <th className="py-2 pr-3">Sleeve</th>
                        <th className="py-2 pr-3 text-right">Base %</th>
                        <th className="py-2 pr-3 text-right">Personalized %</th>
                        <th className="py-2 text-right">Order Qty / Amt</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#192811]/8">
                      {solvedTarget.target_weights.map((tw) => {
                        const leg = solvedTarget.order_plan.legs.find((l) => l.instrument_id === tw.instrument_id);
                        return (
                          <tr key={tw.instrument_id}>
                            <td className="py-2 pr-3 font-medium">{tw.symbol}</td>
                            <td className="py-2 pr-3 text-[#4E5C48]">{tw.sleeve}</td>
                            <td className="py-2 pr-3 text-right tabular-nums">{(tw.base_weight_bps / 100).toFixed(1)}%</td>
                            <td className="py-2 pr-3 text-right font-semibold tabular-nums">
                              {(tw.target_weight_bps / 100).toFixed(1)}%
                            </td>
                            <td className="py-2 text-right tabular-nums">
                              {leg
                                ? tw.execution_rail === "DEMAT_EXCHANGE"
                                  ? `${leg.quantity_or_amount} sh`
                                  : formatINR(leg.quantity_or_amount)
                                : "—"}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {dynamicSipLegs.length > 0 && (
                  <div className="rounded-xl bg-[#F5FCEB] p-4 text-xs">
                    <div className="font-semibold text-[#182418]">
                      Dynamic SIP Router ({formatINR(monthlySipInr)}/mo → underweight sleeves first):
                    </div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {dynamicSipLegs.map((l) => (
                        <span key={l.instrument_id} className="rounded-full bg-[#FFFFFF] px-3 py-1 border border-[#192811]/10 tabular-nums">
                          {l.symbol}: {l.execution_rail === "DEMAT_EXCHANGE" ? `${l.quantity_or_amount} sh` : formatINR(l.quantity_or_amount)}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={handleBuildTransitionAndHarvest}
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#F5FCEB] active:scale-[0.98]"
                  >
                    Generate Tax-Aware Transition &amp; Q4 Harvest
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            )}
          </section>
        )}

        {/* STEP 4: TRANSITION, TAX HARVEST & SEBI CONSENT */}
        {step === 4 && (
          <section className="space-y-6 rounded-2xl border border-[#192811]/12 bg-[#FFFFFF] p-6">
            <h2 className="text-lg font-semibold">Step 4 — Phased Transition Calendar, Q4 Tax Harvest &amp; SEBI Consent</h2>

            {transitionPlan && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 text-xs">
                  <div className="rounded-xl bg-[#ECFDF5] p-3">
                    <div className="text-[#065F46]">Tax Saved vs Immediate Switch</div>
                    <div className="mt-0.5 text-lg font-semibold text-[#065F46] tabular-nums">
                      {formatINR(transitionPlan.tax_saved_vs_immediate_inr)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#ECFDF5] p-3">
                    <div className="text-[#065F46]">Exit Load Saved</div>
                    <div className="mt-0.5 text-lg font-semibold text-[#065F46] tabular-nums">
                      {formatINR(transitionPlan.exit_load_saved_inr)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#F7F7F2] p-3">
                    <div className="text-[#6B756B]">Transition Legs</div>
                    <div className="mt-0.5 text-lg font-semibold tabular-nums">{transitionPlan.legs.length}</div>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-[#192811]/10 p-4">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#192811]/10 text-[#6B756B]">
                        <th className="py-2 pr-3">Holding</th>
                        <th className="py-2 pr-3">Action</th>
                        <th className="py-2 pr-3">Unlock Date</th>
                        <th className="py-2 pr-3 text-right">Value</th>
                        <th className="py-2">Reason</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#192811]/8">
                      {transitionPlan.legs.map((leg) => (
                        <tr key={leg.id}>
                          <td className="py-2 pr-3 font-medium">{leg.name}</td>
                          <td className="py-2 pr-3">
                            <span className="rounded bg-[#F7F7F2] px-2 py-0.5 font-semibold">{leg.action}</span>
                          </td>
                          <td className="py-2 pr-3 tabular-nums">{leg.scheduled_date}</td>
                          <td className="py-2 pr-3 text-right tabular-nums">{formatINR(leg.estimated_value_inr)}</td>
                          <td className="py-2 text-[#4E5C48]">{leg.reason}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {taxHarvest && (
              <div className="rounded-xl border border-[#192811]/10 bg-[#F7F7F2] p-4 text-xs">
                <div className="flex items-center gap-2 font-semibold">
                  <Sparkles className="h-4 w-4 text-[#0D9468]" />
                  Q4 FY Sec 112A Tax-Gain Harvest Preview: {formatINR(taxHarvest.harvestable_ltcg_gain_inr)} step-up (~{formatINR(taxHarvest.estimated_tax_saved_inr)} saved)
                </div>
              </div>
            )}

            <div className="space-y-3 rounded-xl border border-[#192811]/15 bg-[#F5FCEB]/60 p-4 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-semibold">
                  <ShieldCheck className="h-4 w-4 text-[#0D9468]" />
                  Execution Rail Preview &amp; SEBI Consent Gate
                </div>
                <span className="rounded-full bg-[#182418] px-2.5 py-0.5 text-[10px] font-semibold text-[#DFF264]">
                  {basketSlug.startsWith("mf-") ? "BSE StAR MF v2.0 / MfAPIs" : "DhanHQ v2 / Zerodha Kite"} • DRY RUN
                </span>
              </div>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={kycVerified} onChange={(e) => setKycVerified(e.target.checked)} />
                KYC / PAN Verified
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={mitcAccepted} onChange={(e) => setMitcAccepted(e.target.checked)} />
                I accept the SEBI Most Important Terms &amp; Conditions (MITC)
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={agreementSigned} onChange={(e) => setAgreementSigned(e.target.checked)} />
                I sign the {regulatoryMode === "ADVISORY" ? "RIA Advisory" : "MFD Execution"} Consent
              </label>
              {onboardingGate && (
                <div className="text-[11px] text-[#4E5C48]">
                  SEBI Pre-Advice Gate: <strong className="text-[#182418]">{onboardingGate.onboarding_status}</strong> · KRA: {onboardingGate.kra_status} · eSign: {onboardingGate.esign_status}
                </div>
              )}
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={!mitcAccepted || !agreementSigned || !solvedTarget}
                  onClick={handleSubmitConsent}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#182418] px-5 py-2.5 text-xs font-semibold text-[#DFF264] disabled:opacity-40"
                >
                  <FileCheck2 className="h-3.5 w-3.5" />
                  {clientSession ? "Create Approved Proposal" : "Preview Dry-Run Proposal"}
                </button>
                {!clientSession && (
                  <button
                    type="button"
                    onClick={() => setAuthModalOpen(true)}
                    className="rounded-full border border-[#182418]/20 bg-[#FFFFFF] px-4 py-2 text-xs font-medium text-[#182418]"
                  >
                    Sign In for Live Execution
                  </button>
                )}
              </div>
              {consentResult && (
                <div className="space-y-2 pt-1">
                  <div className="flex items-center gap-2 font-semibold text-[#065F46]">
                    <CheckCircle2 className="h-4 w-4" />
                    Proposal {consentResult.proposal_id} created ({consentResult.order_count} orders, DRY_RUN={String(consentResult.dry_run)}).
                  </div>
                  {!consentResult.is_preview && clientSession && (
                    <button
                      type="button"
                      disabled={executing}
                      onClick={handleExecuteProposal}
                      className="rounded-full border border-[#182418] bg-[#FFFFFF] px-4 py-1.5 text-xs font-semibold text-[#182418] transition hover:bg-[#182418] hover:text-[#DFF264] disabled:opacity-50"
                    >
                      {executing ? "Executing…" : "Execute Approved Proposal"}
                    </button>
                  )}
                  {execResult && (
                    <div className="text-xs font-medium text-[#182418]">{execResult}</div>
                  )}
                </div>
              )}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}

export default function PersonalizeStudioPage() {
  return (
    <Suspense fallback={<div className="p-10 text-xs text-[#4E5C48]">Loading Personalize Studio...</div>}>
      <PersonalizeStudioContent />
    </Suspense>
  );
}
