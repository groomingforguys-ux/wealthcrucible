/**
 * Sapt Alpha — Luxury 3D Phone Inertial Physics & Direct Demat Controller
 * Agency-tier scroll synchronization, photorealistic titanium perspective & interactive milestone explorer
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
  const phoneAppTrack = document.getElementById('phone-app-track');

  // Mobile narrative elements
  const jmBadge = document.getElementById('jm-badge');
  const jmTitle = document.getElementById('jm-title');
  const jmDesc = document.getElementById('jm-desc');
  const jmPips = document.querySelectorAll('.jm-pip');
  const btnPrev = document.getElementById('jm-btn-prev');
  const btnNext = document.getElementById('jm-btn-next');

  // Phone internal highlight elements
  const elDemat = document.getElementById('phone-badge-demat');
  const elCardNW = document.getElementById('phone-card-nw');
  const elAllocStrip = document.querySelector('.phone-alloc-strip');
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
      desc: "Every share is credited directly to your personal Zerodha, Dhan, or Angel One Demat under your PAN. Zero custody risk."
    },
    {
      badge: "02 · Algorithmic Precision",
      title: "Daily Multi-Factor Drift & Rebalance Watch",
      desc: "Our quantitative engine tracks portfolio weights against institutional SHIELD & CORE models with strict calendar discipline."
    },
    {
      badge: "03 · Section 112A Tax Alpha",
      title: "Annual ₹1.25 Lakh LTCG Exemption Harvest",
      desc: "Every March, automated FIFO lot harvesting captures up to ₹15,625 in pure annual tax alpha back into your pocket."
    },
    {
      badge: "04 · Fiduciary RIA Standard",
      title: "SEBI Registered Investment Adviser Standard",
      desc: "Fee-only fiduciary standard. Zero distributor kickbacks, zero discretionary trades. Every ticket requires your 1-tap consent."
    }
  ];

  const STEP_GLIDES = [0, 95, 185, 275];

  let currentStep = -1;
  let mouseTiltX = 0;
  let mouseTiltY = 0;
  let targetTiltX = 0;
  let targetTiltY = 0;
  let scrollProgress = 0;
  let currentGlide = 0;
  let targetGlide = 0;
  let rafId = null;
  let userInteractedTimeout = null;
  let autoCycleTimer = null;

  function setStep(stepIndex, userInitiated = false) {
    if (stepIndex < 0 || stepIndex >= MILESTONES.length) return;
    if (stepIndex === currentStep && !userInitiated) return;
    currentStep = stepIndex;
    targetGlide = STEP_GLIDES[stepIndex] || 0;
    const ms = MILESTONES[stepIndex];

    // Update Desktop Flanking Story Cards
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
    if (elCardNW) elCardNW.classList.toggle('highlight', stepIndex === 0 || stepIndex === 1);
    if (elAllocStrip) elAllocStrip.classList.toggle('highlight', stepIndex === 1);
    if (elAssetCore) elAssetCore.classList.toggle('highlight', stepIndex === 1);
    if (elAssetShield) elAssetShield.classList.toggle('highlight', stepIndex === 1);
    if (elAssetTax) elAssetTax.classList.toggle('highlight', stepIndex === 2);
    if (elAction) elAction.classList.toggle('highlight', stepIndex === 3);

    requestTick();
  }

  function goToStep(stepIndex, shouldScroll = true) {
    if (userInteractedTimeout) clearTimeout(userInteractedTimeout);
    userInteractedTimeout = setTimeout(() => {
      userInteractedTimeout = null;
    }, 1800);

    setStep(stepIndex, true);
    targetGlide = STEP_GLIDES[stepIndex] || 0;

    if (shouldScroll && stage) {
      const stageRect = stage.getBoundingClientRect();
      const stageHeight = stage.offsetHeight;
      const windowHeight = window.innerHeight;
      const maxScroll = Math.max(1, stageHeight - windowHeight);
      const stepP = [0.10, 0.36, 0.64, 0.90][stepIndex];
      const targetY = window.scrollY + stageRect.top + (stepP * maxScroll);
      window.scrollTo({ top: targetY, behavior: 'smooth' });
    }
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

    // Dynamic 3D choreography driven by scroll progress
    let scrollRotX, scrollRotY, scrollRotZ, scrollScale;
    if (isMobile) {
      scrollRotX = 2.5 - (scrollProgress * 2.0);
      scrollRotY = Math.sin(scrollProgress * Math.PI) * 1.8;
      scrollRotZ = 0;
      scrollScale = 1.0;
    } else {
      // Desktop: Majestic 3D titanium perspective responding dynamically to scroll
      scrollRotX = 4.8 - (scrollProgress * 3.2); // 4.8deg down to 1.6deg
      scrollRotY = -4.5 + (Math.sin(scrollProgress * Math.PI * 1.25) * 6.8) - (scrollProgress > 0.8 ? (scrollProgress - 0.8) * 4.5 : 0);
      scrollRotZ = 0.5 - (scrollProgress * 0.7);
      scrollScale = 0.985 + (scrollProgress * 0.04);
    }

    const rotateX = reduceMotion ? 0 : (scrollRotX + mouseTiltX);
    const rotateY = reduceMotion ? 0 : (scrollRotY + mouseTiltY);
    const rotateZ = reduceMotion ? 0 : (scrollRotZ + (mouseTiltY * -0.05));
    const scale = reduceMotion ? 1 : scrollScale;

    // Apply 3D transform to phone
    phone.style.transform = `perspective(1100px) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) rotateZ(${rotateZ.toFixed(2)}deg) scale(${scale.toFixed(3)})`;

    // Dynamic Contact shadow plane
    if (shadow) {
      const shadowOffsetX = (rotateY * 2.2).toFixed(1);
      const shadowScale = (1.0 + scrollProgress * 0.05).toFixed(3);
      shadow.style.transform = `translateX(calc(-50% + ${shadowOffsetX}px)) rotateX(75deg) scale(${shadowScale})`;
      shadow.style.opacity = (0.70 + scrollProgress * 0.08).toFixed(2);
    }

    // Dynamic specular glare reflection
    if (glare) {
      const glareAngle = 118 + (rotateY * 2.6) + (scrollProgress * 28);
      const glareOpacity = 0.18 + Math.abs(rotateY) * 0.02;
      glare.style.opacity = glareOpacity.toFixed(2);
      glare.style.background = `linear-gradient(${glareAngle.toFixed(1)}deg, rgba(255,255,255,0.28) 0%, rgba(255,255,255,0.04) 28%, transparent 58%)`;
    }

    // Ambient radial aura behind phone
    if (glow) {
      const glowScale = (1.0 + (scrollProgress * 0.12)).toFixed(2);
      glow.style.transform = `translate(-50%, -45%) scale(${glowScale})`;
    }

    // Smooth internal screen glide lerp (GPU translate3d)
    if (phoneAppTrack) {
      currentGlide += (targetGlide - currentGlide) * 0.14;
      phoneAppTrack.style.transform = `translate3d(0, -${currentGlide.toFixed(2)}px, 0)`;
    }

    // Chart curve draw progress synced with scroll
    if (chartPath) {
      const totalLen = 320;
      const drawProgress = Math.min(1, Math.max(0.12, scrollProgress * 1.5));
      chartPath.style.strokeDashoffset = (totalLen * (1 - drawProgress)).toFixed(1);
    }

    // Keep animating if mouse tilt or phone glide has not fully settled
    const tiltDiff = Math.abs(targetTiltX - mouseTiltX) + Math.abs(targetTiltY - mouseTiltY);
    const glideDiff = Math.abs(targetGlide - currentGlide);
    if (tiltDiff > 0.04 || glideDiff > 0.4) {
      requestTick();
    }
  }

  function requestTick() {
    if (!rafId) {
      rafId = window.requestAnimationFrame(renderFrame);
    }
  }

  function handleScroll() {
    if (!stage) return;
    const rect = stage.getBoundingClientRect();
    const stageHeight = stage.offsetHeight;
    const windowHeight = window.innerHeight;

    // Viewport check
    const isMobile = window.innerWidth <= 900;
    const inJourney = isMobile 
      ? (rect.top < (windowHeight + 40) && rect.bottom > 20)
      : (rect.top <= (windowHeight * 0.85) && rect.bottom >= (windowHeight * 0.15));

    // Floating dock visibility
    if (dock) {
      if (inJourney || window.scrollY < 260) {
        dock.style.opacity = '0';
        dock.style.pointerEvents = 'none';
        dock.style.transform = 'translateX(-50%) translateY(32px)';
      } else {
        dock.style.opacity = '1';
        dock.style.pointerEvents = 'auto';
        dock.style.transform = 'translateX(-50%) translateY(0)';
      }
    }

    // Normalized progress 0.0 -> 1.0 through the 250vh runway
    const maxScroll = Math.max(1, stageHeight - windowHeight);
    const scrolled = -rect.top;
    const p = Math.max(0, Math.min(1, scrolled / maxScroll));
    scrollProgress = p;

    // Calculate milestone step from scroll
    if (inJourney) {
      let stepIndex = 0;
      if (p < 0.22) {
        stepIndex = 0;
      } else if (p < 0.48) {
        stepIndex = 1;
      } else if (p < 0.74) {
        stepIndex = 2;
      } else {
        stepIndex = 3;
      }

      if (!userInteractedTimeout) {
        setStep(stepIndex);
      }
    }

    // Continuous internal phone glide mapping
    if (!userInteractedTimeout) {
      if (p < 0.15) {
        targetGlide = 0;
      } else if (p < 0.45) {
        const t = (p - 0.15) / 0.30;
        targetGlide = t * 95;
      } else if (p < 0.75) {
        const t = (p - 0.45) / 0.30;
        targetGlide = 95 + t * (185 - 95);
      } else {
        const t = Math.min(1, (p - 0.75) / 0.25);
        targetGlide = 185 + t * (275 - 185);
      }
    }

    requestTick();
  }

  // Bind interactive story cards
  cards.forEach((card, idx) => {
    card.addEventListener('mouseenter', () => setStep(idx));
    card.addEventListener('click', () => goToStep(idx));
  });

  jmPips.forEach((pip, idx) => {
    pip.addEventListener('click', () => goToStep(idx));
  });

  if (btnPrev) {
    btnPrev.addEventListener('click', () => {
      const prev = (currentStep - 1 + MILESTONES.length) % MILESTONES.length;
      goToStep(prev, false);
    });
  }

  if (btnNext) {
    btnNext.addEventListener('click', () => {
      const next = (currentStep + 1) % MILESTONES.length;
      goToStep(next, false);
    });
  }

  window.addEventListener('scroll', handleScroll, { passive: true });
  window.addEventListener('resize', () => {
    handleScroll();
    requestTick();
  }, { passive: true });

  stage.addEventListener('mousemove', function (e) {
    if (window.innerWidth > 900) {
      const rect = stage.getBoundingClientRect();
      const normX = ((e.clientX - rect.left) / rect.width) - 0.5;
      const normY = ((e.clientY - rect.top) / rect.height) - 0.5;
      targetTiltY = normX * 5.5;
      targetTiltX = -normY * 4.0;
      requestTick();
    }
  }, { passive: true });

  stage.addEventListener('mouseleave', function () {
    targetTiltX = 0;
    targetTiltY = 0;
    requestTick();
  });

  // Mobile idle auto-cycle fallback
  function startAutoCycle() {
    if (autoCycleTimer) clearInterval(autoCycleTimer);
    autoCycleTimer = setInterval(() => {
      if (window.innerWidth <= 900 && !userInteractedTimeout) {
        const rect = stage.getBoundingClientRect();
        const inJourney = (rect.top <= (window.innerHeight * 0.7) && rect.bottom >= (window.innerHeight * 0.3));
        if (inJourney) {
          const next = (currentStep + 1) % MILESTONES.length;
          setStep(next);
        }
      }
    }, 4500);
  }
  startAutoCycle();

  // Initialize
  setStep(0);
  handleScroll();
  requestTick();
})();
