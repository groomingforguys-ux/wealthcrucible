"use client";

import { useEffect, useRef, useState } from "react";
import HL from "@/lib/hairline-kernel";

const W = 74;
const D = 54;
const TH = 8.5;
const GAP = 14;
const R = 7;
const B = 1.6;
const LABELS = ["debt", "gold", "equity"] as const;
const REST_DX = [0, -5, 9];
const REST_DY = [0, 6, -7];

interface HairlineRebalancerProps {
  driftPct?: number;
  className?: string;
}

export default function HairlineRebalancer({
  driftPct = 5,
  className = "",
}: HairlineRebalancerProps) {
  const stageRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const readRef = useRef<HTMLSpanElement>(null);
  const ctrlRef = useRef<{ set: (v: number) => void } | null>(null);
  const [activeLabel, setActiveLabel] = useState<string>("rest");

  useEffect(() => {
    const stage = stageRef.current;
    const svg = svgRef.current;
    const read = readRef.current;
    if (!stage || !svg || !read) return;

    // Clear previous SVG nodes on re-mount
    while (svg.firstChild) svg.removeChild(svg.firstChild);

    const {
      Cam,
      clamp,
      facing,
      fit,
      poly,
      prism,
      proj,
      put,
      ringAt,
      rings,
      seg,
      tdone,
      tset,
      tval,
      tween,
      disposer,
      mk,
      place,
      pointer,
      reflect,
      register,
      solid,
    } = HL as Record<string, (...args: unknown[]) => unknown>;

    const bag = (disposer as () => { add: (fn: () => void) => void; dispose: () => void })();
    let driftScale = (clamp as (v: number, a: number, b: number) => number)(driftPct / 5, 0, 2);

    const C = (Cam as (az: number, k: number, s: number) => unknown)(45, 0.5, 1.78);
    (fit as (c: unknown, pts: number[][], cx: number, cy: number) => void)(
      C,
      [
        [-22, -18, 0],
        [W + 22, D + 18, 0],
        [-22, -18, 2 * GAP + TH + 8],
        [W + 22, D + 18, 2 * GAP + TH + 8],
      ],
      200,
      166
    );
    const P = (proj as (c: unknown) => (x: number, y: number, z: number) => [number, number])(C);
    const front = (facing as (c: unknown) => (q: unknown) => boolean)(C);

    const g = (mk as (tag: string, attrs: Record<string, string>, parent: Element) => SVGGElement)(
      "g",
      {},
      svg
    );
    const [baseRing] = (rings as (x0: number, y0: number, x1: number, y1: number, r: number, b: number) => unknown[])(
      -6,
      -6,
      W + 6,
      D + 6,
      R + 2,
      B
    );
    (reflect as (...args: unknown[]) => void)(svg, g, P, front, baseRing, 0, 12);

    (mk as (tag: string, attrs: Record<string, string>, parent: Element) => SVGElement)(
      "path",
      { d: (poly as (pts: unknown) => string)((ringAt as (p: unknown, r: unknown, z: number) => unknown)(P, baseRing, 0)), class: "nf dash" },
      g
    );
    const axisX = (seg as (a: [number, number], b: [number, number]) => string)(P(W / 2, -12, 0), P(W / 2, D + 12, 0));
    const axisY = (seg as (a: [number, number], b: [number, number]) => string)(P(-12, D / 2, 0), P(W + 12, D / 2, 0));
    (mk as (tag: string, attrs: Record<string, string>, parent: Element) => SVGElement)(
      "path",
      { d: axisX + axisY, class: "nf dash" },
      g
    );

    const [plateRing, plateInner] = (rings as (x0: number, y0: number, x1: number, y1: number, r: number, b: number) => unknown[])(
      0,
      0,
      W,
      D,
      R,
      B
    );

    interface PlateNode {
      i: number;
      s: { g: SVGGElement; sil: SVGPathElement; cr: SVGPathElement };
      dots: SVGElement[];
      dx: unknown;
      dy: unknown;
      lz: unknown;
      lastKey: string;
    }

    const plates: PlateNode[] = [];
    for (let i = 0; i < 3; i++) {
      const grp = (mk as (tag: string, attrs: Record<string, string>, parent: Element) => SVGGElement)("g", {}, g);
      const s = (solid as (p: Element) => { g: SVGGElement; sil: SVGPathElement; cr: SVGPathElement })(grp);
      const dots: SVGElement[] = [];
      for (let k = 0; k < 3; k++) {
        dots.push(
          (mk as (tag: string, attrs: Record<string, string | number>, parent: Element) => SVGElement)(
            "circle",
            { r: 1.15, class: "dot " + (k <= i ? "m" : "off") },
            grp
          )
        );
      }
      plates.push({
        i,
        s,
        dots,
        dx: (tween as (v: number) => unknown)(REST_DX[i] * driftScale),
        dy: (tween as (v: number) => unknown)(REST_DY[i] * driftScale),
        lz: (tween as (v: number) => unknown)(0),
        lastKey: "",
      });
    }

    const restCentersY = [0, 1, 2].map((i) => P(W / 2, D / 2, i * GAP + TH / 2)[1]);
    let active = -1;

    function applyTargets(now: number) {
      for (let i = 0; i < 3; i++) {
        const p = plates[i];
        const dist = active >= 0 ? Math.abs(i - active) : Math.abs(2 - i);
        const delay = dist * 45;
        (tset as (tw: unknown, to: number, now: number, delay: number) => void)(
          p.dx,
          active >= 0 ? 0 : REST_DX[i] * driftScale,
          now,
          delay
        );
        (tset as (tw: unknown, to: number, now: number, delay: number) => void)(
          p.dy,
          active >= 0 ? 0 : REST_DY[i] * driftScale,
          now,
          delay
        );
        (tset as (tw: unknown, to: number, now: number, delay: number) => void)(
          p.lz,
          active === i ? 6 : 0,
          now,
          delay
        );
        const isHi = active >= 0 ? active === i : i === 2;
        p.s.sil.classList.toggle("hi", isHi);
        for (let k = 0; k < 3; k++) {
          p.dots[k].setAttribute("class", "dot " + (k <= i ? (isHi ? "" : "m") : "off"));
        }
      }
      const nextLabel = active >= 0 ? LABELS[active] : "rest";
      read!.textContent = nextLabel;
      setActiveLabel(nextLabel);
    }

    function draw(now: number) {
      let moving = false;
      for (let i = 0; i < 3; i++) {
        const p = plates[i];
        const dx = (tval as (tw: unknown, now: number) => number)(p.dx, now);
        const dy = (tval as (tw: unknown, now: number) => number)(p.dy, now);
        const lz = (tval as (tw: unknown, now: number) => number)(p.lz, now);
        if (
          !(tdone as (tw: unknown, now: number) => boolean)(p.dx, now) ||
          !(tdone as (tw: unknown, now: number) => boolean)(p.dy, now) ||
          !(tdone as (tw: unknown, now: number) => boolean)(p.lz, now)
        ) {
          moving = true;
        }

        const key = `${dx.toFixed(2)},${dy.toFixed(2)},${lz.toFixed(2)}`;
        if (key === p.lastKey) continue;
        p.lastKey = key;

        const z0 = i * GAP + lz;
        const z1 = z0 + TH;
        const shiftedProj = (u: number, v: number, z: number) => P(u + dx, v + dy, z);
        (put as (s: unknown, paths: unknown) => void)(
          p.s,
          (prism as (...args: unknown[]) => unknown)(shiftedProj, front, plateRing, plateInner, z0, z1)
        );
        for (let k = 0; k < 3; k++) {
          (place as (el: Element, pt: [number, number]) => void)(
            p.dots[k],
            shiftedProj(10 + k * 5.5, D - 7, z1)
          );
        }
      }
      return moving;
    }

    const loop = (register as (s: Element, tick: (dt: number, now: number) => boolean) => { wake: () => void })(
      stage,
      (_dt, now) => draw(now)
    );
    applyTargets(performance.now());
    draw(performance.now());

    bag.add(
      (pointer as (s: Element, handlers: Record<string, (pt: [number, number]) => void>) => () => void)(stage, {
        move([sx, sy]) {
          if (sx < 60 || sx > 340 || sy < 25 || sy > 295) {
            if (active !== -1) {
              active = -1;
              applyTargets(performance.now());
              loop.wake();
            }
            return;
          }
          let best = 0;
          let bestD = Infinity;
          for (let i = 0; i < 3; i++) {
            const d = Math.abs(sy - restCentersY[i]);
            if (d < bestD) {
              bestD = d;
              best = i;
            }
          }
          if (best !== active) {
            active = best;
            applyTargets(performance.now());
            loop.wake();
          }
        },
        leave() {
          if (active !== -1) {
            active = -1;
            applyTargets(performance.now());
            loop.wake();
          }
        },
      })
    );

    ctrlRef.current = {
      set(nextVal: number) {
        driftScale = (clamp as (v: number, a: number, b: number) => number)(nextVal / 5, 0, 2);
        applyTargets(performance.now());
        loop.wake();
      },
    };

    return () => {
      ctrlRef.current = null;
      bag.dispose();
    };
  }, []);

  useEffect(() => {
    ctrlRef.current?.set(driftPct);
  }, [driftPct]);

  return (
    <div
      ref={stageRef}
      className={`hairline-stage relative rounded-xl border border-ink/10 bg-surface-white select-none ${className}`}
    >
      <div className="flex items-center justify-between px-4 pt-3 text-[11px] font-mono text-ink-muted">
        <span>drift-rebalancer</span>
        <span ref={readRef} aria-live="polite">
          {activeLabel}
        </span>
      </div>
      <svg
        ref={svgRef}
        viewBox="0 0 400 320"
        className="w-full h-auto block"
        role="img"
        aria-label="Isometric three-asset portfolio plates snapping from drift into alignment"
      />
    </div>
  );
}
