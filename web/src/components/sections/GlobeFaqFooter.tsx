"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { AnimatePresence, motion } from "motion/react";
import { Plus } from "lucide-react";
import * as THREE from "three";
import { gsap, registerGsap } from "@/lib/gsap";
import { MagneticButton, NumberTicker } from "@/components/ui/Primitives";

interface FaqItem {
  id: string;
  question: string;
  answer: string;
}

const FAQ_ITEMS: FaqItem[] = [
  {
    id: "what-is-sikkawealth",
    question: "What is SikkaWealth?",
    answer:
      "SikkaWealth is a personalized wealth platform for Indian investors. You can build two tailored portfolios—Stocks + ETFs held directly in your own Demat account, or zero-commission Direct Mutual Funds—with custom drift and tax-aware rebalancing.",
  },
  {
    id: "how-portfolios-work",
    question: "How do Stocks + ETFs and Direct Mutual Funds work?",
    answer:
      "Stocks + ETFs builds a custom portfolio from 25 Indian stocks and 3 ETFs held directly in your Demat, respecting your ESOP exclusions and Sec 112A tax lots. Direct Mutual Funds allocates across 9 zero-commission fund sleeves tailored to your horizon and rebalances through ongoing SIP cash flows and drift checks.",
  },
  {
    id: "personalized-maker",
    question:
      "How does the Personalized Portfolio Maker & Custom Rebalancer work?",
    answer:
      "Instead of forcing you into a one-size-fits-all template, our 7-question engine calibrates your equity, gold, and debt weights around your capital, time horizon, ESOP exclusions, and risk comfort. It then simulates your unique portfolio on historical Bhavcopy data and tracks tax-lot aware rebalance thresholds.",
  },
  {
    id: "custody",
    question: "Does SikkaWealth hold my money or shares?",
    answer:
      "Never. SikkaWealth is 100% non-custodial. Your shares, ETFs, and cash remain directly in your own CDSL or NSDL Demat and linked bank account. Every rebalance order requires your explicit 2FA approval inside your broker flow.",
  },
  {
    id: "brokers",
    question: "Which Indian brokers are supported?",
    answer:
      "SikkaWealth integrates with leading SEBI-registered Indian brokers including Zerodha, Dhan, Angel One, and Upstox. You connect your existing Demat account via official broker OAuth—no new Demat account is required.",
  },
  {
    id: "sec-112a",
    question: "How does rebalancing save taxes under Sec 112A?",
    answer:
      "Unlike pooled mutual funds where fund-level churn affects every investor, direct Demat ownership tracks your individual purchase lots. At year-end, SikkaWealth helps you selectively harvest up to ₹1,25,000 of long-term capital gains tax-free under Section 112A to step up your cost basis.",
  },
  {
    id: "lock-in",
    question: "Are there any lock-in periods or exit loads?",
    answer:
      "Zero lock-in periods and zero exit loads from SikkaWealth. Because every share and ETF sits directly in your Demat account, you can pause rebalancing, adjust targets, or sell any holding at any time.",
  },
];

function DottedGlobePoints({ scrollRatio }: { scrollRatio: number }) {
  const pointsRef = useRef<THREE.Points | null>(null);

  const geometry = useMemo(() => {
    const count = 1350;
    const positions = new Float32Array(count * 3);
    const radius = 2.15;
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));

    for (let i = 0; i < count; i++) {
      const y = 1 - (i / (count - 1)) * 2;
      const r = Math.sqrt(Math.max(0, 1 - y * y));
      const theta = goldenAngle * i;
      positions[i * 3] = Math.cos(theta) * r * radius;
      positions[i * 3 + 1] = y * radius;
      positions[i * 3 + 2] = Math.sin(theta) * r * radius;
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    return geo;
  }, []);

  const material = useMemo(() => {
    return new THREE.PointsMaterial({
      color: new THREE.Color("#F7F7F2"),
      size: 0.036,
      transparent: true,
      opacity: 0.78,
      sizeAttenuation: true,
      depthWrite: false,
    });
  }, []);

  useEffect(() => {
    return () => {
      geometry.dispose();
      material.dispose();
    };
  }, [geometry, material]);

  useFrame((_, delta) => {
    if (!pointsRef.current) return;
    pointsRef.current.rotation.y += delta * 0.11;
    pointsRef.current.rotation.x = 0.22 + scrollRatio * 0.35;
  });

  return (
    <points
      ref={pointsRef}
      geometry={geometry}
      material={material}
      position={[0.65, -0.45, 0]}
    />
  );
}

function DottedGlobeFallback() {
  return (
    <svg
      viewBox="0 0 320 320"
      className="h-full w-full opacity-55"
      aria-hidden="true"
    >
      <circle
        cx="190"
        cy="190"
        r="120"
        fill="none"
        stroke="#F7F7F2"
        strokeWidth="1"
        strokeDasharray="2 7"
      />
      <circle
        cx="190"
        cy="190"
        r="92"
        fill="none"
        stroke="#F7F7F2"
        strokeWidth="1"
        strokeDasharray="2 8"
      />
      <circle
        cx="190"
        cy="190"
        r="64"
        fill="none"
        stroke="#F7F7F2"
        strokeWidth="1"
        strokeDasharray="2 9"
      />
    </svg>
  );
}

export function GlobeFaqFooter() {
  const [openFaqId, setOpenFaqId] = useState<string>(FAQ_ITEMS[0].id);
  const [reducedMotion, setReducedMotion] = useState<boolean>(false);
  const [webglReady, setWebglReady] = useState<boolean>(true);
  const [globeScrollRatio, setGlobeScrollRatio] = useState<number>(0);
  const [globeInView, setGlobeInView] = useState<boolean>(false);

  const globeSectionRef = useRef<HTMLElement | null>(null);
  const faqListRef = useRef<HTMLDivElement | null>(null);
  const wordmarkRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;

    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(mq.matches);

    let observer: IntersectionObserver | null = null;
    if (globeSectionRef.current && "IntersectionObserver" in window) {
      observer = new IntersectionObserver(
        (entries) => {
          if (entries.some((e) => e.isIntersecting)) {
            setGlobeInView(true);
            observer?.disconnect();
          }
        },
        { threshold: 0.2 }
      );
      observer.observe(globeSectionRef.current);
    } else {
      setGlobeInView(true);
    }

    try {
      const testCanvas = document.createElement("canvas");
      const gl =
        testCanvas.getContext("webgl2") || testCanvas.getContext("webgl");
      if (!gl) setWebglReady(false);
    } catch {
      setWebglReady(false);
    }

    if (mq.matches) return;

    registerGsap();
    const ctx = gsap.context(() => {
      if (globeSectionRef.current) {
        gsap.to(
          { value: 0 },
          {
            value: 1,
            ease: "none",
            scrollTrigger: {
              trigger: globeSectionRef.current,
              start: "top bottom",
              end: "bottom top",
              scrub: 0.5,
              onUpdate: (self) => {
                setGlobeScrollRatio(self.progress);
              },
            },
          }
        );
      }

      if (faqListRef.current) {
        gsap.from(faqListRef.current.children, {
          y: 26,
          opacity: 0,
          duration: 0.75,
          stagger: 0.08,
          ease: "power3.out",
          scrollTrigger: {
            trigger: faqListRef.current,
            start: "top 85%",
            once: true,
          },
        });
      }

      if (wordmarkRef.current) {
        gsap.fromTo(
          wordmarkRef.current,
          { yPercent: 45 },
          {
            yPercent: 0,
            ease: "none",
            scrollTrigger: {
              trigger: wordmarkRef.current.parentElement ?? wordmarkRef.current,
              start: "top bottom",
              end: "bottom bottom",
              scrub: 0.8,
            },
          }
        );
      }
    });

    return () => {
      observer?.disconnect();
      ctx.revert();
    };
  }, []);

  const toggleFaq = (id: string) => {
    setOpenFaqId((prev) => (prev === id ? "" : id));
  };

  return (
    <>
      {/* Section 7 — Full-Bleed Olive Atmospheric Dotted Globe Card */}
      <section
        id="advantage"
        ref={globeSectionRef}
        className="max-w-6xl mx-auto px-4 sm:px-6 my-8"
      >
        <div
          className="rounded-[32px] min-h-[480px] md:min-h-[540px] relative overflow-hidden p-8 md:p-14 flex flex-col justify-between"
          style={{
            background:
              "linear-gradient(180deg, #182418 0%, #3D593D 48%, #E5ECE3 86%, #F7F7F2 100%)",
          }}
        >
          {/* Interactive 3D Dotted Particle Globe */}
          <div
            className="pointer-events-none absolute inset-y-0 right-0 w-full md:w-[68%] opacity-90"
            aria-hidden="true"
          >
            {reducedMotion || !webglReady ? (
              <DottedGlobeFallback />
            ) : (
              <Canvas
                camera={{ position: [0, 0, 5.2], fov: 38 }}
                dpr={[1, 1.75]}
                gl={{ alpha: true, antialias: true }}
              >
                <DottedGlobePoints scrollRatio={globeScrollRatio} />
              </Canvas>
            )}
          </div>

          {/* Top-Left Counter */}
          <div className="relative z-10 max-w-md">
            <p className="font-sans text-4xl md:text-5xl font-normal tracking-[-0.03em] text-white tabular-nums">
              <NumberTicker
                value={globeInView ? 125000 : 0}
                format={(v) => `₹${Math.round(v).toLocaleString("en-IN")}`}
              />
            </p>
            <p className="font-sans mt-3 text-sm md:text-base text-[#E5ECE3]/90 leading-relaxed">
              Annual Sec 112A tax-free LTCG harvesting—stepping up cost basis
              lot by lot so more capital stays compounded in your name.
            </p>
          </div>

          <div className="relative z-10 mt-16">
            <p className="font-sans text-xs md:text-sm text-[#DCE8D3]/85 max-w-xs leading-relaxed">
              Non-custodial architecture—your shares never leave your own Demat account.
            </p>
          </div>
        </div>
      </section>

      {/* Section 8 — Clean Split FAQ Accordion */}
      <section id="faq" className="max-w-5xl mx-auto px-6 py-28">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12">
          <div className="lg:col-span-4">
            <h2 className="font-display text-3xl md:text-4xl font-medium tracking-[-0.03em] leading-[1.06] text-[#182418]">
              Frequently asked questions
            </h2>
          </div>

          <div className="lg:col-span-8">
            <div
              ref={faqListRef}
              className="divide-y divide-[#182418]/[0.08] border-y border-[#182418]/[0.08]"
            >
              {FAQ_ITEMS.map((item) => {
                const isOpen = openFaqId === item.id;
                return (
                  <div key={item.id} className="py-5">
                    <button
                      type="button"
                      onClick={() => toggleFaq(item.id)}
                      aria-expanded={isOpen}
                      aria-controls={`goldsand-faq-${item.id}`}
                      className="flex w-full items-center justify-between gap-4 text-left rounded-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-deep group"
                    >
                      <span className="font-sans text-base md:text-lg font-medium text-[#182418] group-hover:text-[#3B573A] transition-colors">
                        {item.question}
                      </span>
                      <Plus
                        className={`h-5 w-5 shrink-0 text-[#6B756B] transition-transform duration-200 ${
                          isOpen ? "rotate-45 text-[#182418]" : ""
                        }`}
                      />
                    </button>
                    <AnimatePresence initial={false}>
                      {isOpen && (
                        <motion.div
                          key="content"
                          id={`goldsand-faq-${item.id}`}
                          initial={
                            reducedMotion ? false : { height: 0, opacity: 0 }
                          }
                          animate={{ height: "auto", opacity: 1 }}
                          exit={
                            reducedMotion
                              ? { opacity: 0 }
                              : { height: 0, opacity: 0 }
                          }
                          transition={{
                            duration: 0.28,
                            ease: [0.22, 1, 0.36, 1],
                          }}
                          className="overflow-hidden"
                        >
                          <div className="mt-3 pr-8 text-sm md:text-base leading-relaxed text-[#6B756B]">
                            {item.answer}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Section 9 — Signature Closing CTA Banner (No Coin · Conversion + Adviser Slots + Social Proof) */}
      <section className="max-w-5xl mx-auto px-6 pb-24">
        <div className="bg-[#FFFFFF] border border-[#182418]/[0.08] rounded-[28px] p-8 md:p-14 relative overflow-hidden grid grid-cols-1 md:grid-cols-12 items-center gap-8 shadow-[0_12px_40px_rgba(24,36,24,0.04)]">
          <div className="md:col-span-7 relative z-10">
            <h2 className="font-display text-3xl md:text-4xl font-medium tracking-[-0.03em] leading-[1.06] text-[#182418]">
              Start compounding with discipline, built around you.
            </h2>
            <p className="font-sans mt-3 text-sm md:text-base text-[#6B756B] max-w-md leading-relaxed">
              Build your personalized Stocks + ETFs or Direct Mutual Funds
              portfolio, run tax-loss harvesting, and review every rebalance in
              one place—held directly in your Demat.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <MagneticButton
                href="/app"
                maxPullPx={5}
                showArrow
                className="rounded-full bg-[#182418] text-[#DFF264] hover:bg-[#243A24] px-6 min-h-[44px] py-3 text-sm font-medium transition-colors duration-200"
              >
                Review my portfolio
              </MagneticButton>
              <a
                href="/app"
                className="rounded-full border border-[#182418]/20 text-[#182418] hover:bg-[#F5FCEB] px-5 min-h-[44px] py-3 text-sm font-medium transition-colors duration-200 inline-flex items-center"
              >
                Next adviser slots: Tomorrow 12:30, 15:30
              </a>
            </div>
          </div>

          <div className="md:col-span-5 flex flex-col gap-3">
            <div className="rounded-[18px] bg-[#F7F7F2] border border-[#182418]/[0.08] p-5">
              <p className="text-[13px] leading-relaxed text-[#182418]">
                &ldquo;Seeing my CDSL lots alongside Section 112A harvest savings made rebalancing effortless.&rdquo;
              </p>
              <p className="mt-2 text-[11px] font-semibold uppercase tracking-[0.05em] text-[#6B756B]">
                Rohan Mehta · VP Engineering, Bengaluru
              </p>
            </div>
            <div className="rounded-[18px] bg-[#182418] text-[#F5FCEB] p-5">
              <p className="text-[13px] leading-relaxed">
                &ldquo;Zero commissions, direct Demat custody, and clear drift rules—everything stays in my control.&rdquo;
              </p>
              <p className="mt-2 text-[11px] font-semibold uppercase tracking-[0.05em] text-[#B8E970]">
                Ananya Iyer · Founder, Mumbai
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Section 10 — Minimal Editorial Footer With Oversized Wordmark */}
      <footer className="bg-[#FFFFFF] border-t border-[#182418]/[0.06] pt-16 pb-6 overflow-hidden">
        <div className="max-w-5xl mx-auto px-6 grid grid-cols-1 md:grid-cols-12 gap-10 pb-14">
          <div className="md:col-span-7">
            <p className="font-sans text-lg font-medium text-[#182418]">
              Disciplined wealth tooling for the next generation.
            </p>
            <p className="font-sans mt-3 text-xs leading-relaxed text-[#6B756B] max-w-lg">
              RIA · Direct Demat Wealth Advisory. Investments in the securities
              market are subject to market risks. Read all related documents
              carefully before investing. Target CAGRs, simulated projections,
              and Section 112A tax-harvesting estimates are illustrative and do
              not guarantee future returns or tax outcomes. Demat custody and
              execution remain directly with your SEBI-registered broker
              (CDSL/NSDL). Grievance redressal: SCORES (scores.sebi.gov.in).
            </p>
            <p className="font-sans mt-2.5 text-[11px] leading-relaxed text-[#6B756B] max-w-lg">
              समझदारी से निवेश करें: निवेश से पहले समझें, विनियमित उत्पाद चुनें, और धोखाधड़ी से सावधान रहें।
            </p>
            <p className="font-sans mt-4 text-xs text-[#6B756B]">
              © 2026 SikkaWealth. All rights reserved.
            </p>
          </div>

          <div className="md:col-span-5 grid grid-cols-2 gap-8 text-sm">
            <div>
              <p className="font-medium text-[#182418] mb-3">Terms</p>
              <ul className="space-y-2.5 text-[#6B756B]">
                <li>
                  <a
                    href="#baskets"
                    className="hover:text-[#182418] transition-colors"
                  >
                    3 Baskets
                  </a>
                </li>
                <li>
                  <a
                    href="#studio"
                    className="hover:text-[#182418] transition-colors"
                  >
                    Wealth Simulator
                  </a>
                </li>
                <li>
                  <a
                    href="#advantage"
                    className="hover:text-[#182418] transition-colors"
                  >
                    Demat Custody
                  </a>
                </li>
                <li>
                  <a
                    href="/disclosures"
                    className="hover:text-[#182418] transition-colors font-medium text-[#182418]"
                  >
                    SEBI Disclosures &amp; Investor Charter
                  </a>
                </li>
                <li>
                  <a
                    href="https://scores.sebi.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-[#182418] transition-colors"
                  >
                    SEBI SCORES 2.0
                  </a>
                </li>
                <li>
                  <a
                    href="https://smartodr.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-[#182418] transition-colors"
                  >
                    SMART ODR Portal
                  </a>
                </li>
                <li>
                  <a
                    href="#faq"
                    className="hover:text-[#182418] transition-colors"
                  >
                    FAQ
                  </a>
                </li>
              </ul>
            </div>

            <div>
              <p className="font-medium text-[#182418] mb-3">Contact</p>
              <ul className="space-y-2.5 text-[#6B756B]">
                <li>
                  <a
                    href="#top"
                    className="hover:text-[#182418] transition-colors"
                  >
                    Early Access
                  </a>
                </li>
                <li>
                  <a
                    href="#advantage"
                    className="hover:text-[#182418] transition-colors"
                  >
                    2FA &amp; Consent
                  </a>
                </li>
                <li>
                  <a
                    href="#faq"
                    className="hover:text-[#182418] transition-colors"
                  >
                    Risk Disclosures
                  </a>
                </li>
                <li>
                  <a href="/app" className="hover:text-[#182418] transition-colors">
                    Open App
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="max-w-6xl mx-auto px-6 pb-8">
          <p className="text-[11px] leading-relaxed text-[#6B756B] border-t border-[#182418]/10 pt-6">
            <strong className="text-[#182418]">SEBI / AMFI Simulated-Model Disclosure:</strong>{" "}
            Mutual Fund investments are subject to market risks, read all scheme related documents carefully. Backtested basket curves, stress-test windows, and Sharpe ratios represent simulated historical model performance on local AMFI NAV and NSE bhav-copy data with inception-aware sleeve renormalization; they are not actual product returns and do not guarantee future performance.
          </p>
        </div>

        <div className="overflow-hidden w-full">
          <div
            ref={wordmarkRef}
            className="font-display text-[clamp(3.2rem,14vw,13rem)] font-medium tracking-[-0.03em] leading-[0.82] text-[#182418]/[0.12] text-center w-full select-none pointer-events-none"
            aria-hidden="true"
          >
            SikkaWealth
          </div>
        </div>
      </footer>
    </>
  );
}

export default GlobeFaqFooter;
