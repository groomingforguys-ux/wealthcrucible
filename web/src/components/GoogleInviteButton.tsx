"use client";

import { useEffect, useId, useRef, useState } from "react";

interface GoogleIdApi {
  initialize: (config: {
    client_id: string;
    callback: (response: { credential?: string }) => void;
    auto_select?: boolean;
    cancel_on_tap_outside?: boolean;
  }) => void;
  renderButton: (
    parent: HTMLElement,
    options: Record<string, unknown>
  ) => void;
}

const GOOGLE_CLIENT_ID = (
  process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || ""
).trim();
const GSI_SCRIPT_SRC = (
  process.env.NEXT_PUBLIC_GOOGLE_GSI_SCRIPT_URL || ""
).trim();
const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(
  /\/+$/,
  ""
);
const STORAGE_KEY = "sikka_invite_confirmed_v1";

interface ConfirmedInvite {
  name: string;
  email: string;
  alreadyRegistered?: boolean;
}

export interface XraySummaryPayload {
  totalInr: number;
  regularMfInr: number;
  annualDragInr: number;
}

export type WaitlistLeadTier = "priority_xray" | "feeder_xray" | "general";

interface GoogleInviteButtonProps {
  variant?: "light" | "dark";
  compact?: boolean;
  utmSource?: string;
  ctaLabel?: string;
  leadTier?: WaitlistLeadTier;
  xraySummary?: XraySummaryPayload;
  onConfirmed?: (invite: ConfirmedInvite) => void;
}

function getGoogleIdApi(): GoogleIdApi | undefined {
  if (typeof window === "undefined") return undefined;
  const w = window as unknown as Record<string, Record<string, Record<string, GoogleIdApi>>>;
  return w["google"]?.["accounts"]?.["id"];
}

function GoogleMark() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="shrink-0"
    >
      <path
        fill="#4285F4"
        d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.3h6.45a5.52 5.52 0 0 1-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.65Z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.72-4.95H1.29v3.1A12 12 0 0 0 12 24Z"
      />
      <path
        fill="#FBBC05"
        d="M5.28 14.29A7.2 7.2 0 0 1 4.9 12c0-.79.14-1.56.38-2.29v-3.1H1.29A12 12 0 0 0 0 12c0 1.94.46 3.77 1.29 5.39l3.99-3.1Z"
      />
      <path
        fill="#EA4335"
        d="M12 4.76c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.29 6.61l3.99 3.1c.95-2.84 3.6-4.95 6.72-4.95Z"
      />
    </svg>
  );
}

export function GoogleInviteButton({
  variant = "light",
  compact = false,
  utmSource,
  ctaLabel,
  leadTier = "general",
  xraySummary,
  onConfirmed,
}: GoogleInviteButtonProps) {
  const buttonContainerRef = useRef<HTMLDivElement | null>(null);
  const inputId = useId();
  const [confirmed, setConfirmed] = useState<ConfirmedInvite | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [gsiReady, setGsiReady] = useState(false);
  const [showFallbackForm, setShowFallbackForm] = useState(false);
  const [fallbackName, setFallbackName] = useState("");
  const [fallbackEmail, setFallbackEmail] = useState("");

  useEffect(() => {
    if (typeof window === "undefined") return;
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved) as ConfirmedInvite;
        if (parsed?.email) {
          setConfirmed(parsed);
        }
      }
    } catch {
      // Ignore storage read errors
    }
  }, []);

  async function submitGoogleCredential(credential: string) {
    setLoading(true);
    setErrorMsg(null);
    try {
      const params =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search)
          : null;
      const res = await fetch(`${API_BASE}/api/v1/waitlist/google`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          credential,
          interest: "both",
          utm_source:
            utmSource || params?.get("utm_source") || "website_google_invite",
          lead_tier: leadTier,
          ...(xraySummary
            ? {
                xray_total_inr: Math.round(xraySummary.totalInr),
                xray_regular_mf_inr: Math.round(xraySummary.regularMfInr),
                xray_annual_drag_inr: Math.round(xraySummary.annualDragInr),
              }
            : {}),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(
          data.detail || "Could not complete Google invitation request."
        );
      }
      const next: ConfirmedInvite = {
        name: data.name || "Friend",
        email: data.email || "",
        alreadyRegistered: Boolean(data.already_registered),
      };
      setConfirmed(next);
      try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      } catch {
        // Ignore storage write errors
      }
      onConfirmed?.(next);
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Something went wrong. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || confirmed || typeof window === "undefined") return;

    let cancelled = false;

    const initGsi = () => {
      if (cancelled || !buttonContainerRef.current) return;
      const gsi = getGoogleIdApi();
      if (!gsi) return;
      gsi.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: (response) => {
          if (response?.credential) {
            void submitGoogleCredential(response.credential);
          } else {
            setErrorMsg("Google sign-in was cancelled. Please try again.");
          }
        },
      });
      buttonContainerRef.current.innerHTML = "";
      gsi.renderButton(buttonContainerRef.current, {
        type: "standard",
        theme: variant === "dark" ? "filled_black" : "outline",
        size: "large",
        shape: "pill",
        text: "continue_with",
        width: compact ? 280 : 320,
      });
      setGsiReady(true);
    };

    if (getGoogleIdApi()) {
      initGsi();
      return () => {
        cancelled = true;
      };
    }

    if (!GSI_SCRIPT_SRC) return;

    const existingScript = document.querySelector<HTMLScriptElement>(
      `script[src="${GSI_SCRIPT_SRC}"]`
    );
    if (existingScript) {
      existingScript.addEventListener("load", initGsi);
      return () => {
        cancelled = true;
        existingScript.removeEventListener("load", initGsi);
      };
    }

    const script = document.createElement("script");
    script.src = GSI_SCRIPT_SRC;
    script.async = true;
    script.defer = true;
    script.onload = initGsi;
    document.head.appendChild(script);

    return () => {
      cancelled = true;
    };
  }, [confirmed, variant, compact]);

  async function handleFallbackSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    const email = fallbackEmail.trim();
    const name =
      fallbackName.trim() || email.split("@")[0].replace(/[._-]+/g, " ");
    if (!email || !email.includes("@")) {
      setErrorMsg("Please enter a valid Google email address.");
      return;
    }

    setLoading(true);
    try {
      const params =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search)
          : null;
      const res = await fetch(`${API_BASE}/api/v1/waitlist`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          email,
          interest: "both",
          utm_source:
            utmSource || params?.get("utm_source") || "website_google_invite",
          lead_tier: leadTier,
          ...(xraySummary
            ? {
                xray_total_inr: Math.round(xraySummary.totalInr),
                xray_regular_mf_inr: Math.round(xraySummary.regularMfInr),
                xray_annual_drag_inr: Math.round(xraySummary.annualDragInr),
              }
            : {}),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(
          data.detail || "Unable to submit your request right now."
        );
      }
      const next: ConfirmedInvite = {
        name,
        email: data.email || email,
        alreadyRegistered: Boolean(data.already_registered),
      };
      setConfirmed(next);
      setShowFallbackForm(false);
      try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      } catch {
        // Ignore storage write errors
      }
      onConfirmed?.(next);
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Unable to submit your request right now."
      );
    } finally {
      setLoading(false);
    }
  }

  if (confirmed) {
    return (
      <div
        className={`rounded-2xl border px-5 py-4 text-left ${
          variant === "dark"
            ? "border-[#DFF264]/35 bg-[#243A24] text-[#F5FCEB]"
            : "border-[#182418]/15 bg-[#F5FCEB] text-[#182418]"
        }`}
      >
        <div className="flex items-start gap-3">
          <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#DFF264] text-xs font-semibold text-[#182418]">
            ✓
          </span>
          <div className="min-w-0">
            <p className="text-sm font-semibold">
              {confirmed.alreadyRegistered
                ? "Your invitation request is already confirmed"
                : "Invitation requested"}
            </p>
            <p
              className={`mt-1 text-xs leading-relaxed ${
                variant === "dark" ? "text-[#D4DAD2]" : "text-[#4E5C48]"
              }`}
            >
              We&apos;ve reserved your spot for{" "}
              <span className="font-medium break-all">{confirmed.email}</span>.
              Our advisory desk will reach out directly when your batch opens.
            </p>
          </div>
        </div>
      </div>
    );
  }

  const isDark = variant === "dark";
  const useGsiButton = Boolean(GOOGLE_CLIENT_ID && (gsiReady || GSI_SCRIPT_SRC));

  return (
    <div className="w-full max-w-md space-y-3">
      {useGsiButton ? (
        <div className="flex flex-col items-start gap-2">
          <div ref={buttonContainerRef} className="min-h-[44px]" />
          {!gsiReady && (
            <div
              className={`inline-flex h-11 items-center gap-2.5 rounded-full border px-5 text-sm font-medium ${
                isDark
                  ? "border-white/20 bg-white text-[#182418]"
                  : "border-[#182418]/15 bg-white text-[#182418]"
              }`}
            >
              <GoogleMark />
              <span>Loading Google Sign-In…</span>
            </div>
          )}
        </div>
      ) : !showFallbackForm ? (
        <button
          type="button"
          onClick={() => setShowFallbackForm(true)}
          disabled={loading}
          className={`inline-flex w-full sm:w-auto items-center justify-center gap-3 rounded-full px-6 py-3.5 text-sm font-semibold transition-all cursor-pointer ${
            isDark
              ? "bg-[#DFF264] text-[#182418] hover:bg-[#e7f77f] shadow-sm"
              : "bg-[#182418] text-[#FFFFFF] hover:bg-[#243A24] shadow-sm"
          }`}
        >
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-white">
            <GoogleMark />
          </span>
          <span>{ctaLabel || "Continue with Google to Request Invitation"}</span>
        </button>
      ) : (
        <form
          onSubmit={handleFallbackSubmit}
          className={`rounded-2xl border p-4 space-y-3 ${
            isDark
              ? "border-white/15 bg-[#243A24] text-white"
              : "border-[#182418]/12 bg-[#F7F7F2] text-[#182418]"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-2 text-xs font-medium">
              <GoogleMark />
              <span>Use your Google email to reserve your invite</span>
            </span>
            <button
              type="button"
              onClick={() => {
                setShowFallbackForm(false);
                setErrorMsg(null);
              }}
              className={`text-xs underline cursor-pointer ${
                isDark ? "text-[#D4DAD2]" : "text-[#4E5C48]"
              }`}
            >
              Cancel
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <input
              id={`${inputId}-name`}
              type="text"
              value={fallbackName}
              onChange={(e) => setFallbackName(e.target.value)}
              placeholder="Your name"
              autoComplete="name"
              className={`w-full rounded-xl border px-3.5 py-2.5 text-sm outline-none ${
                isDark
                  ? "border-white/20 bg-[#182418] text-white placeholder:text-[#9AA69A] focus:border-[#DFF264]"
                  : "border-[#182418]/15 bg-white text-[#182418] placeholder:text-[#6B756B] focus:border-[#182418]"
              }`}
            />
            <input
              id={`${inputId}-email`}
              type="email"
              required
              value={fallbackEmail}
              onChange={(e) => setFallbackEmail(e.target.value)}
              placeholder="Your Google email"
              autoComplete="email"
              className={`w-full rounded-xl border px-3.5 py-2.5 text-sm outline-none ${
                isDark
                  ? "border-white/20 bg-[#182418] text-white placeholder:text-[#9AA69A] focus:border-[#DFF264]"
                  : "border-[#182418]/15 bg-white text-[#182418] placeholder:text-[#6B756B] focus:border-[#182418]"
              }`}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className={`w-full rounded-full px-5 py-2.5 text-sm font-semibold transition-colors cursor-pointer disabled:opacity-60 ${
              isDark
                ? "bg-[#DFF264] text-[#182418] hover:bg-[#e7f77f]"
                : "bg-[#182418] text-white hover:bg-[#243A24]"
            }`}
          >
            {loading ? "Reserving your invitation…" : "Request Invitation"}
          </button>
        </form>
      )}

      {loading && useGsiButton && (
        <p
          className={`text-xs ${
            isDark ? "text-[#D4DAD2]" : "text-[#4E5C48]"
          }`}
        >
          Confirming your Google invitation…
        </p>
      )}

      {errorMsg && (
        <p
          role="alert"
          className={`text-xs font-medium ${
            isDark ? "text-[#FCA5A5]" : "text-red-700"
          }`}
        >
          {errorMsg}
        </p>
      )}
    </div>
  );
}
