/**
 * Sapt Alpha — Luxury 3D Phone Inertial Physics & Direct Demat Controller
 * Agency-tier physics: Single-frame natural scroll, photorealistic titanium perspective & interactive milestone explorer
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
  let mouseTiltX = 0;
  let mouseTiltY = 0;
  let targetTiltX = 0;
  let targetTiltY = 0;
  let rafId = null;

  function setStep(stepIndex) {
    if (stepIndex < 0 || stepIndex >= MILESTONES.length) return;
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

    requestTick();
  }

  function renderFrame() {
    rafId = null;

    const isMobile = window.innerWidth <= 900;

    // Smooth inertial lerp for desktop gyroscopic mouse parallax
    if (!reduceMotion && !isMobile) {
      mouseTiltX += (targetTiltX - mouseTiltX) * 0.1;
      mouseTiltY += (targetTiltY - mouseTiltY) * 0.1;
    } else {
      mouseTiltX = 0;
      mouseTiltY = 0;
    }

    // Refined photorealistic perspective: stable agency-tier presentation
    const baseRotX = isMobile ? 3 : 5.5;
    const baseRotY = isMobile ? 0 : -4;
    const baseRotZ = isMobile ? 0 : 0.6;

    const rotateX = reduceMotion ? 0 : (baseRotX + mouseTiltX);
    const rotateY = reduceMotion ? 0 : (baseRotY + mouseTiltY);
    const rotateZ = reduceMotion ? 0 : baseRotZ;

    // Apply 3D transform to phone
    phone.style.transform = `perspective(1100px) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) rotateZ(${rotateZ.toFixed(2)}deg)`;

    // Contact shadow
    if (shadow) {
      shadow.style.transform = `translateX(-50%) rotateX(75deg) scale(1.02)`;
      shadow.style.opacity = '0.72';
    }

    // Dynamic specular glare reflection
    if (glare) {
      const glareAngle = 124 + (rotateY * 2.2);
      glare.style.opacity = '0.22';
      glare.style.background = `linear-gradient(${glareAngle.toFixed(1)}deg, rgba(255,255,255,0.24) 0%, rgba(255,255,255,0.03) 26%, transparent 56%)`;
    }

    // Ambient radial aura behind phone
    if (glow) {
      glow.style.opacity = '0.75';
      glow.style.transform = `translate(-50%, -45%) scale(1.0)`;
    }

    // Draw full chart path
    if (chartPath) {
      chartPath.style.strokeDashoffset = '0';
    }

    // Floating dock visibility (clean, stable)
    if (dock) {
      if (window.scrollY > 300) {
        dock.style.opacity = '1';
        dock.style.transform = 'translateX(-50%) translateY(0)';
        dock.style.pointerEvents = 'auto';
      } else {
        dock.style.opacity = '0';
        dock.style.transform = 'translateX(-50%) translateY(30px)';
        dock.style.pointerEvents = 'none';
      }
    }

    // Keep animating if mouse tilt has not settled
    const tiltDiff = Math.abs(targetTiltX - mouseTiltX) + Math.abs(targetTiltY - mouseTiltY);
    if (tiltDiff > 0.04) {
      requestTick();
    }
  }

  function requestTick() {
    if (!rafId) {
      rafId = window.requestAnimationFrame(renderFrame);
    }
  }

  // Bind interactive card hovering and clicking
  cards.forEach((card, idx) => {
    card.addEventListener('mouseenter', () => setStep(idx));
    card.addEventListener('click', () => setStep(idx));
  });

  jmPips.forEach((pip, idx) => {
    pip.addEventListener('click', () => setStep(idx));
  });

  window.addEventListener('scroll', () => {
    // Check dock visibility on scroll
    if (dock) {
      if (window.scrollY > 300) {
        dock.style.opacity = '1';
        dock.style.transform = 'translateX(-50%) translateY(0)';
        dock.style.pointerEvents = 'auto';
      } else {
        dock.style.opacity = '0';
        dock.style.transform = 'translateX(-50%) translateY(30px)';
        dock.style.pointerEvents = 'none';
      }
    }
  }, { passive: true });

  window.addEventListener('resize', requestTick, { passive: true });

  stage.addEventListener('mousemove', function (e) {
    if (window.innerWidth > 900) {
      const rect = stage.getBoundingClientRect();
      const normX = ((e.clientX - rect.left) / rect.width) - 0.5;
      const normY = ((e.clientY - rect.top) / rect.height) - 0.5;
      targetTiltY = normX * 7.0;
      targetTiltX = -normY * 5.0;
      requestTick();
    }
  }, { passive: true });

  stage.addEventListener('mouseleave', function () {
    targetTiltX = 0;
    targetTiltY = 0;
    requestTick();
  });

  // Initialize with step 0 active
  setStep(0);
  requestTick();
})();
