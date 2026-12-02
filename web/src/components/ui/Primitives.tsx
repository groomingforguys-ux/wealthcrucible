"use client";

import { ArrowRight } from "lucide-react";
import {
  type HTMLAttributes,
  type MouseEvent,
  type ReactNode,
  useEffect,
  useRef,
  useState,
} from "react";
import { gsap } from "@/lib/gsap";

interface SpotlightCardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  spotlightColor?: string;
}

/**
 * Institutional surface card with subtle cursor-tracking radial spotlight.
 */
export function SpotlightCard({
  children,
  className = "",
  spotlightColor = "rgba(223, 242, 100, 0.14)",
  onMouseMove,
  onMouseLeave,
  ...rest
}: SpotlightCardProps) {
  const cardRef = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ x: number; y: number; active: boolean }>({
    x: 0,
    y: 0,
    active: false,
  });

  const handleMouseMove = (e: MouseEvent<HTMLDivElement>) => {
    onMouseMove?.(e);
    if (!cardRef.current) return;
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }
    const rect = cardRef.current.getBoundingClientRect();
    setPos({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
      active: true,
    });
  };

  const handleMouseLeave = (e: MouseEvent<HTMLDivElement>) => {
    onMouseLeave?.(e);
    setPos((prev) => ({ ...prev, active: false }));
  };

  return (
    <div
      ref={cardRef}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      className={`relative overflow-hidden rounded-2xl border border-[#182418]/10 bg-[#FFFFFF] ${className}`}
      {...rest}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 transition-opacity duration-300"
        style={{
          opacity: pos.active ? 1 : 0,
          background: `radial-gradient(420px circle at ${pos.x}px ${pos.y}px, ${spotlightColor}, transparent 65%)`,
        }}
      />
      <div className="relative z-10">{children}</div>
    </div>
  );
}

interface MagneticButtonProps {
  children: ReactNode;
  href?: string;
  onClick?: () => void;
  className?: string;
  strength?: number;
  maxPullPx?: number;
  showArrow?: boolean;
  type?: "button" | "submit" | "reset";
  ariaLabel?: string;
}

/**
 * Masked ArrowRight slide micro-interaction on group hover.
 */
export function MaskedArrow({ className = "w-3.5 h-3.5" }: { className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={`relative inline-flex items-center justify-center overflow-hidden ${className}`}
    >
      <ArrowRight
        className={`${className} transition-transform duration-300 ease-out group-hover:translate-x-full`}
      />
      <ArrowRight
        className={`${className} absolute inset-0 -translate-x-full transition-transform duration-300 ease-out group-hover:translate-x-0`}
      />
    </span>
  );
}

/**
 * Tactile button/anchor using gsap.quickTo (±6px magnetic cursor pull) and active scale press.
 */
export function MagneticButton({
  children,
  href,
  onClick,
  className = "",
  strength = 0.16,
  maxPullPx = 6,
  showArrow = false,
  type = "button",
  ariaLabel,
}: MagneticButtonProps) {
  const ref = useRef<HTMLElement>(null);
  const xToRef = useRef<gsap.QuickToFunc | null>(null);
  const yToRef = useRef<gsap.QuickToFunc | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    xToRef.current = gsap.quickTo(el, "x", {
      duration: 0.4,
      ease: "power3.out",
    });
    yToRef.current = gsap.quickTo(el, "y", {
      duration: 0.4,
      ease: "power3.out",
    });

    return () => {
      xToRef.current = null;
      yToRef.current = null;
      gsap.set(el, { clearProps: "transform" });
    };
  }, []);

  const handleMove = (e: MouseEvent<HTMLElement>) => {
    const el = ref.current;
    if (!el || !xToRef.current || !yToRef.current) return;
    const rect = el.getBoundingClientRect();
    const rawDx = (e.clientX - (rect.left + rect.width / 2)) * strength;
    const rawDy = (e.clientY - (rect.top + rect.height / 2)) * strength;
    const dx = Math.max(-maxPullPx, Math.min(maxPullPx, rawDx));
    const dy = Math.max(-maxPullPx, Math.min(maxPullPx, rawDy));
    xToRef.current(dx);
    yToRef.current(dy);
  };

  const handleLeave = () => {
    xToRef.current?.(0);
    yToRef.current?.(0);
  };

  const baseClass = `group inline-flex items-center justify-center gap-2 active:scale-[0.98] ${className}`;

  const content = (
    <>
      {children}
      {showArrow && <MaskedArrow />}
    </>
  );

  if (href) {
    return (
      <a
        ref={ref as React.RefObject<HTMLAnchorElement>}
        href={href}
        aria-label={ariaLabel}
        onMouseMove={handleMove}
        onMouseLeave={handleLeave}
        className={baseClass}
      >
        {content}
      </a>
    );
  }

  return (
    <button
      ref={ref as React.RefObject<HTMLButtonElement>}
      type={type}
      aria-label={ariaLabel}
      onClick={onClick}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      className={baseClass}
    >
      {content}
    </button>
  );
}

interface NumberTickerProps {
  value: number;
  format?: (val: number) => string;
  className?: string;
}

/**
 * Clean tabular-nums numeric display with smooth value interpolation (zero slot-machine odometers).
 */
export function NumberTicker({
  value,
  format = (v) => Math.round(v).toLocaleString("en-IN"),
  className = "",
}: NumberTickerProps) {
  const [displayValue, setDisplayValue] = useState(value);
  const prevValueRef = useRef(value);

  useEffect(() => {
    const start = prevValueRef.current;
    const end = value;
    if (start === end) return;

    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      prevValueRef.current = end;
      setDisplayValue(end);
      return;
    }

    let rafId = 0;
    const duration = 260;
    const startTime = performance.now();

    const step = (now: number) => {
      const t = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      const current = start + (end - start) * eased;
      setDisplayValue(current);
      if (t < 1) {
        rafId = requestAnimationFrame(step);
      } else {
        prevValueRef.current = end;
        setDisplayValue(end);
      }
    };

    rafId = requestAnimationFrame(step);
    return () => cancelAnimationFrame(rafId);
  }, [value]);

  return (
    <span className={`tabular-nums ${className}`}>{format(displayValue)}</span>
  );
}

interface BorderBeamProps {
  className?: string;
  durationSeconds?: number;
}

/**
 * Thin moving olive-lemon light hairline tracing the perimeter of a rounded container.
 * Automatically disables animation under prefers-reduced-motion.
 */
export function BorderBeam({
  className = "",
  durationSeconds = 7,
}: BorderBeamProps) {
  return (
    <span
      aria-hidden="true"
      className={`pointer-events-none absolute inset-0 rounded-[inherit] overflow-hidden ${className}`}
      style={{
        padding: "1px",
        WebkitMask:
          "linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)",
        WebkitMaskComposite: "xor",
        maskComposite: "exclude",
      }}
    >
      <span
        className="block absolute -inset-[100%] motion-reduce:hidden animate-[spin_7s_linear_infinite]"
        style={{
          animationDuration: `${durationSeconds}s`,
          background:
            "conic-gradient(from 0deg, transparent 0deg 295deg, rgba(140, 154, 46, 0.35) 318deg, #DFF264 342deg, rgba(140, 154, 46, 0.85) 354deg, transparent 360deg)",
        }}
      />
    </span>
  );
}

