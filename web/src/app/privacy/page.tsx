"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, ShieldCheck, Trash2 } from "lucide-react";
import { SikkaLogo } from "@/components/SikkaLogo";
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from "@/lib/mfdConfig";

export default function PrivacyPolicyPage() {
  return (
    <div className="min-h-screen bg-[#FFFFFF] font-sans text-[#182418] antialiased selection:bg-[#DFF264] selection:text-[#182418]">
      {/* Top Identity Bar */}
      <div className="border-b border-[#182418]/10 bg-[#182418] text-[#D4DAD2]">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-2 px-6 py-2 text-[11px]">
          <span className="font-medium text-[#F5FCEB] select-text">
            {MFD_NAME} · {MFD_ROLE_LABEL}
            {MFD_ARN ? ` · ${MFD_ARN}` : ""}
          </span>
          <Link
            href="/disclosures/"
            className="text-[#DFF264] underline underline-offset-2 hover:text-white"
          >
            AMFI &amp; Commission Disclosures
          </Link>
        </div>
      </div>

      {/* Header */}
      <header className="border-b border-[#182418]/10 bg-[#F7F7F2]">
        <div className="mx-auto max-w-4xl px-6 py-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <Link href="/" aria-label="Sikka Wealth Home">
              <SikkaLogo />
            </Link>
            <div className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#DFF264]">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Effective December 2026</span>
            </div>
          </div>

          <div className="mt-6">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#6B756B] transition hover:text-[#182418]"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Sikka Wealth
            </Link>
            <h1 className="mt-2 font-display text-3xl font-semibold tracking-[-0.03em] text-[#182418] sm:text-4xl">
              Privacy Policy
            </h1>
            <p className="mt-2 max-w-[65ch] text-sm leading-relaxed text-[#4E5C48]">
              How {MFD_NAME} ({MFD_ROLE_LABEL}
              {MFD_ARN ? `, ${MFD_ARN}` : ""}) collects, processes,
              protects, and deletes your personal information across{" "}
              <strong className="text-[#182418]">www.sikkawealth.com</strong> and
              the <strong className="text-[#182418]">Sikka Mutual Funds</strong>{" "}
              mobile app (<code className="text-xs">com.sikkawealth.mf</code>).
            </p>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-4xl space-y-10 px-6 py-12 text-sm leading-relaxed text-[#4E5C48]">
        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            1. Scope &amp; Regulatory Role
          </h2>
          <p>
            This Privacy Policy covers the website{" "}
            <strong className="text-[#182418]">www.sikkawealth.com</strong> and
            the <strong className="text-[#182418]">Sikka Mutual Funds</strong>{" "}
            mobile application (package{" "}
            <code className="rounded bg-[#F7F7F2] px-1.5 py-0.5 text-xs text-[#182418]">
              com.sikkawealth.mf
            </code>
            ). {MFD_NAME} operates strictly as an{" "}
            <strong className="text-[#182418]">{MFD_ROLE_LABEL}</strong>
            {MFD_ARN ? ` (${MFD_ARN})` : ""} distributing Regular Growth mutual fund schemes with{" "}
            <strong className="text-[#182418]">₹0 client advisory fee</strong>.
            Asset Management Companies (AMCs) pay a transparent trail commission
            disclosed on our{" "}
            <Link
              href="/disclosures/"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              disclosures page
            </Link>
            .
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            2. Information We Collect
          </h2>
          <ul className="list-disc space-y-2.5 pl-5">
            <li>
              <strong className="text-[#182418]">
                Identity &amp; contact details:
              </strong>{" "}
              Your name, email address, and optional Indian mobile number when
              you authenticate using Google Sign-In or AWS Cognito, save a
              suitability profile, or request a mutual fund execution callback.
            </li>
            <li>
              <strong className="text-[#182418]">
                Mutual fund suitability responses:
              </strong>{" "}
              Your responses to the mutual fund suitability quiz (investment
              goals, time horizon, income stability, liquidity reserve range,
              drawdown comfort, mutual fund experience, and preferred SIP or
              lumpsum amount) used to match you with a Conservative, Moderate,
              or Aggressive Regular Growth mutual fund basket.
            </li>
            <li>
              <strong className="text-[#182418]">
                Optional push notification token:
              </strong>{" "}
              Only if you explicitly grant notification permission, a device
              token used solely to deliver portfolio drift summaries and
              client-approved rebalance updates.
            </li>
            <li>
              <strong className="text-[#182418]">
                No cross-app tracking or ad identifiers:
              </strong>{" "}
              We do not track you across third-party apps or websites and do not
              use advertising IDs.
            </li>
          </ul>
        </section>

        {/* Highlighted CAS / MFCentral In-Memory Handling */}
        <section className="rounded-3xl border border-[#182418]/12 bg-[#F7F7F2] p-6 sm:p-8 space-y-3">
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-[#C68B4B]">
            In-Memory Processing Guarantee
          </p>
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            3. CAS &amp; MFCentral PDF Handling
          </h2>
          <p>
            When you upload a CAMS, KFintech, or MFCentral Consolidated Account
            Statement (CAS) PDF for a mutual fund portfolio check-up, both the
            uploaded PDF file and the PDF password you enter are processed{" "}
            <strong className="text-[#182418]">strictly in memory</strong> to
            extract scheme allocations, duplicate folio observations, and
            single-fund concentration metrics.
          </p>
          <p>
            <strong className="text-[#182418]">
              Uploaded CAS PDFs and PDF passwords are NEVER stored on our
              servers
            </strong>
            , never written to persistent disk, and discarded immediately once
            the in-memory portfolio check completes.
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            4. Data Sharing &amp; Security
          </h2>
          <p>
            Your personal data is{" "}
            <strong className="text-[#182418]">
              never sold to third parties
            </strong>
            . Information is used solely for mutual fund distribution,
            suitability record-keeping, portfolio drift monitoring, and
            client-approved execution under applicable AMFI and SEBI norms.
          </p>
          <p>
            All traffic between the web/mobile apps and{" "}
            <strong className="text-[#182418]">api.sikkawealth.com</strong> is
            encrypted in transit via HTTPS and authenticated through AWS Cognito
            (ap-south-1, Mumbai). On mobile devices, authentication tokens and
            cached suitability preferences are protected using OS-encrypted
            secure storage.
          </p>
        </section>

        {/* Dedicated Account Deletion Section for Google Play & Apple App Store */}
        <section
          id="delete-account"
          className="scroll-mt-24 rounded-3xl border border-[#182418]/18 bg-[#182418] p-6 text-[#D4DAD2] sm:p-8 space-y-5"
        >
          <div className="flex items-center gap-3">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-[#DFF264] text-[#182418]">
              <Trash2 className="h-4 w-4" aria-hidden="true" />
            </span>
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#DFF264]">
                Google Play &amp; App Store Data Rights
              </p>
              <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#FFFFFF]">
                5. Delete Your Account &amp; Data
              </h2>
            </div>
          </div>

          <p className="text-sm leading-relaxed text-[#D4DAD2]">
            You can permanently delete your Sikka Mutual Funds account and
            associated profile data using either method below:
          </p>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="rounded-2xl border border-white/12 bg-white/[0.06] p-5 space-y-2">
              <p className="text-xs font-semibold uppercase tracking-[0.06em] text-[#DFF264]">
                Option A · Immediate In-App
              </p>
              <p className="text-sm font-medium text-[#FFFFFF]">
                Account → Delete Account
              </p>
              <p className="text-xs leading-relaxed text-[#C7CFC6]">
                Open the <strong className="text-white">Sikka Mutual Funds</strong>{" "}
                app, go to <strong className="text-white">Account</strong>, and
                tap <strong className="text-white">Delete Account</strong>. This
                immediately clears your local suitability data, checklist state,
                cached portfolio, and auth session from the device and submits
                your deletion request to our backend.
              </p>
            </div>

            <div className="rounded-2xl border border-white/12 bg-white/[0.06] p-5 space-y-2">
              <p className="text-xs font-semibold uppercase tracking-[0.06em] text-[#DFF264]">
                Option B · Even After Uninstalling
              </p>
              <p className="text-sm font-medium text-[#FFFFFF]">
                Email Support Request
              </p>
              <p className="text-xs leading-relaxed text-[#C7CFC6]">
                Send an email from your registered email address to{" "}
                <a
                  href="mailto:support@sikkawealth.com?subject=Account%20Deletion%20Request%20-%20Sikka%20Mutual%20Funds"
                  className="font-semibold text-[#DFF264] underline underline-offset-2"
                >
                  support@sikkawealth.com
                </a>{" "}
                with the subject{" "}
                <em className="text-white">
                  Account Deletion Request – Sikka Mutual Funds
                </em>
                . You do not need the app installed to submit this request.
              </p>
            </div>
          </div>

          <div className="space-y-2 border-t border-white/12 pt-4 text-xs leading-relaxed text-[#C7CFC6]">
            <p>
              <strong className="text-[#FFFFFF]">
                Completion timeline (7 days):
              </strong>{" "}
              Full account and profile data deletion requests are completed
              within <strong className="text-[#DFF264]">7 calendar days</strong>{" "}
              of verification, including removal of your name, email/phone,
              suitability quiz responses, and optional notification tokens.
            </p>
            <p>
              <strong className="text-[#FFFFFF]">Statutory retention note:</strong>{" "}
              Any minimal AMFI, KYC, or transaction audit records required to be
              retained under applicable Indian law are isolated solely for
              regulatory compliance and are never used for marketing or active
              profiling.
            </p>
          </div>
        </section>

        <section className="space-y-3 border-t border-[#182418]/10 pt-8">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            6. Contact &amp; Related Disclosures
          </h2>
          <p>
            For privacy questions, data access, or correction requests, write to{" "}
            <a
              href="mailto:support@sikkawealth.com"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              support@sikkawealth.com
            </a>
            . For distributor registration details, Regular Growth plan trail
            commission disclosures, and scheme risk notices, visit our{" "}
            <Link
              href="/disclosures/"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              AMFI &amp; Commission Disclosures
            </Link>{" "}
            page.
          </p>
          <p className="text-xs text-[#6B756B]">
            Mutual Fund investments are subject to market risks, read all scheme
            related documents carefully.
          </p>
        </section>
      </main>
    </div>
  );
}
