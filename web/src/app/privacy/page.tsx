"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from "@/lib/mfdConfig";

export default function PrivacyPolicyPage() {
  return (
    <main className="min-h-screen bg-[#FFFFFF] font-sans text-[#182418] antialiased selection:bg-[#DFF264] selection:text-[#182418]">
      <header className="border-b border-[#182418]/10 bg-[#F5FCEB]">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-4 px-6 py-8">
          <div>
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#6B756B] transition hover:text-[#182418]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Sikka Wealth
            </Link>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#182418] sm:text-3xl">
              Privacy Policy
            </h1>
            <p className="mt-1 text-sm text-[#4E5C48]">
              {MFD_NAME} · {MFD_ROLE_LABEL} ({MFD_ARN})
            </p>
          </div>
          <div className="inline-flex items-center gap-2 rounded-full bg-[#182418] px-4 py-2 text-xs font-medium text-[#DFF264]">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Effective December 2026</span>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-4xl space-y-8 px-6 py-10 text-sm leading-relaxed text-[#4E5C48]">
        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-[#182418]">
            1. Scope &amp; Purpose
          </h2>
          <p>
            This Privacy Policy applies to the Sikka Wealth website (
            <strong className="text-[#182418]">www.sikkawealth.com</strong>) and
            the Sikka Mutual Funds mobile application (
            <strong className="text-[#182418]">com.sikkawealth.mf</strong>). It
            explains what data we collect, how it is processed, and how you can
            request deletion of your account and personal information.
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-[#182418]">
            2. Information We Collect
          </h2>
          <ul className="list-disc space-y-2 pl-5">
            <li>
              <strong className="text-[#182418]">Account &amp; contact details:</strong>{" "}
              Name, email address, and optional Indian mobile number when you
              sign in via AWS Cognito, submit a mutual fund suitability profile,
              or request a SIP, lumpsum, or rebalance callback.
            </li>
            <li>
              <strong className="text-[#182418]">Suitability preferences:</strong>{" "}
              Your investment goals, time horizon, income stability, emergency
              reserve range, drawdown comfort, prior mutual fund experience, and
              target SIP/lumpsum amounts used to match a Regular Growth mutual
              fund basket.
            </li>
            <li>
              <strong className="text-[#182418]">
                CAS / MFCentral PDF uploads (in-memory only):
              </strong>{" "}
              When you upload a CAMS, KFintech, or MFCentral PDF for the Mutual
              Fund Portfolio Check, the file and password are processed strictly
              in memory to calculate scheme allocation, duplicate folios, and
              overlap observations. Raw PDFs and PDF passwords are{" "}
              <strong className="text-[#182418]">never stored</strong> on our
              servers.
            </li>
            <li>
              <strong className="text-[#182418]">No tracking or ad IDs:</strong>{" "}
              The Sikka Mutual Funds mobile app does not track you across other
              companies&apos; apps or websites and does not sell personal data.
            </li>
          </ul>
        </section>

        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-[#182418]">
            3. How We Use &amp; Protect Your Data
          </h2>
          <p>
            Data is transmitted exclusively over HTTPS to{" "}
            <strong className="text-[#182418]">api.sikkawealth.com</strong> and
            authenticated through AWS Cognito (ap-south-1, Mumbai). Local tokens
            on mobile devices are stored using OS-encrypted secure storage. We
            use your information only to provide mutual fund suitability
            matching, portfolio check observations, drift notifications (only if
            you opt in), and distributor onboarding follow-ups.
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-[#182418]">
            4. In-App Account Deletion &amp; Data Rights
          </h2>
          <p>
            You may permanently delete your Sikka Mutual Funds account directly
            inside the mobile app at any time by going to{" "}
            <strong className="text-[#182418]">
              Account → Delete Account
            </strong>
            . This invokes{" "}
            <code className="rounded bg-[#F7F7F2] px-1.5 py-0.5 text-xs text-[#182418]">
              DELETE /api/v1/personalization/me/account
            </code>
            , anonymizes your personal identifiers, removes active linked
            records, and clears your local session and suitability profile from
            the device. Minimal non-identifiable audit logs are retained solely
            where required by applicable Indian regulations.
          </p>
          <p>
            You can also request access, correction, or deletion by emailing our
            privacy desk at{" "}
            <a
              href="mailto:support@sikkawealth.com"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              support@sikkawealth.com
            </a>
            .
          </p>
        </section>

        <section className="space-y-3 border-t border-[#182418]/10 pt-6">
          <h2 className="text-lg font-semibold text-[#182418]">
            5. Related Disclosures
          </h2>
          <p>
            For distributor registration details, Regular Growth plan trail
            commission disclosures, and scheme risk statements, visit our{" "}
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
      </div>
    </main>
  );
}
