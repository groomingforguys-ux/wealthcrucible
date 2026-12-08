"use client";

import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Lock, ShieldCheck } from "lucide-react";
import {
  BillingCycle,
  ClientExactPricingQuote,
  createPaymentOrder,
  fetchCurrentClient,
  formatINR,
  requestClientOtp,
  verifyClientOtp,
  verifyPaymentOrder,
} from "@/lib/sikkaApi";

interface PaymentCheckoutPanelProps {
  planType: "SHIELD" | "CORE" | "EDGE" | "PERSONALIZED";
  pricing: ClientExactPricingQuote;
  blueprintId?: string | null;
  onUnlocked: (authToken?: string) => void;
}

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => { open: () => void };
  }
}

async function loadRazorpayScript(): Promise<boolean> {
  if (typeof window === "undefined") return false;
  if (window.Razorpay) return true;
  return new Promise((resolve) => {
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

export default function PaymentCheckoutPanel({
  planType,
  pricing,
  blueprintId,
  onUnlocked,
}: PaymentCheckoutPanelProps) {
  const [cycle, setCycle] = useState<BillingCycle>("ANNUAL");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [authClientId, setAuthClientId] = useState<string | null>(null);
  const [authToken, setAuthToken] = useState<string | undefined>(undefined);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    void fetchCurrentClient().then((me) => {
      if (me?.client_id) {
        setAuthClientId(me.client_id);
        if (me.subscription?.status === "ACTIVE") {
          setStatusMsg("Active subscription detected. Ready to unlock.");
        }
      }
    });
  }, []);

  const selectedQuote = cycle === "ANNUAL" ? pricing.annual : pricing.quarterly;

  async function handleSendOtp() {
    setErrorMsg(null);
    const digits = phone.replace(/\D/g, "").slice(-10);
    if (digits.length !== 10) {
      setErrorMsg("Enter a valid 10-digit Indian mobile number.");
      return;
    }
    setBusy(true);
    try {
      await requestClientOtp(digits);
      setOtpSent(true);
      setStatusMsg(`Verification code sent to +91 ${digits}.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not send OTP.");
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyOtp() {
    setErrorMsg(null);
    const digits = phone.replace(/\D/g, "").slice(-10);
    if (otp.trim().length < 4) {
      setErrorMsg("Enter the OTP sent to your mobile.");
      return;
    }
    setBusy(true);
    try {
      const res = await verifyClientOtp(digits, otp.trim());
      setAuthClientId(res.client_id);
      setAuthToken(res.session_token);
      setStatusMsg(`Verified account ${res.phone_masked}.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "OTP verification failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handlePayAndUnlock() {
    setErrorMsg(null);
    setBusy(true);
    try {
      const order = await createPaymentOrder(
        {
          plan_type: planType,
          billing_cycle: cycle,
          capital_inr: pricing.capital_inr,
          blueprint_id: blueprintId || undefined,
        },
        authToken
      );

      if (order.status === "PAID") {
        onUnlocked(authToken);
        return;
      }

      const checkout = order.checkout || {};
      if (order.gateway_provider === "razorpay" && checkout.key_id && checkout.order_id) {
        const loaded = await loadRazorpayScript();
        if (!loaded || !window.Razorpay) {
          throw new Error("Could not load Razorpay Checkout SDK.");
        }
        const rzp = new window.Razorpay({
          key: checkout.key_id,
          amount: checkout.amount,
          currency: checkout.currency || "INR",
          name: "Sikka Wealth",
          description: `${planType} (${cycle}) · ${formatINR(pricing.capital_inr)} Allocation`,
          order_id: checkout.order_id,
          handler: async (resp: {
            razorpay_order_id: string;
            razorpay_payment_id: string;
            razorpay_signature: string;
          }) => {
            try {
              await verifyPaymentOrder(
                {
                  gateway_order_id: resp.razorpay_order_id,
                  gateway_payment_id: resp.razorpay_payment_id,
                  gateway_signature: resp.razorpay_signature,
                },
                authToken
              );
              onUnlocked(authToken);
            } catch (vErr) {
              setErrorMsg(vErr instanceof Error ? vErr.message : "Payment verification failed.");
            }
          },
        });
        rzp.open();
        return;
      }

      if (typeof checkout.redirect_url === "string" && checkout.redirect_url) {
        window.location.href = checkout.redirect_url;
        return;
      }

      if (typeof checkout.upi_intent_uri === "string" && checkout.upi_intent_uri) {
        window.location.href = checkout.upi_intent_uri;
        return;
      }

      setStatusMsg(`Order ${order.order_id} created. Complete authorization in your bank gateway.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not initiate payment.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-xl border border-[#16230F]/15 bg-[#FFFFFF] p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.08em] text-[#5B6B54]">
            Direct Advisory Activation · {formatINR(pricing.capital_inr)} Allocation
          </div>
          <h4 className="mt-1 font-display text-xl font-medium text-[#16230F]">
            Choose your billing cadence
          </h4>
        </div>
        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#166534] bg-[#F5FCEB] border border-[#16230F]/10 px-2.5 py-1 rounded-full">
          <Lock className="w-3.5 h-3.5" />
          Exact holdings unlock on payment
        </span>
      </div>

      {/* Quarterly vs Annual Toggle — shows ONLY this client's exact payable */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {(["QUARTERLY", "ANNUAL"] as const).map((opt) => {
          const q = opt === "ANNUAL" ? pricing.annual : pricing.quarterly;
          const active = cycle === opt;
          return (
            <button
              key={opt}
              type="button"
              onClick={() => setCycle(opt)}
              className={`rounded-xl border p-4 text-left transition-all cursor-pointer active:scale-[0.98] ${
                active
                  ? "border-[#192811] bg-[#F5FCEB] ring-1 ring-[#192811]"
                  : "border-[#16230F]/15 bg-[#FFFFFF] hover:bg-[#F7F7F2]"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-[0.06em] text-[#5B6B54]">
                  {opt === "ANNUAL" ? "Annual Plan" : "Quarterly Plan"}
                </span>
                {active && <CheckCircle2 className="w-4 h-4 text-[#166534]" />}
              </div>
              <div className="mt-1.5 text-2xl font-semibold text-[#16230F] tabular-nums">
                {formatINR(q.total_payable_inr)}
              </div>
              <div className="mt-1 text-xs text-[#5B6B54] tabular-nums">
                {formatINR(q.base_amount_inr)} fee + {formatINR(q.gst_amount_inr)} GST ({q.gst_rate_pct}%)
              </div>
            </button>
          );
        })}
      </div>

      {/* Inline Mobile OTP Auth Gate before Payment */}
      {!authClientId ? (
        <div className="rounded-lg border border-[#16230F]/10 bg-[#F7F7F2] p-4 space-y-3">
          <div className="text-xs font-medium text-[#16230F]">
            Step 1: Verify your mobile number to bind this portfolio to your Demat profile
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="tel"
              inputMode="numeric"
              maxLength={10}
              value={phone}
              onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))}
              placeholder="10-digit mobile number"
              className="flex-1 min-h-[42px] rounded-lg border border-[#16230F]/20 bg-white px-3 text-sm text-[#16230F] tabular-nums"
            />
            {!otpSent ? (
              <button
                type="button"
                disabled={busy}
                onClick={handleSendOtp}
                className="min-h-[42px] px-4 rounded-lg bg-[#192811] text-[#F5FCEB] text-xs font-semibold cursor-pointer disabled:opacity-60"
              >
                {busy ? "Sending..." : "Send OTP"}
              </button>
            ) : (
              <>
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                  placeholder="Enter OTP"
                  className="w-32 min-h-[42px] rounded-lg border border-[#16230F]/20 bg-white px-3 text-sm text-[#16230F] tabular-nums"
                />
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleVerifyOtp}
                  className="min-h-[42px] px-4 rounded-lg bg-[#192811] text-[#F5FCEB] text-xs font-semibold cursor-pointer disabled:opacity-60"
                >
                  {busy ? "Verifying..." : "Verify"}
                </button>
              </>
            )}
          </div>
        </div>
      ) : (
        <button
          type="button"
          disabled={busy}
          onClick={handlePayAndUnlock}
          className="w-full min-h-[48px] rounded-xl bg-[#192811] hover:bg-[#253B1A] text-[#F5FCEB] text-sm font-semibold px-5 flex items-center justify-center gap-2 transition-transform active:scale-[0.98] cursor-pointer disabled:opacity-60"
        >
          <span>
            {busy
              ? "Initiating secure payment..."
              : `Pay ${formatINR(selectedQuote.total_payable_inr)} & Unlock Exact Portfolio`}
          </span>
          <ArrowRight className="w-4 h-4" />
        </button>
      )}

      {statusMsg && <p className="text-xs text-[#166534] font-medium">{statusMsg}</p>}
      {errorMsg && <p role="alert" className="text-xs text-red-700 font-medium">{errorMsg}</p>}

      <div className="flex items-start gap-2 text-[11px] text-[#5B6B54] pt-1 border-t border-[#16230F]/10">
        <ShieldCheck className="w-4 h-4 text-[#166534] shrink-0 mt-0.5" />
        <span>{pricing.regulatory_note}</span>
      </div>
    </div>
  );
}
