import { useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Easing } from 'react-native';
import gsap from 'gsap';

/**
 * Quiet-luxury motion curves aligned with Emil Kowalski's design engineering rules.
 * Strong ease-out gives immediate tactile response; never use ease-in for UI entries.
 */
export const EASE_OUT = Easing.bezier(0.23, 1, 0.32, 1);
export const EASE_IN_OUT = Easing.bezier(0.77, 0, 0.175, 1);
export const EASE_DRAWER = Easing.bezier(0.32, 0.72, 0, 1);

export const MOTION_DURATION = {
  press: 120,
  chip: 190,
  card: 280,
  bar: 420,
  sheet: 300,
  countUp: 0.65, // seconds (GSAP)
} as const;

/**
 * Apple WWDC-calibrated spring presets (100% Expo Go safe, native driver):
 * - SPRING_SMOOTH: critically damped (0% bounce) for slides, ribbons, sheets.
 * - SPRING_TACTILE: ~15% bounce for press-release, segmented/tab pills, checks.
 */
export const SPRING_SMOOTH = {
  stiffness: 220,
  damping: 28,
  mass: 1,
  useNativeDriver: true,
} as const;

export const SPRING_TACTILE = {
  stiffness: 320,
  damping: 22,
  mass: 0.9,
  useNativeDriver: true,
} as const;

export const STAGGER_MS = 48;

/**
 * Subscribes to the OS Reduce Motion accessibility setting.
 */
export function useReduceMotion(): boolean {
  const [reduceMotion, setReduceMotion] = useState(false);

  useEffect(() => {
    let mounted = true;
    AccessibilityInfo.isReduceMotionEnabled()
      .then((enabled) => {
        if (mounted) setReduceMotion(Boolean(enabled));
      })
      .catch(() => {});

    const sub = AccessibilityInfo.addEventListener(
      'reduceMotionChanged',
      (enabled) => setReduceMotion(Boolean(enabled))
    );

    return () => {
      mounted = false;
      sub.remove();
    };
  }, []);

  return reduceMotion;
}

interface GsapNumberOptions {
  /** Duration in seconds (default 0.65s). */
  duration?: number;
  /** Delay in seconds (default 0s). */
  delay?: number;
  /** Decimal precision for rounding updates (default 0). */
  decimals?: number;
  /** Starting value on initial mount (default 0). */
  from?: number;
}

/**
 * Uses GSAP's core tween engine to smoothly interpolate financial KPI numbers
 * (₹ portfolio value, suitability score, compounding projections, percentages).
 * Runs with full cleanup and respects the OS Reduce Motion setting.
 */
export function useGsapNumber(
  target: number,
  { duration = MOTION_DURATION.countUp, delay = 0, decimals = 0, from }: GsapNumberOptions = {}
): number {
  const reduceMotion = useReduceMotion();
  const initialValue = reduceMotion ? target : from !== undefined ? from : target;
  const [displayValue, setDisplayValue] = useState<number>(initialValue);
  const proxyRef = useRef({ value: initialValue });
  const tweenRef = useRef<gsap.core.Tween | null>(null);

  useEffect(() => {
    tweenRef.current?.kill();

    if (reduceMotion) {
      proxyRef.current.value = target;
      setDisplayValue(target);
      return;
    }

    const factor = Math.pow(10, decimals);
    tweenRef.current = gsap.to(proxyRef.current, {
      value: target,
      duration,
      delay,
      ease: 'power3.out',
      onUpdate: () => {
        const rounded = Math.round(proxyRef.current.value * factor) / factor;
        setDisplayValue(rounded);
      },
      onComplete: () => {
        proxyRef.current.value = target;
        setDisplayValue(target);
      },
    });

    return () => {
      tweenRef.current?.kill();
    };
  }, [target, duration, delay, decimals, reduceMotion]);

  return displayValue;
}

interface GsapProgressOptions {
  /** Duration in seconds (default 0.7s). */
  duration?: number;
  /** Delay in seconds (default 0s). */
  delay?: number;
  /** Starting value on first mount (default 0). */
  from?: number;
}

/**
 * Uses GSAP to interpolate a normalized 0..1 progress value for SVG strokes
 * (e.g. suitability score ring) and custom progress visualizations.
 */
export function useGsapProgress(
  target: number,
  { duration = 0.72, delay = 0, from = 0 }: GsapProgressOptions = {}
): number {
  const reduceMotion = useReduceMotion();
  const clamped = Math.max(0, Math.min(1, target));
  const [progress, setProgress] = useState(reduceMotion ? clamped : from);
  const proxyRef = useRef({ value: reduceMotion ? clamped : from });
  const tweenRef = useRef<gsap.core.Tween | null>(null);

  useEffect(() => {
    tweenRef.current?.kill();

    if (reduceMotion) {
      proxyRef.current.value = clamped;
      setProgress(clamped);
      return;
    }

    tweenRef.current = gsap.to(proxyRef.current, {
      value: clamped,
      duration,
      delay,
      ease: 'power3.out',
      onUpdate: () => setProgress(proxyRef.current.value),
      onComplete: () => {
        proxyRef.current.value = clamped;
        setProgress(clamped);
      },
    });

    return () => {
      tweenRef.current?.kill();
    };
  }, [clamped, duration, delay, reduceMotion]);

  return progress;
}
