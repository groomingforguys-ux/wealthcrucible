"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, FileText } from "lucide-react";
import { SikkaLogo } from "@/components/SikkaLogo";
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from "@/lib/mfdConfig";

export default function TermsOfUsePage() {
  return (
    <div className="min-h-screen bg-[#FFFFFF] font-sans text-[#182418] antialiased selection:bg-[#DFF264] selection:text-[#182418]">
      {/* Top Identity Bar */}
      <div className="border-b border-[#182418]/10 bg-[#182418] text-[#D4DAD2]">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-2 px-6 py-2 text-[11px]">
          <span className="font-medium text-[#F5FCEB] select-text">
            {MFD_NAME} · {MFD_ROLE_LABEL}
            {MFD_ARN ? ` · ${MFD_ARN}` : ""}
          </span>
          <div className="flex items-center gap-4">
            <Link
              href="/disclosures/"
              className="text-[#DFF264] underline underline-offset-2 hover:text-white"
            >
              Disclosures
            </Link>
            <Link
              href="/privacy/"
              className="text-[#DFF264] underline underline-offset-2 hover:text-white"
            >
              Privacy Policy
            </Link>
          </div>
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
              <FileText className="h-3.5 w-3.5" aria-hidden="true" />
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
              Terms of Use
            </h1>
            <p className="mt-2 max-w-[65ch] text-sm leading-relaxed text-[#4E5C48]">
              Terms governing your use of{" "}
              <strong className="text-[#182418]">www.sikkawealth.com</strong> and
              the <strong className="text-[#182418]">Sikka Mutual Funds</strong>{" "}
              mobile app (<code className="text-xs">com.sikkawealth.mf</code>),
              operated by {MFD_NAME} ({MFD_ROLE_LABEL}
              {MFD_ARN ? `, ${MFD_ARN}` : ""}).
            </p>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-4xl space-y-10 px-6 py-12 text-sm leading-relaxed text-[#4E5C48]">
        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            1. Acceptance &amp; Scope
          </h2>
          <p>
            By accessing or using{" "}
            <strong className="text-[#182418]">www.sikkawealth.com</strong> or
            the <strong className="text-[#182418]">Sikka Mutual Funds</strong>{" "}
            mobile application (
            <code className="rounded bg-[#F7F7F2] px-1.5 py-0.5 text-xs text-[#182418]">
              com.sikkawealth.mf
            </code>
            ), you agree to be bound by these Terms of Use and our{" "}
            <Link
              href="/privacy/"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              Privacy Policy
            </Link>
            . If you do not agree, please discontinue use of the website and
            app.
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            2. Distribution-Only Role (No Fee-Based Advice)
          </h2>
          <p>
            {MFD_NAME} operates strictly as an{" "}
            <strong className="text-[#182418]">{MFD_ROLE_LABEL}</strong>
            {MFD_ARN ? ` (${MFD_ARN})` : ""}, distributing Regular Growth mutual
            fund schemes at{" "}
            <strong className="text-[#182418]">₹0 client fee</strong>. Asset
            Management Companies (AMCs) pay a trail commission disclosed on our{" "}
            <Link
              href="/disclosures/"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              AMFI &amp; Commission Disclosures
            </Link>{" "}
            page. {MFD_NAME} does not act as a SEBI-registered Investment
            Adviser under this product.
          </p>
        </section>

        <section className="rounded-3xl border border-[#182418]/12 bg-[#F7F7F2] p-6 sm:p-8 space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            3. No Custody of Funds &amp; Execution
          </h2>
          <p>
            <strong className="text-[#182418]">
              {MFD_NAME} never holds client funds or securities.
            </strong>{" "}
            All SIP, Lumpsum, and rebalance orders execute directly between your
            bank account and the respective Asset Management Company (AMC) via
            authorised exchange or RTA rails (BSE StAR MF / MFU) only after your
            explicit OTP, payment, or eMandate approval. Units are allotted
            directly in your PAN-linked folios.
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            4. Risk Disclosure &amp; No Guaranteed Returns
          </h2>
          <p>
            <strong className="text-[#182418]">
              Mutual Fund investments are subject to market risks, read all
              scheme related documents carefully.
            </strong>{" "}
            Past performance is not indicative of future results. Suitability
            scores, illustrative compounding projections, drift alerts, and
            model basket allocations shown in the app or on the website are for
            informational and distribution-matching purposes only and do not
            represent guaranteed returns.
          </p>
        </section>

        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            5. User Responsibilities &amp; Account Security
          </h2>
          <ul className="list-disc space-y-2.5 pl-5">
            <li>
              <strong className="text-[#182418]">Accurate details:</strong> You
              agree to provide accurate suitability, KYC, and contact
              information when using our tools or submitting execution requests.
            </li>
            <li>
              <strong className="text-[#182418]">Account credentials:</strong>{" "}
              You are responsible for safeguarding your login credentials, OTPs,
              and device access.
            </li>
            <li>
              <strong className="text-[#182418]">Authorized CAS PDFs:</strong>{" "}
              You confirm that any CAMS, KFintech, or MFCentral Consolidated
              Account Statement (CAS) PDF you upload belongs to your own PAN or
              is uploaded with the folio holder&apos;s explicit authorization.
            </li>
          </ul>
        </section>

        <section className="space-y-3">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            6. Data Privacy &amp; Account Deletion
          </h2>
          <p>
            Our collection, in-memory processing of CAS PDFs, and protection of
            personal data are governed by our{" "}
            <Link
              href="/privacy/"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              Privacy Policy
            </Link>
            , consistent with your rights under the{" "}
            <strong className="text-[#182418]">
              Digital Personal Data Protection (DPDP) Act, 2023
            </strong>
            . You may delete your account immediately in the app or request
            deletion online as described in our{" "}
            <Link
              href="/privacy/#delete-account"
              className="font-semibold text-[#182418] underline underline-offset-4"
            >
              Account Deletion instructions
            </Link>
            .
          </p>
        </section>

        <section className="rounded-3xl border border-[#182418]/18 bg-[#182418] p-6 text-[#D4DAD2] sm:p-8 space-y-4">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#FFFFFF]">
            7. Grievance Redressal &amp; Dispute Resolution
          </h2>
          <p className="text-sm leading-relaxed text-[#D4DAD2]">
            For any complaint, service concern, or DPDP data request, write to{" "}
            <a
              href="mailto:grievance@sikkawealth.com"
              className="font-semibold text-[#DFF264] underline underline-offset-2"
            >
              grievance@sikkawealth.com
            </a>
            . We aim to acknowledge and resolve grievances within{" "}
            <strong className="text-[#FFFFFF]">21 calendar days</strong>.
          </p>
          <p className="text-xs leading-relaxed text-[#C7CFC6]">
            If a mutual fund dispute remains unresolved, you may escalate it
            through SEBI&apos;s official portals:{" "}
            <a
              href="https://scores.sebi.gov.in"
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-[#DFF264] underline underline-offset-2"
            >
              SEBI SCORES 2.0
            </a>{" "}
            or{" "}
            <a
              href="https://smartodr.in"
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-[#DFF264] underline underline-offset-2"
            >
              SMART ODR
            </a>
            .
          </p>
        </section>

        <section className="space-y-3 border-t border-[#182418]/10 pt-8">
          <h2 className="font-display text-xl font-semibold tracking-[-0.02em] text-[#182418]">
            8. Governing Law &amp; Changes to Terms
          </h2>
          <p>
            These Terms of Use are governed by the laws of India. We may update
            these terms from time to time; any revisions will be posted on this
            page with an updated effective date. Continued use of the website or
            mobile app after changes are posted constitutes acceptance of the
            revised terms.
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
