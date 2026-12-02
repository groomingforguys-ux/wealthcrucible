"use client";

import { Edges } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { gsap } from "@/lib/gsap";

export interface CoinEntranceState {
  y: number;
  scale: number;
  rotY: number;
}

interface SpadeRupeeCoin3DProps {
  scrollSpinRef: React.MutableRefObject<number>;
  entranceRef: React.MutableRefObject<CoinEntranceState>;
  beatSpinRef?: React.MutableRefObject<number>;
}

const VERTEX_SHADER = /* glsl */ `
  varying vec3 vWorldNormal;
  void main() {
    vWorldNormal = normalize((modelMatrix * vec4(normal, 0.0)).xyz);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const FRAGMENT_SHADER = /* glsl */ `
  uniform vec3 uLightDir;
  varying vec3 vWorldNormal;

  float hatchMask(float coord, float thickness) {
    float d = abs(fract(coord) - 0.5);
    float w = max(fwidth(coord), 0.001);
    return 1.0 - smoothstep(thickness - w, thickness + w, d);
  }

  void main() {
    vec3 N = normalize(vWorldNormal);
    vec3 L = normalize(uLightDir);
    // Crisp directional ramp biased slightly so lit front faces sit cleanly in > 0.72
    float NdotL = clamp(dot(N, L) * 0.65 + 0.35, 0.0, 1.0);

    // 45 deg and -45 deg screen-space coordinates for crisp anti-aliased pen hatching
    vec2 p = gl_FragCoord.xy;
    float rot45 = (p.x + p.y) * 0.70710678;
    float rotNeg45 = (p.x - p.y) * 0.70710678;

    vec3 colLit = vec3(0.9608, 0.9882, 0.9216);      // #F5FCEB
    vec3 colMid = vec3(0.9176, 0.9569, 0.8549);      // #EAF4DA
    vec3 colShadow = vec3(0.8627, 0.9216, 0.7765);   // #DCEBC6
    vec3 colDeep = vec3(0.8078, 0.8863, 0.7059);     // #CEE2B4

    vec3 inkMid = vec3(0.2314, 0.2980, 0.1961);      // #3B4C32
    vec3 inkShadow = vec3(0.1412, 0.2118, 0.1098);   // #24361C
    vec3 inkDeep = vec3(0.0980, 0.1569, 0.0667);     // #192811

    vec3 finalColor = colLit;

    if (NdotL > 0.72) {
      finalColor = colLit;
    } else if (NdotL > 0.42) {
      float h = hatchMask(rot45 * 0.14, 0.085);
      finalColor = mix(colMid, inkMid, h * 0.78);
    } else if (NdotL > 0.18) {
      float h = hatchMask(rot45 * 0.21, 0.11);
      finalColor = mix(colShadow, inkShadow, h * 0.88);
    } else {
      float h1 = hatchMask(rot45 * 0.22, 0.115);
      float h2 = hatchMask(rotNeg45 * 0.22, 0.115);
      float crossH = max(h1, h2);
      finalColor = mix(colDeep, inkDeep, crossH * 0.92);
    }

    gl_FragColor = vec4(finalColor, 1.0);
  }
`;

/**
 * Thick outer coin rim ring (r = 1.48) with 36 subtle currency-milled flutes and circular hole (r = 1.16).
 */
function createSculptedRimRingGeometry(): THREE.ExtrudeGeometry {
  const flutes = 36;
  const baseR = 1.468;
  const amp = 0.012;
  const holeR = 1.16;

  const shape = new THREE.Shape();
  const steps = flutes * 6;
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * Math.PI * 2;
    const r = baseR + Math.cos(t * flutes) * amp;
    const x = Math.cos(t) * r;
    const y = Math.sin(t) * r;
    if (i === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  }
  shape.closePath();

  const hole = new THREE.Path();
  hole.absarc(0, 0, holeR, 0, Math.PI * 2, true);
  shape.holes.push(hole);

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.40,
    bevelEnabled: true,
    bevelThickness: 0.035,
    bevelSize: 0.035,
    bevelSegments: 2,
    curveSegments: 64,
  });
  geo.center();
  return geo;
}

/**
 * Bold, monumental architectural Indian Rupee (₹) relief spanning ~68% of the inner diameter.
 */
function createMonumentalRupeeGeometry(): THREE.ExtrudeGeometry {
  const shapes: THREE.Shape[] = [];

  // Thick top horizontal bar
  const topBar = new THREE.Shape();
  topBar.moveTo(-0.44, 0.56);
  topBar.lineTo(0.47, 0.56);
  topBar.lineTo(0.42, 0.41);
  topBar.lineTo(-0.44, 0.41);
  topBar.closePath();
  shapes.push(topBar);

  // Thick second horizontal bar
  const midBar = new THREE.Shape();
  midBar.moveTo(-0.44, 0.27);
  midBar.lineTo(0.47, 0.27);
  midBar.lineTo(0.42, 0.12);
  midBar.lineTo(-0.44, 0.12);
  midBar.closePath();
  shapes.push(midBar);

  // Generous sweeping curved bowl & sharp diagonal leg
  const body = new THREE.Shape();
  body.moveTo(-0.10, 0.45);
  body.lineTo(0.05, 0.45);
  body.bezierCurveTo(0.32, 0.45, 0.39, 0.29, 0.39, 0.16);
  body.bezierCurveTo(0.39, -0.04, 0.18, -0.16, -0.12, -0.16);
  body.lineTo(0.38, -0.62);
  body.lineTo(0.17, -0.62);
  body.lineTo(-0.36, -0.13);
  body.lineTo(-0.36, -0.01);
  body.lineTo(-0.07, -0.01);
  body.bezierCurveTo(0.13, -0.01, 0.23, 0.06, 0.23, 0.18);
  body.bezierCurveTo(0.23, 0.29, 0.14, 0.34, -0.10, 0.34);
  body.closePath();
  shapes.push(body);

  const geo = new THREE.ExtrudeGeometry(shapes, {
    depth: 0.46,
    bevelEnabled: true,
    bevelThickness: 0.03,
    bevelSize: 0.025,
    bevelSegments: 2,
    curveSegments: 24,
  });

  geo.computeBoundingBox();
  if (geo.boundingBox) {
    const center = new THREE.Vector3();
    geo.boundingBox.getCenter(center);
    geo.translate(-center.x, -center.y, -center.z);
  }
  geo.scale(1.32, 1.32, 1);
  return geo;
}

function SculptedHatchCoinMesh({
  scrollSpinRef,
  entranceRef,
  beatSpinRef,
  clickSpinRef,
}: SpadeRupeeCoin3DProps & { clickSpinRef: React.MutableRefObject<number> }) {
  const groupRef = useRef<THREE.Group>(null);

  const assets = useMemo(() => {
    const rimGeo = createSculptedRimRingGeometry();
    const plateGeo = new THREE.CylinderGeometry(1.19, 1.19, 0.14, 64);
    const rupeeGeo = createMonumentalRupeeGeometry();

    const hatchMaterial = new THREE.ShaderMaterial({
      uniforms: {
        uLightDir: {
          value: new THREE.Vector3(-0.6, 0.85, 0.9).normalize(),
        },
      },
      vertexShader: VERTEX_SHADER,
      fragmentShader: FRAGMENT_SHADER,
    });

    return {
      rimGeo,
      plateGeo,
      rupeeGeo,
      hatchMaterial,
    };
  }, []);

  useEffect(() => {
    return () => {
      assets.rimGeo.dispose();
      assets.plateGeo.dispose();
      assets.rupeeGeo.dispose();
      assets.hatchMaterial.dispose();
    };
  }, [assets]);

  useFrame((state, delta) => {
    const g = groupRef.current;
    if (!g) return;

    const elapsed = state.clock.getElapsedTime();
    const clampedDelta = Math.min(delta, 0.05);
    const ent = entranceRef.current;

    const floatY = Math.sin(elapsed * 1.35) * 0.045;
    g.position.y = ent.y + floatY;
    g.scale.setScalar(ent.scale);

    const baseRotX = 0.22;
    const baseRotZ = -0.08;

    // Smooth damped cursor parallax (±12° = ±0.209 rad) + ScrollTrigger spin + beat/click flourish
    const targetRotY =
      ent.rotY +
      (beatSpinRef?.current ?? 0) +
      clickSpinRef.current +
      scrollSpinRef.current * 1.07 +
      THREE.MathUtils.clamp(state.pointer.x * 0.209, -0.209, 0.209);
    const targetRotX =
      baseRotX +
      THREE.MathUtils.clamp(-state.pointer.y * 0.209, -0.209, 0.209);

    g.rotation.y = THREE.MathUtils.lerp(
      g.rotation.y,
      targetRotY,
      1 - Math.exp(-10 * clampedDelta)
    );
    g.rotation.x = THREE.MathUtils.lerp(
      g.rotation.x,
      targetRotX,
      1 - Math.exp(-10 * clampedDelta)
    );
    g.rotation.z = baseRotZ;
  });

  return (
    <group
      ref={groupRef}
      position={[0, -0.9, 0]}
      scale={1}
      rotation={[0.22, -1.15, -0.08]}
    >
      {/* Thick outer coin rim ring */}
      <mesh geometry={assets.rimGeo} material={assets.hatchMaterial}>
        <Edges threshold={22} color="#192811" />
      </mesh>

      {/* Recessed inner coin plate creating ~0.13 deep front & back bowls */}
      <mesh
        geometry={assets.plateGeo}
        material={assets.hatchMaterial}
        rotation={[Math.PI / 2, 0, 0]}
      >
        <Edges threshold={22} color="#192811" />
      </mesh>

      {/* Bold deeply extruded ₹ centerpiece proud of the recessed bowl */}
      <mesh geometry={assets.rupeeGeo} material={assets.hatchMaterial}>
        <Edges threshold={22} color="#192811" />
      </mesh>
    </group>
  );
}

export default function SpadeRupeeCoin3D({
  scrollSpinRef,
  entranceRef,
  beatSpinRef,
}: SpadeRupeeCoin3DProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const clickSpinRef = useRef<number>(0);
  const [isInView, setIsInView] = useState(true);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || !("IntersectionObserver" in window)) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (entry) setIsInView(entry.isIntersecting);
      },
      { threshold: 0.05 }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const handleClick = () => {
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }
    gsap.to(clickSpinRef, {
      current: clickSpinRef.current + Math.PI * 2,
      duration: 0.85,
      ease: "back.out(1.4)",
      overwrite: "auto",
    });
  };

  return (
    <div
      ref={containerRef}
      role="button"
      tabIndex={0}
      aria-label="Spin 3D Rupee coin"
      onClick={handleClick}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          handleClick();
        }
      }}
      title="Click to spin"
      className="w-full h-full cursor-pointer rounded-full focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest-deep"
    >
      <Canvas
        frameloop={isInView ? "always" : "never"}
        dpr={[1, 2]}
        camera={{ position: [0, 0, 7.2], fov: 32 }}
        gl={{
          antialias: true,
          alpha: true,
          powerPreference: "high-performance",
        }}
      >
        <SculptedHatchCoinMesh
          scrollSpinRef={scrollSpinRef}
          entranceRef={entranceRef}
          beatSpinRef={beatSpinRef}
          clickSpinRef={clickSpinRef}
        />
      </Canvas>
    </div>
  );
}
