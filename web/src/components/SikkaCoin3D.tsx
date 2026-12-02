"use client";

import { Environment, Lightformer } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { gsap, registerGsap } from "@/lib/gsap";

const BASE_ROTATION_X = 0.22;
const BASE_ROTATION_Y = -0.38;
const BASE_ROTATION_Z = 0;

/**
 * Generates procedural vertical-ridge bump & roughness maps for the milled coin rim.
 */
function createMilledRimTextures(): {
  bumpMap: THREE.CanvasTexture;
  roughnessMap: THREE.CanvasTexture;
} {
  const width = 1024;
  const height = 128;

  const bumpCanvas = document.createElement("canvas");
  bumpCanvas.width = width;
  bumpCanvas.height = height;
  const bCtx = bumpCanvas.getContext("2d");

  const roughCanvas = document.createElement("canvas");
  roughCanvas.width = width;
  roughCanvas.height = height;
  const rCtx = roughCanvas.getContext("2d");

  if (bCtx && rCtx) {
    const ridges = 220;
    for (let x = 0; x < width; x++) {
      const phase = (x / width) * ridges * Math.PI * 2;
      const ridge = 0.5 + 0.5 * Math.sin(phase);
      const bVal = Math.round(28 + ridge * 227);
      bCtx.fillStyle = `rgb(${bVal},${bVal},${bVal})`;
      bCtx.fillRect(x, 0, 1, height);

      const rVal = Math.round(24 + (1 - ridge) * 76);
      rCtx.fillStyle = `rgb(${rVal},${rVal},${rVal})`;
      rCtx.fillRect(x, 0, 1, height);
    }
  }

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);
  bumpMap.wrapS = THREE.RepeatWrapping;
  bumpMap.wrapT = THREE.ClampToEdgeWrapping;
  bumpMap.needsUpdate = true;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.ClampToEdgeWrapping;
  roughnessMap.needsUpdate = true;

  return { bumpMap, roughnessMap };
}

/**
 * Generates concentric radial brushed micro-grain and engraved SIKKA WEALTH · DIRECT DEMAT ring.
 */
function createCoinFaceTextures(mirrored = false): {
  bumpMap: THREE.CanvasTexture;
  roughnessMap: THREE.CanvasTexture;
} {
  const size = 1024;
  const cx = size / 2;
  const cy = size / 2;

  const bumpCanvas = document.createElement("canvas");
  bumpCanvas.width = size;
  bumpCanvas.height = size;
  const bCtx = bumpCanvas.getContext("2d");

  const roughCanvas = document.createElement("canvas");
  roughCanvas.width = size;
  roughCanvas.height = size;
  const rCtx = roughCanvas.getContext("2d");

  if (bCtx && rCtx) {
    bCtx.fillStyle = "#808080";
    bCtx.fillRect(0, 0, size, size);

    rCtx.fillStyle = "#424242";
    rCtx.fillRect(0, 0, size, size);

    // Radial brushed micro-grain
    for (let r = 18; r < size * 0.49; r += 2) {
      const alpha = 0.035 + ((r * 17) % 10) * 0.005;
      const bright = r % 4 === 0 ? 156 : 104;
      bCtx.strokeStyle = `rgba(${bright},${bright},${bright},${alpha})`;
      bCtx.lineWidth = 1;
      bCtx.beginPath();
      bCtx.arc(cx, cy, r, 0, Math.PI * 2);
      bCtx.stroke();

      const rShade = r % 4 === 0 ? 64 : 82;
      rCtx.strokeStyle = `rgba(${rShade},${rShade},${rShade},0.22)`;
      rCtx.lineWidth = 1;
      rCtx.beginPath();
      rCtx.arc(cx, cy, r, 0, Math.PI * 2);
      rCtx.stroke();
    }

    // Inner track rings
    bCtx.strokeStyle = "rgba(40, 40, 40, 0.72)";
    bCtx.lineWidth = 3;
    bCtx.beginPath();
    bCtx.arc(cx, cy, size * 0.39, 0, Math.PI * 2);
    bCtx.stroke();

    bCtx.beginPath();
    bCtx.arc(cx, cy, size * 0.465, 0, Math.PI * 2);
    bCtx.stroke();

    const legend = "SIKKA WEALTH \u00B7 DIRECT DEMAT \u00B7 ";
    const textRadius = size * 0.428;
    const repeated = legend + legend;

    const drawCircularText = (
      ctx: CanvasRenderingContext2D,
      fillStyle: string
    ) => {
      ctx.save();
      ctx.translate(cx, cy);
      if (mirrored) {
        ctx.scale(-1, 1);
      }
      ctx.font = "600 22px system-ui, -apple-system, sans-serif";
      ctx.fillStyle = fillStyle;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      const totalChars = repeated.length;
      const step = (Math.PI * 2) / totalChars;

      for (let i = 0; i < totalChars; i++) {
        const angle = -Math.PI / 2 + i * step;
        ctx.save();
        ctx.rotate(angle);
        ctx.translate(0, -textRadius);
        ctx.fillText(repeated[i], 0, 0);
        ctx.restore();
      }
      ctx.restore();
    };

    drawCircularText(bCtx, "rgba(235, 235, 235, 0.88)");
    drawCircularText(rCtx, "rgba(28, 28, 28, 0.88)");
  }

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);
  bumpMap.colorSpace = THREE.NoColorSpace;
  bumpMap.anisotropy = 4;
  bumpMap.needsUpdate = true;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.colorSpace = THREE.NoColorSpace;
  roughnessMap.anisotropy = 4;
  roughnessMap.needsUpdate = true;

  return { bumpMap, roughnessMap };
}

/**
 * Builds a thick extruded 3D Rupee (₹) relief centered at (0, 0).
 */
function createRupeeGeometry(): THREE.ExtrudeGeometry {
  const shapes: THREE.Shape[] = [];

  const topBar = new THREE.Shape();
  topBar.moveTo(-0.42, 0.54);
  topBar.lineTo(0.45, 0.54);
  topBar.lineTo(0.4, 0.41);
  topBar.lineTo(-0.42, 0.41);
  topBar.closePath();
  shapes.push(topBar);

  const midBar = new THREE.Shape();
  midBar.moveTo(-0.42, 0.27);
  midBar.lineTo(0.45, 0.27);
  midBar.lineTo(0.4, 0.14);
  midBar.lineTo(-0.42, 0.14);
  midBar.closePath();
  shapes.push(midBar);

  const body = new THREE.Shape();
  body.moveTo(-0.09, 0.44);
  body.lineTo(0.04, 0.44);
  body.bezierCurveTo(0.3, 0.44, 0.37, 0.29, 0.37, 0.17);
  body.bezierCurveTo(0.37, -0.02, 0.17, -0.14, -0.12, -0.14);
  body.lineTo(0.36, -0.6);
  body.lineTo(0.17, -0.6);
  body.lineTo(-0.34, -0.12);
  body.lineTo(-0.34, -0.01);
  body.lineTo(-0.07, -0.01);
  body.bezierCurveTo(0.12, -0.01, 0.22, 0.06, 0.22, 0.18);
  body.bezierCurveTo(0.22, 0.29, 0.14, 0.34, -0.09, 0.34);
  body.closePath();
  shapes.push(body);

  const geo = new THREE.ExtrudeGeometry(shapes, {
    depth: 0.09,
    bevelEnabled: true,
    bevelThickness: 0.016,
    bevelSize: 0.012,
    bevelSegments: 4,
    curveSegments: 24,
  });

  geo.computeBoundingBox();
  if (geo.boundingBox) {
    const center = new THREE.Vector3();
    geo.boundingBox.getCenter(center);
    geo.translate(-center.x, -center.y, 0);
  }

  return geo;
}

/**
 * Builds an extruded geometric Sikka monogram for the reverse face.
 */
function createMonogramGeometry(): THREE.ExtrudeGeometry {
  const shapes: THREE.Shape[] = [];

  const outer = new THREE.Shape();
  outer.moveTo(0, 0.68);
  outer.lineTo(0.68, 0);
  outer.lineTo(0, -0.68);
  outer.lineTo(-0.68, 0);
  outer.closePath();

  const innerHole = new THREE.Path();
  innerHole.moveTo(0, 0.5);
  innerHole.lineTo(-0.5, 0);
  innerHole.lineTo(0, -0.5);
  innerHole.lineTo(0.5, 0);
  innerHole.closePath();
  outer.holes.push(innerHole);
  shapes.push(outer);

  const upperBar = new THREE.Shape();
  upperBar.moveTo(-0.26, 0.09);
  upperBar.lineTo(0.26, 0.09);
  upperBar.lineTo(0.16, 0.25);
  upperBar.lineTo(-0.16, 0.25);
  upperBar.closePath();
  shapes.push(upperBar);

  const lowerBar = new THREE.Shape();
  lowerBar.moveTo(-0.26, -0.09);
  lowerBar.lineTo(0.26, -0.09);
  lowerBar.lineTo(0.16, -0.25);
  lowerBar.lineTo(-0.16, -0.25);
  lowerBar.closePath();
  shapes.push(lowerBar);

  return new THREE.ExtrudeGeometry(shapes, {
    depth: 0.08,
    bevelEnabled: true,
    bevelThickness: 0.014,
    bevelSize: 0.01,
    bevelSegments: 4,
    curveSegments: 16,
  });
}

interface ScrollMotionState {
  rotYOffset: number;
  scale: number;
}

function SculpturalSikkaCoin({
  flipCount,
  scrollStateRef,
}: {
  flipCount: number;
  scrollStateRef: React.MutableRefObject<ScrollMotionState>;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const currentFlipRef = useRef(0);
  const flipVelocityRef = useRef(0);

  const assets = useMemo(() => {
    const rimTex = createMilledRimTextures();
    const frontTex = createCoinFaceTextures(false);
    const backTex = createCoinFaceTextures(true);

    // Sculptural coin: radius 1.85, depth 0.38, multi-step beveled collar
    const rimGeo = new THREE.CylinderGeometry(1.85, 1.85, 0.38, 72, 1, true);
    const coreGeo = new THREE.CylinderGeometry(1.76, 1.76, 0.26, 64);
    const outerCollarGeo = new THREE.TorusGeometry(1.76, 0.092, 24, 96);
    const innerCollarGeo = new THREE.TorusGeometry(1.62, 0.036, 18, 96);
    const legendRingGeo = new THREE.TorusGeometry(1.32, 0.018, 16, 96);
    const facePlateGeo = new THREE.CircleGeometry(1.64, 64);
    const rupeeGeo = createRupeeGeometry();
    const monogramGeo = createMonogramGeometry();

    const rimMat = new THREE.MeshStandardMaterial({
      color: "#DDE5C6",
      metalness: 0.98,
      roughness: 0.12,
      bumpMap: rimTex.bumpMap,
      bumpScale: 0.036,
      roughnessMap: rimTex.roughnessMap,
      side: THREE.DoubleSide,
    });

    const collarMat = new THREE.MeshStandardMaterial({
      color: "#DDE5C6",
      metalness: 0.98,
      roughness: 0.12,
    });

    const coreMat = new THREE.MeshStandardMaterial({
      color: "#223322",
      metalness: 0.88,
      roughness: 0.24,
    });

    const frontFaceMat = new THREE.MeshStandardMaterial({
      color: "#223322",
      metalness: 0.88,
      roughness: 0.24,
      bumpMap: frontTex.bumpMap,
      bumpScale: 0.018,
      roughnessMap: frontTex.roughnessMap,
    });

    const backFaceMat = new THREE.MeshStandardMaterial({
      color: "#223322",
      metalness: 0.88,
      roughness: 0.24,
      bumpMap: backTex.bumpMap,
      bumpScale: 0.018,
      roughnessMap: backTex.roughnessMap,
    });

    const reliefMat = new THREE.MeshStandardMaterial({
      color: "#EAF68A",
      metalness: 0.96,
      roughness: 0.1,
    });

    return {
      textures: [
        rimTex.bumpMap,
        rimTex.roughnessMap,
        frontTex.bumpMap,
        frontTex.roughnessMap,
        backTex.bumpMap,
        backTex.roughnessMap,
      ],
      geometries: [
        rimGeo,
        coreGeo,
        outerCollarGeo,
        innerCollarGeo,
        legendRingGeo,
        facePlateGeo,
        rupeeGeo,
        monogramGeo,
      ],
      materials: [
        rimMat,
        collarMat,
        coreMat,
        frontFaceMat,
        backFaceMat,
        reliefMat,
      ],
      rimGeo,
      coreGeo,
      outerCollarGeo,
      innerCollarGeo,
      legendRingGeo,
      facePlateGeo,
      rupeeGeo,
      monogramGeo,
      rimMat,
      collarMat,
      coreMat,
      frontFaceMat,
      backFaceMat,
      reliefMat,
    };
  }, []);

  useEffect(() => {
    return () => {
      assets.textures.forEach((t) => t.dispose());
      assets.geometries.forEach((g) => g.dispose());
      assets.materials.forEach((m) => m.dispose());
    };
  }, [assets]);

  useFrame((state, delta) => {
    const group = groupRef.current;
    if (!group) return;

    const clampedDelta = Math.min(delta, 0.05);
    const t = state.clock.getElapsedTime();
    const scroll = scrollStateRef.current;

    // Slow float oscillation
    group.position.y = Math.sin(t * 1.15) * 0.06;

    // Scroll-in scale interpolation
    group.scale.setScalar(
      THREE.MathUtils.lerp(
        group.scale.x,
        scroll.scale,
        1 - Math.exp(-10 * clampedDelta)
      )
    );

    // Spring-damped 180-deg momentum flip on click
    const targetFlip = flipCount * Math.PI;
    const diff = targetFlip - currentFlipRef.current;
    flipVelocityRef.current += diff * 20 * clampedDelta;
    flipVelocityRef.current *= Math.exp(-7.5 * clampedDelta);
    currentFlipRef.current += flipVelocityRef.current * clampedDelta * 10;

    // Clamped subtle idle + pointer sway (±0.18 rad) around front-facing 3/4 angle
    const swayY = THREE.MathUtils.clamp(
      state.pointer.x * 0.14 + Math.sin(t * 0.9) * 0.04,
      -0.18,
      0.18
    );
    const swayX = THREE.MathUtils.clamp(
      -state.pointer.y * 0.14 + Math.cos(t * 0.7) * 0.03,
      -0.18,
      0.18
    );
    const targetRotY =
      BASE_ROTATION_Y + currentFlipRef.current + scroll.rotYOffset + swayY;
    const targetRotX = BASE_ROTATION_X + swayX;

    group.rotation.y = THREE.MathUtils.lerp(
      group.rotation.y,
      targetRotY,
      1 - Math.exp(-8 * clampedDelta)
    );
    group.rotation.x = THREE.MathUtils.lerp(
      group.rotation.x,
      targetRotX,
      1 - Math.exp(-8 * clampedDelta)
    );
    group.rotation.z = BASE_ROTATION_Z;
  });

  return (
    <group
      ref={groupRef}
      rotation={[BASE_ROTATION_X, BASE_ROTATION_Y, BASE_ROTATION_Z]}
    >
      {/* Milled outer rim */}
      <mesh
        geometry={assets.rimGeo}
        material={assets.rimMat}
        rotation={[Math.PI / 2, 0, 0]}
      />
      {/* Solid core */}
      <mesh
        geometry={assets.coreGeo}
        material={assets.coreMat}
        rotation={[Math.PI / 2, 0, 0]}
      />
      {/* Multi-step beveled collars */}
      <mesh
        geometry={assets.outerCollarGeo}
        material={assets.collarMat}
        position={[0, 0, 0.135]}
      />
      <mesh
        geometry={assets.outerCollarGeo}
        material={assets.collarMat}
        position={[0, 0, -0.135]}
      />
      <mesh
        geometry={assets.innerCollarGeo}
        material={assets.collarMat}
        position={[0, 0, 0.148]}
      />
      <mesh
        geometry={assets.innerCollarGeo}
        material={assets.collarMat}
        position={[0, 0, -0.148]}
      />
      <mesh
        geometry={assets.legendRingGeo}
        material={assets.collarMat}
        position={[0, 0, 0.138]}
      />
      <mesh
        geometry={assets.legendRingGeo}
        material={assets.collarMat}
        position={[0, 0, -0.138]}
      />
      {/* Recessed radial-brushed inner faces */}
      <mesh
        geometry={assets.facePlateGeo}
        material={assets.frontFaceMat}
        position={[0, 0, 0.132]}
      />
      <mesh
        geometry={assets.facePlateGeo}
        material={assets.backFaceMat}
        position={[0, 0, -0.132]}
        rotation={[0, Math.PI, 0]}
      />
      {/* Thick extruded 3D ₹ front relief */}
      <mesh
        geometry={assets.rupeeGeo}
        material={assets.reliefMat}
        position={[0, 0, 0.132]}
      />
      {/* Extruded geometric Sikka monogram reverse */}
      <mesh
        geometry={assets.monogramGeo}
        material={assets.reliefMat}
        position={[0, 0, -0.132]}
        rotation={[0, Math.PI, 0]}
      />
    </group>
  );
}

function StaticCoinFallback() {
  return (
    <div className="flex items-center justify-center w-full h-full select-none">
      <svg
        viewBox="0 0 240 240"
        className="w-48 h-48 sm:w-56 sm:h-56 drop-shadow-[0_18px_36px_rgba(24,36,24,0.16)]"
        role="img"
        aria-label="SikkaWealth Direct Demat Rupee Coin"
      >
        <defs>
          <linearGradient id="sikkaGoldRim" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#E9F0DA" />
            <stop offset="50%" stopColor="#BFCBA8" />
            <stop offset="100%" stopColor="#DDE5C6" />
          </linearGradient>
        </defs>
        <circle cx="120" cy="120" r="110" fill="url(#sikkaGoldRim)" />
        <circle cx="120" cy="120" r="98" fill="#223322" />
        <circle
          cx="120"
          cy="120"
          r="82"
          fill="none"
          stroke="#DDE5C6"
          strokeOpacity="0.34"
          strokeWidth="1.2"
        />
        <text
          x="120"
          y="144"
          textAnchor="middle"
          fill="#EAF68A"
          fontSize="84"
          fontWeight="600"
          fontFamily="DM Sans, system-ui, sans-serif"
        >
          ₹
        </text>
      </svg>
    </div>
  );
}

export default function SikkaCoin3D() {
  const containerRef = useRef<HTMLDivElement>(null);
  const scrollStateRef = useRef<ScrollMotionState>({
    rotYOffset: -0.18,
    scale: 0.92,
  });
  const [flipCount, setFlipCount] = useState(0);
  const [useFallback, setUseFallback] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    let hasWebGL = false;
    try {
      const testCanvas = document.createElement("canvas");
      hasWebGL = Boolean(
        testCanvas.getContext("webgl2") || testCanvas.getContext("webgl")
      );
    } catch {
      hasWebGL = false;
    }

    if (reducedMotion || !hasWebGL) {
      setUseFallback(true);
      return;
    }

    registerGsap();

    const ctx = gsap.context(() => {
      const el = containerRef.current;
      if (!el) return;

      gsap.to(scrollStateRef.current, {
        rotYOffset: 0,
        scale: 1,
        ease: "power3.out",
        duration: 1.05,
        scrollTrigger: {
          trigger: el,
          start: "top 85%",
          once: true,
        },
      });
    }, containerRef);

    return () => {
      ctx.revert();
    };
  }, []);

  if (!mounted || useFallback) {
    return (
      <div
        ref={containerRef}
        className="relative w-full h-full flex items-center justify-center"
      >
        <StaticCoinFallback />
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      role="button"
      tabIndex={0}
      aria-label="Interactive 3D Sikka Rupee Coin. Click to flip."
      onClick={() => setFlipCount((prev) => prev + 1)}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setFlipCount((prev) => prev + 1);
        }
      }}
      className="relative w-full h-full cursor-pointer pointer-events-auto focus:outline-none focus-visible:ring-2 focus-visible:ring-[#182418] rounded-2xl"
    >
      <Canvas
        dpr={[1, 2]}
        camera={{ position: [0, 0, 8.6], fov: 32 }}
        gl={{
          antialias: true,
          alpha: true,
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.12,
        }}
      >
        <ambientLight intensity={0.28} />
        <directionalLight position={[3.5, 4.5, 5]} intensity={1.25} />

        <Environment resolution={256}>
          {/* Angled white softbox strip */}
          <Lightformer
            form="rect"
            intensity={4.5}
            position={[0, 5, 2.5]}
            scale={[9, 2.2, 1]}
            rotation={[Math.PI / 2.3, 0, -0.22]}
            color="#FFFFFF"
          />
          {/* Warm lemon-gold rim */}
          <Lightformer
            form="rect"
            intensity={2.4}
            position={[4.8, 0.4, 2]}
            scale={[3.2, 6.5, 1]}
            rotation={[0, -Math.PI / 2, 0]}
            color="#DFF264"
          />
          {/* Cool bottom fill */}
          <Lightformer
            form="rect"
            intensity={1.5}
            position={[-4.5, -3, 2.5]}
            scale={[5, 4, 1]}
            rotation={[0, Math.PI / 3, 0]}
            color="#E4ECE2"
          />
          {/* Front soft key */}
          <Lightformer
            form="circle"
            intensity={0.9}
            position={[0, 0, 6]}
            scale={[4.5, 4.5, 1]}
            color="#FFFFFF"
          />
        </Environment>

        <SculpturalSikkaCoin
          flipCount={flipCount}
          scrollStateRef={scrollStateRef}
        />
      </Canvas>
    </div>
  );
}
