/**
 * Sapt Alpha — Luxury 3D Phone Scroll Physics & Journey Controller
 * Silky 60fps requestAnimationFrame scroll-bound 3D transforms & inertial mouse parallax
 * Agency-tier physics: Phone elevates with realistic 3D perspective, physical titanium extrusion & specular glare
 */

(function () {
  'use strict';

  const stage = document.getElementById('journey');
  const phone = document.getElementById('luxury-phone');
  const glare = document.getElementById('phone-glare');
  const shadow = document.getElementById('phone-shadow');
  const glow = document.getElementById('journey-glow');
  const cards = document.querySelectorAll('.story-card');
  const dock = document.getElementById('byld-dock');
  const chartPath = document.getElementById('phone-curve-path');

  // Mobile narrative elements
  const jmBadge = document.getElementById('jm-badge');
  const jmTitle = document.getElementById('jm-title');
  const jmDesc = document.getElementById('jm-desc');
  const jmPips = document.querySelectorAll('.jm-pip');

  // Phone internal highlight elements
  const elDemat = document.getElementById('phone-badge-demat');
  const elCardNW = document.getElementById('phone-card-nw');
  const elAssetCore = document.getElementById('phone-asset-core');
  const elAssetShield = document.getElementById('phone-asset-shield');
  const elAssetTax = document.getElementById('phone-asset-tax');
  const elAction = document.getElementById('phone-action-rebalance');
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!stage || !phone) return;

  const MILESTONES = [
    {
      badge: "01 · Sovereign Custody (Zero Pool)",
      title: "Your Demat. Your Shares. Zero Third-Party Pool.",
      desc: "Every single share is credited directly to your personal Zerodha, Dhan, or Angel One demat under your own PAN. We have zero custody risk because we never touch your funds."
    },
    {
      badge: "02 · Algorithmic Precision",
      title: "Daily Multi-Factor Drift & Rebalance Watch",
      desc: "Our quantitative engine continuously tracks portfolio weights against our institutional SHIELD & CORE models. Discipline without emotion."
    },
    {
      badge: "03 · Section 112A Tax Alpha",
      title: "Annual ₹1.25 Lakh LTCG Exemption Harvest",
      desc: "Every March, our automated FIFO tax-lot harvester resets cost bases on long-term capital gains up to ₹1.25 Lakhs tax-free, capturing +₹15,625 in pure annual tax alpha."
    },
    {
      badge: "04 · Fiduciary RIA Standard",
      title: "SEBI Registered Investment Adviser Standard",
      desc: "We are a fee-only fiduciary. Zero commissions, zero broker kickbacks. Every rebalance ticket requires your conscious 1-tap confirmation."
    }
  ];

  let currentStep = -1;
  let targetProgress = 0;
  let currentProgress = 0;
  let mouseTiltX = 0;
  let mouseTiltY = 0;
  let targetTiltX = 0;
  let targetTiltY = 0;
  let rafId = null;

  function calculateScrollProgress() {
    const rect = stage.getBoundingClientRect();
    const stageHeight = stage.offsetHeight;
    const windowHeight = window.innerHeight;
    const scrollDistance = -rect.top;
    const maxScroll = stageHeight - windowHeight;

    if (maxScroll <= 0) return 0;
    return Math.min(1, Math.max(0, scrollDistance / maxScroll));
  }

  function renderFrame() {
    rafId = null;

    const isMobile = window.innerWidth <= 900;
    targetProgress = calculateScrollProgress();

    // Smooth continuous lerp for buttery motion
    if (reduceMotion) {
      currentProgress = targetProgress;
      mouseTiltX = 0;
      mouseTiltY = 0;
    } else {
      currentProgress += (targetProgress - currentProgress) * 0.16;
      if (Math.abs(targetProgress - currentProgress) < 0.0004) {
        currentProgress = targetProgress;
      }

      if (!isMobile) {
        mouseTiltX += (targetTiltX - mouseTiltX) * 0.08;
        mouseTiltY += (targetTiltY - mouseTiltY) * 0.08;
      } else {
        mouseTiltX = 0;
        mouseTiltY = 0;
      }
    }

    const p = currentProgress;

    // --- 1. CONTINUOUS CINEMATIC 3D PERSPECTIVE PHYSICS ---
    let rotateX, rotateY, rotateZ, translateY, scale;

    if (reduceMotion) {
      rotateX = 0;
      rotateY = 0;
      rotateZ = 0;
      translateY = 0;
      scale = 1;
    } else if (p <= 0.38) {
      // Phase 1: Rising from dramatic 3D hero inclination to reveal extruded titanium chassis
      const u = p / 0.38;
      const s = u * u * (3 - 2 * u); // Smooth cubic Hermite

      const startRotX = isMobile ? 22 : 28;
      const startRotY = isMobile ? -8 : -15;
      const startRotZ = isMobile ? 1.0 : 2.2;
      const startTY = isMobile ? 2.5 : 3.5;
      const startScale = isMobile ? 0.94 : 0.92;

      const midRotX = isMobile ? 5 : 7;
      const midRotY = isMobile ? -3 : -7;
      const midRotZ = isMobile ? 0.3 : 0.9;

      rotateX = startRotX - (startRotX - midRotX) * s;
      rotateY = startRotY - (startRotY - midRotY) * s;
      rotateZ = startRotZ - (startRotZ - midRotZ) * s;
      translateY = startTY * (1 - s);
      scale = startScale + (1.0 - startScale) * s;
    } else if (p <= 0.76) {
      // Phase 2: Gentle organic breathing float while client studies drift & tax harvest
      const v = (p - 0.38) / 0.38;
      const baseRotX = isMobile ? 5 : 7;
      const baseRotY = isMobile ? -3 : -7;
      const baseRotZ = isMobile ? 0.3 : 0.9;

      rotateX = baseRotX + Math.sin(v * Math.PI) * 1.0;
      rotateY = baseRotY + Math.cos(v * Math.PI) * 0.7;
      rotateZ = baseRotZ;
      translateY = Math.sin(v * Math.PI) * -0.22;
      scale = 1.0;
    } else {
      // Phase 3: Direct upright focal square-up for 1-Tap Rebalance approval
      const w = (p - 0.76) / 0.24;
      const sw = w * w * (3 - 2 * w);

      const baseRotX = isMobile ? 5 : 7;
      const baseRotY = isMobile ? -3 : -7;
      const baseRotZ = isMobile ? 0.3 : 0.9;

      rotateX = baseRotX * (1 - sw) + (isMobile ? 1 : 2) * sw;
      rotateY = baseRotY * (1 - sw) + (isMobile ? -1 : -2) * sw;
      rotateZ = baseRotZ * (1 - sw);
      translateY = -0.28 * sw;
      scale = 1.0 + (0.015 * sw);
    }

    // Blend desktop gyroscopic mouse parallax
    if (!reduceMotion && !isMobile) {
      rotateX += mouseTiltX;
      rotateY += mouseTiltY;
    }

    // Apply 3D transform to phone
    phone.style.transform = `translate3d(0, ${translateY.toFixed(2)}vh, 0) scale(${scale.toFixed(3)}) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) rotateZ(${rotateZ.toFixed(2)}deg)`;

    // --- 2. GROUND CONTACT SHADOW DYNAMICS ---
    if (shadow) {
      const shadowScale = (scale * (1 + (translateY * 0.018))).toFixed(3);
      const shadowOpacity = (0.76 - (translateY * 0.04)).toFixed(2);
      shadow.style.transform = `translateX(-50%) rotateX(75deg) scale(${shadowScale})`;
      shadow.style.opacity = Math.max(0.35, Math.min(0.88, shadowOpacity));
    }

    // --- 3. DYNAMIC SPECULAR GLARE REFLECTION ---
    if (glare) {
      const glareAngle = 122 + (rotateY * 1.9);
      const glareOpacity = (0.16 + (Math.abs(rotateY) * 0.012)).toFixed(2);
      glare.style.opacity = Math.max(0.12, Math.min(0.38, glareOpacity));
      glare.style.background = `linear-gradient(${glareAngle.toFixed(1)}deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.03) 26%, transparent 56%)`;
    }

    // --- 4. AMBIENT RADIAL AURA ---
    if (glow) {
      const glowOpacity = 0.35 + (0.65 * p);
      const glowScale = 0.88 + (0.22 * p);
      glow.style.opacity = glowOpacity.toFixed(2);
      glow.style.transform = `translate(-50%, -45%) scale(${glowScale.toFixed(2)})`;
    }

    // --- 5. DYNAMIC ALPHA TRAJECTORY DRAW ---
    if (chartPath) {
      const totalLen = 320;
      const drawProgress = Math.min(1, Math.max(0, (p - 0.08) * 2.3));
      chartPath.style.strokeDashoffset = (totalLen * (1 - drawProgress)).toFixed(1);
    }

    // --- 6. STEP SYNCHRONIZATION ---
    let stepIndex = 0;
    if (p < 0.28) {
      stepIndex = 0;
    } else if (p < 0.52) {
      stepIndex = 1;
    } else if (p < 0.76) {
      stepIndex = 2;
    } else {
      stepIndex = 3;
    }

    if (stepIndex !== currentStep) {
      currentStep = stepIndex;
      const ms = MILESTONES[stepIndex];

      // Update Desktop Flanking Cards
      cards.forEach((card, idx) => {
        card.classList.toggle('is-active', idx === stepIndex);
      });

      // Update Mobile Narrative Pill
      if (jmBadge && ms) jmBadge.textContent = ms.badge;
      if (jmTitle && ms) jmTitle.textContent = ms.title;
      if (jmDesc && ms) jmDesc.textContent = ms.desc;

      jmPips.forEach((pip, idx) => {
        pip.classList.toggle('active', idx === stepIndex);
      });

      // Update Phone Internal Screen Highlights smoothly
      if (elDemat) elDemat.classList.toggle('highlight', stepIndex === 0);
      if (elCardNW) elCardNW.classList.toggle('highlight', stepIndex >= 1);
      if (elAssetCore) elAssetCore.classList.toggle('highlight', stepIndex === 1);
      if (elAssetShield) elAssetShield.classList.toggle('highlight', stepIndex === 1);
      if (elAssetTax) elAssetTax.classList.toggle('highlight', stepIndex === 2);
      if (elAction) elAction.classList.toggle('highlight', stepIndex === 3);
    }

    // --- 7. FLOATING DOCK VISIBILITY ---
    const rect = stage.getBoundingClientRect();
    const inJourney = (rect.top <= (window.innerHeight * 0.85) && rect.bottom >= 120);
    if (dock) {
      if (window.scrollY > 260 && !inJourney) {
        dock.style.opacity = '1';
        dock.style.transform = 'translateX(-50%) translateY(0)';
        dock.style.pointerEvents = 'auto';
      } else {
        dock.style.opacity = '0';
        dock.style.transform = 'translateX(-50%) translateY(30px)';
        dock.style.pointerEvents = 'none';
      }
    }

    // Keep animating if not settled
    const progressDiff = Math.abs(targetProgress - currentProgress);
    const tiltDiff = Math.abs(targetTiltX - mouseTiltX) + Math.abs(targetTiltY - mouseTiltY);
    if (progressDiff > 0.0004 || tiltDiff > 0.04) {
      requestTick();
    }
  }

  function requestTick() {
    if (!rafId) {
      rafId = window.requestAnimationFrame(renderFrame);
    }
  }

  function onScrollOrResize() {
    requestTick();
  }

  window.addEventListener('scroll', onScrollOrResize, { passive: true });
  window.addEventListener('resize', onScrollOrResize, { passive: true });

  window.addEventListener('mousemove', function (e) {
    if (window.innerWidth > 900) {
      const normX = (e.clientX / window.innerWidth) - 0.5;
      const normY = (e.clientY / window.innerHeight) - 0.5;
      targetTiltY = normX * 6.5;
      targetTiltX = -normY * 4.5;
      requestTick();
    }
  }, { passive: true });

  window.addEventListener('mouseleave', function () {
    targetTiltX = 0;
    targetTiltY = 0;
    requestTick();
  });

  jmPips.forEach((pip, idx) => {
    pip.addEventListener('click', function () {
      const stageHeight = stage.offsetHeight;
      const windowHeight = window.innerHeight;
      const maxScroll = stageHeight - windowHeight;
      const targetP = [0.15, 0.40, 0.65, 0.90][idx];
      const targetY = stage.offsetTop + (targetP * maxScroll);
      window.scrollTo({ top: targetY, behavior: 'smooth' });
    });
  });

  requestTick();
})();
