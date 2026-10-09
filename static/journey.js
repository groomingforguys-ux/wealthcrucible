/**
 * Sapt Alpha — Luxury 3D Phone Scroll Physics & Journey Controller
 * Silky 60fps requestAnimationFrame scroll-bound 3D transforms
 * Agency-tier physics: Phone starts facing down, elevates upright, synchronizes live data
 */

(function () {
  'use strict';

  const stage = document.getElementById('journey');
  const phone = document.getElementById('luxury-phone');
  const glare = document.getElementById('phone-glare');
  const glow = document.getElementById('journey-glow');
  const cards = document.querySelectorAll('.story-card');
  const dock = document.getElementById('byld-dock');
  const chartPath = document.getElementById('phone-curve-path');

  // Mobile Narrative elements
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

  if (!stage || !phone) return;

  const MILESTONES = [
    {
      badge: "01 · Sovereign Custody (Zero Pool)",
      title: "Your Demat. Your Shares. Zero Third-Party Pool.",
      desc: "Every single share is credited directly to your personal Zerodha, Dhan, or Angel One demat under your own PAN. We have zero custody risk because we never touch your funds.",
      highlight: "demat"
    },
    {
      badge: "02 · Algorithmic Precision",
      title: "Daily Multi-Factor Drift & Rebalance Watch",
      desc: "Our quantitative engine continuously tracks portfolio weights against our institutional SHIELD & CORE models. Discipline without emotion.",
      highlight: "drift"
    },
    {
      badge: "03 · Section 112A Tax Alpha",
      title: "Annual ₹1.25 Lakh LTCG Exemption Harvest",
      desc: "Every March, our automated FIFO tax-lot harvester resets cost bases on long-term capital gains up to ₹1.25 Lakhs tax-free, capturing +₹15,625 in pure annual tax alpha.",
      highlight: "tax"
    },
    {
      badge: "04 · Fiduciary RIA Standard",
      title: "SEBI Registered Investment Adviser Standard",
      desc: "We are a fee-only fiduciary. Zero commissions, zero broker kickbacks. Every rebalance ticket requires your conscious 1-tap confirmation.",
      highlight: "rebalance"
    }
  ];

  let ticking = false;
  let currentStep = -1;
  let mouseTiltX = 0;
  let mouseTiltY = 0;
  let targetTiltX = 0;
  let targetTiltY = 0;

  function updateScroll() {
    const rect = stage.getBoundingClientRect();
    const stageHeight = stage.offsetHeight;
    const windowHeight = window.innerHeight;
    const isMobile = window.innerWidth <= 900;

    const scrollDistance = -rect.top;
    const maxScroll = stageHeight - windowHeight;

    let progress = 0;
    if (maxScroll > 0) {
      progress = Math.min(1, Math.max(0, scrollDistance / maxScroll));
    }

    // --- 1. 3D PHONE ELEVATION & DEPTH PERSPECTIVE ---
    let translateY;
    let scale;
    let rotateX;
    let rotateY;
    let rotateZ;

    if (progress <= 0.40) {
      // Phase 1: Rising & Elevating from dramatic 3D inclined posture
      const u = progress / 0.40;
      const s = u * u * (3 - 2 * u); // Hermite smoothing

      const startRotX = isMobile ? 32 : 38;  // 3D dramatic facing-down incline
      const startRotY = isMobile ? -5 : -14; // Angled to reveal metallic 3D side chassis
      const startRotZ = isMobile ? 0.8 : 2.0;
      const startTY = isMobile ? 2 : 4;      // vh (gentle offset, strictly never cropped!)
      const startScale = isMobile ? 0.94 : 0.90;

      const targetRotX = isMobile ? 5 : 8.5;
      const targetRotY = isMobile ? -4 : -10.5;
      const targetRotZ = isMobile ? 0.6 : 1.8;

      rotateX = startRotX - (startRotX - targetRotX) * s;
      rotateY = startRotY - (startRotY - targetRotY) * s;
      rotateZ = startRotZ - (startRotZ - targetRotZ) * s;
      translateY = startTY * (1 - s);
      scale = startScale + ((1.0 - startScale) * s);
    } else {
      // Phase 2: Settled with persistent authentic 3D posture + gentle levitation float
      const v = (progress - 0.40) / 0.60;
      const baseRotX = isMobile ? 5 : 8.5;
      const baseRotY = isMobile ? -4 : -10.5;
      const baseRotZ = isMobile ? 0.6 : 1.8;

      rotateX = baseRotX + Math.sin(v * Math.PI * 2) * 1.4;
      rotateY = baseRotY + Math.cos(v * Math.PI * 2) * 1.1;
      rotateZ = baseRotZ;
      translateY = Math.sin(v * Math.PI * 2) * -0.3; // gentle floating levitation
      scale = 1.0;
    }

    // Blend desktop pointer gyroscopic tilt
    if (!isMobile) {
      mouseTiltX += (targetTiltX - mouseTiltX) * 0.15;
      mouseTiltY += (targetTiltY - mouseTiltY) * 0.15;
      rotateX += mouseTiltX;
      rotateY += mouseTiltY;
    }

    phone.style.transform = `translate3d(0, ${translateY.toFixed(2)}vh, 0) scale(${scale.toFixed(3)}) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) rotateZ(${rotateZ.toFixed(2)}deg)`;

    // Floating Ground Shadow synchronization
    const shadow = document.getElementById('phone-shadow');
    if (shadow) {
      const shadowScale = (scale * (1 + (translateY * 0.02))).toFixed(3);
      const shadowOpacity = (0.82 - (translateY * 0.03)).toFixed(2);
      shadow.style.transform = `translateX(-48%) rotateX(75deg) scale(${shadowScale})`;
      shadow.style.opacity = Math.max(0.35, Math.min(0.95, shadowOpacity));
    }

    // Specular Glare reflection shift
    if (glare) {
      const glarePos = Math.min(100, Math.max(0, progress * 100));
      glare.style.opacity = (0.25 + (0.35 * (1 - Math.abs(progress - 0.4)))).toFixed(2);
      glare.style.background = `linear-gradient(${135 + (progress * 30)}deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.02) ${30 + (glarePos * 0.3)}%, transparent 70%)`;
    }

    // --- 2. AMBIENT RADIAL AURA ---
    if (glow) {
      const glowOpacity = 0.35 + (0.65 * progress);
      const glowScale = 0.85 + (0.25 * progress);
      glow.style.opacity = glowOpacity.toFixed(2);
      glow.style.transform = `translate(-50%, -45%) scale(${glowScale.toFixed(2)})`;
    }

    // --- 3. DYNAMIC ALPHA CURVE DRAW ---
    if (chartPath) {
      const totalLen = 320;
      const drawLen = Math.min(totalLen, totalLen * Math.min(1, Math.max(0, (progress - 0.05) * 2.2)));
      chartPath.style.strokeDashoffset = (totalLen - drawLen).toFixed(1);
    }

    // --- 4. STEP SYNCHRONIZATION ---
    // 4 Milestones across progress 0.08 to 1.0
    let stepIndex = 0;
    if (progress < 0.28) {
      stepIndex = 0;
    } else if (progress < 0.52) {
      stepIndex = 1;
    } else if (progress < 0.76) {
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

      // Update Phone Internal Screen Highlights
      if (elDemat) elDemat.classList.toggle('highlight', stepIndex === 0);
      if (elAssetCore) elAssetCore.classList.toggle('highlight', stepIndex === 1);
      if (elAssetShield) elAssetShield.classList.toggle('highlight', stepIndex === 1);
      if (elAssetTax) elAssetTax.classList.toggle('highlight', stepIndex === 2);
      if (elAction) elAction.classList.toggle('highlight', stepIndex === 3);
      if (elCardNW) elCardNW.classList.toggle('highlight', stepIndex >= 1);
    }

    // --- 5. FLOATING DOCK VISIBILITY ---
    // Hide dock during the 3D phone stage so it never blocks or crops the phone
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

    ticking = false;
  }

  function onScroll() {
    if (!ticking) {
      window.requestAnimationFrame(updateScroll);
      ticking = true;
    }
  }

  // Pointer gyroscopic micro-tilt for desktop
  window.addEventListener('mousemove', function (e) {
    if (window.innerWidth > 900) {
      const normX = (e.clientX / window.innerWidth) - 0.5;
      const normY = (e.clientY / window.innerHeight) - 0.5;
      targetTiltY = normX * 11;   // rotateY: -5.5deg to +5.5deg
      targetTiltX = -normY * 9;   // rotateX: -4.5deg to +4.5deg
      if (!ticking) {
        window.requestAnimationFrame(updateScroll);
        ticking = true;
      }
    }
  }, { passive: true });

  // Mobile pip tap support to navigate stage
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

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });

  // Initial calculation
  updateScroll();
})();
