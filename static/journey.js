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
  const cards = document.querySelectorAll('.journey-story-left .story-card');
  const dock = document.getElementById('byld-dock');
  const chartPath = document.getElementById('phone-curve-path');
  const phoneTabsTrack = document.getElementById('phone-tabs-track');
  const ptabTabs = document.querySelectorAll('.ptab-tab');

  // Mobile narrative elements
  const jmBadge = document.getElementById('jm-badge');
  const jmTitle = document.getElementById('jm-title');
  const jmDesc = document.getElementById('jm-desc');
  const jmPips = document.querySelectorAll('.jm-pip');
  const btnPrev = document.getElementById('jm-btn-prev');
  const btnNext = document.getElementById('jm-btn-next');

  // Right-hand contextual detail card elements
  const jdTag = document.getElementById('jd-tag');
  const jdTitle = document.getElementById('jd-title');
  const jdDesc = document.getElementById('jd-desc');
  const jdList = document.getElementById('jd-list');
  const jdCta = document.getElementById('jd-cta');

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!stage || !phone) return;

  const MILESTONES = [
    {
      badge: "01 · Sign In & Verify",
      title: "Phone, PAN & Demat Connect",
      desc: "Sign in with your mobile number, verify your PAN, and link Zerodha, Dhan, or Angel One in seconds.",
      detailTag: "Step 01 · Instant Onboarding",
      detailTitle: "Verify once. Your Demat stays yours.",
      detailDesc: "Log in with your +91 mobile number and PAN. Link Zerodha, Dhan, or Angel One via official broker OAuth—we never hold your funds or pool your shares.",
      bullets: [
        "Mobile OTP + PAN KYC in under 60 seconds",
        "Direct CDSL custody under your own PAN",
        "Works with Zerodha, Dhan & Angel One"
      ],
      ctaLabel: "Try Onboarding Live →"
    },
    {
      badge: "02 · Curated Baskets",
      title: "Choose from 3 SEBI RA Baskets",
      desc: "Start with Sikka SHIELD, CORE, or EDGE—each backed by transparent backtests and risk guardrails.",
      detailTag: "Step 02 · 3 Model Baskets",
      detailTitle: "Three disciplined strategies. Zero guesswork.",
      detailDesc: "Compare Sikka SHIELD (Capital Preservation), Sikka CORE (Institutional Compounders), and Sikka EDGE (Asymmetric Alpha) right inside the app.",
      bullets: [
        "Sikka SHIELD · 11.2% CAGR · Low Volatility",
        "Sikka CORE · 18.4% CAGR · Quality Compounders",
        "Sikka EDGE · 24.6% CAGR · High-Growth Leaders"
      ],
      ctaLabel: "Explore All 3 Baskets →"
    },
    {
      badge: "03 · Personalised Maker",
      title: "Built Around Your Risk Appetite",
      desc: "Our portfolio maker blends your existing stocks with your risk profile to size every position for you.",
      detailTag: "Step 03 · Personalised Portfolio Maker",
      detailTitle: "Tailored to your holdings & risk appetite.",
      detailDesc: "Don't sell everything to start over. Our engine inspects your existing Demat holdings, respects your risk appetite, and sizes every stock weight for you.",
      bullets: [
        "Conservative, Balanced, or Growth risk profiles",
        "Blends seamlessly with stocks you already own",
        "Tax-aware sizing & sector concentration caps"
      ],
      ctaLabel: "Build My Portfolio →"
    },
    {
      badge: "04 · Execute & Rebalance",
      title: "1-Click Demat & Auto-Rebalance",
      desc: "Authorize your order basket in 1 click. As markets or your goals shift, we rebalance with your consent.",
      detailTag: "Step 04 · 1-Click Execute & Rebalance",
      detailTitle: "One-click execution. Continuous rebalancing.",
      detailDesc: "Review your exact buy/trim order ticket and authorize in one click inside your Demat. Daily drift monitoring keeps your portfolio aligned as markets move.",
      bullets: [
        "1-tap client authorization — zero discretionary trades",
        "Automatic drift checks & risk-aligned rebalancing",
        "Sec 112A LTCG tax-harvesting built in"
      ],
      ctaLabel: "Launch Portfolio Architect →"
    }
  ];

  let currentStep = -1;
  let mouseTiltX = 0;
  let mouseTiltY = 0;
  let targetTiltX = 0;
  let targetTiltY = 0;
  let scrollProgress = 0;
  let rafId = null;
  let userInteractedTimeout = null;
  let autoCycleTimer = null;

  function setStep(stepIndex, userInitiated = false) {
    if (stepIndex < 0 || stepIndex >= MILESTONES.length) return;
    if (stepIndex === currentStep && !userInitiated) return;
    currentStep = stepIndex;
    const ms = MILESTONES[stepIndex];

    // Slide phone track smoothly to active tab with native GPU acceleration
    if (phoneTabsTrack) {
      phoneTabsTrack.style.transform = `translate3d(-${stepIndex * 25}%, 0, 0)`;
    }

    // Update Desktop Flanking Story Cards
    cards.forEach((card, idx) => {
      card.classList.toggle('is-active', idx === stepIndex);
    });

    // Update Right Contextual Detail Card
    if (ms) {
      if (jdTag) jdTag.textContent = ms.detailTag;
      if (jdTitle) jdTitle.textContent = ms.detailTitle;
      if (jdDesc) jdDesc.textContent = ms.detailDesc;
      if (jdCta) jdCta.textContent = ms.ctaLabel;
      if (jdList && Array.isArray(ms.bullets)) {
        jdList.innerHTML = ms.bullets
          .map(b => `<div class="jd-list-item"><span>✓</span><span>${b}</span></div>`)
          .join('');
      }
    }

    // Update Mobile Narrative Pill
    if (jmBadge && ms) jmBadge.textContent = ms.badge;
    if (jmTitle && ms) jmTitle.textContent = ms.title;
    if (jmDesc && ms) jmDesc.textContent = ms.desc;

    jmPips.forEach((pip, idx) => {
      pip.classList.toggle('active', idx === stepIndex);
    });

    // Synchronize Active Phone Bottom Navigation Tab
    ptabTabs.forEach((tab, idx) => {
      const isActive = idx === stepIndex;
      tab.classList.toggle('active', isActive);
      tab.setAttribute('aria-selected', isActive ? 'true' : 'false');
    });

    requestTick();
  }

  function goToStep(stepIndex, shouldScroll = true) {
    if (userInteractedTimeout) clearTimeout(userInteractedTimeout);
    userInteractedTimeout = setTimeout(() => {
      userInteractedTimeout = null;
    }, 1400);

    setStep(stepIndex, true);

    if (shouldScroll && stage) {
      const stageRect = stage.getBoundingClientRect();
      const stageHeight = stage.offsetHeight;
      const windowHeight = window.innerHeight;
      const maxScroll = Math.max(1, stageHeight - windowHeight);
      const stepP = [0.12, 0.38, 0.62, 0.88][stepIndex];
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

    // Chart curve draw progress synced with scroll
    if (chartPath) {
      const totalLen = 320;
      const drawProgress = Math.min(1, Math.max(0.12, scrollProgress * 1.5));
      chartPath.style.strokeDashoffset = (totalLen * (1 - drawProgress)).toFixed(1);
    }

    // Keep animating if mouse tilt has not fully settled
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

    // Calculate milestone step from scroll (4 distinct quarters)
    if (inJourney) {
      let stepIndex = 0;
      if (p < 0.25) {
        stepIndex = 0; // Tab 0: Portfolio
      } else if (p < 0.50) {
        stepIndex = 1; // Tab 1: Sleeves
      } else if (p < 0.75) {
        stepIndex = 2; // Tab 2: Rebalance
      } else {
        stepIndex = 3; // Tab 3: Advisory
      }

      if (!userInteractedTimeout) {
        setStep(stepIndex);
      }
    }

    requestTick();
  }

  // Forward wheel scrolling on the phone frame directly to page scroll
  phone.addEventListener('wheel', function (e) {
    window.scrollBy({ top: e.deltaY, behavior: 'auto' });
    e.preventDefault();
  }, { passive: false });

  // Touch swipe support for mobile phone exploration
  let touchStartX = 0;
  let touchStartY = 0;
  phone.addEventListener('touchstart', function (e) {
    if (e.touches.length > 0) {
      touchStartX = e.touches[0].clientX;
      touchStartY = e.touches[0].clientY;
    }
  }, { passive: true });

  phone.addEventListener('touchend', function (e) {
    if (e.changedTouches.length > 0) {
      const diffX = e.changedTouches[0].clientX - touchStartX;
      const diffY = e.changedTouches[0].clientY - touchStartY;
      if (Math.abs(diffX) > 40 && Math.abs(diffX) > Math.abs(diffY)) {
        if (diffX < 0) {
          // Swipe left -> advance to next tab
          const next = Math.min(MILESTONES.length - 1, currentStep + 1);
          goToStep(next, true);
        } else {
          // Swipe right -> return to previous tab
          const prev = Math.max(0, currentStep - 1);
          goToStep(prev, true);
        }
      }
    }
  }, { passive: true });

  // Bind phone bottom navigation tabs
  ptabTabs.forEach((tab, idx) => {
    tab.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      goToStep(idx, true);
    });
  });

  // Bind interactive story cards
  cards.forEach((card, idx) => {
    card.addEventListener('mouseenter', () => setStep(idx));
    card.addEventListener('click', () => goToStep(idx));
  });

  // Bind inside-phone step progression buttons
  document.querySelectorAll('.pflow-next-btn[data-next-step]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      const nextStep = parseInt(btn.getAttribute('data-next-step'), 10);
      if (!Number.isNaN(nextStep)) goToStep(nextStep, true);
    });
  });

  // Interactive broker pills in Pane 0
  document.querySelectorAll('.pflow-brokers .pflow-broker').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      document.querySelectorAll('.pflow-brokers .pflow-broker').forEach(b => {
        b.classList.remove('active');
        const sm = b.querySelector('small');
        if (sm) sm.textContent = 'Link';
      });
      btn.classList.add('active');
      const sm = btn.querySelector('small');
      if (sm) sm.textContent = 'Connected';
    });
  });

  // Interactive basket selector in Pane 1
  const basketNames = { shield: 'Sikka SHIELD', core: 'Sikka CORE', edge: 'Sikka EDGE' };
  document.querySelectorAll('#pflow-basket-list .pflow-basket-opt').forEach(opt => {
    opt.addEventListener('click', (e) => {
      e.stopPropagation();
      document.querySelectorAll('#pflow-basket-list .pflow-basket-opt').forEach(o => o.classList.remove('selected'));
      opt.classList.add('selected');
      const key = opt.getAttribute('data-basket-opt');
      const nextBtnSpan = document.querySelector('#phone-pane-baskets .pflow-next-btn span:first-child');
      if (nextBtnSpan && basketNames[key]) {
        nextBtnSpan.textContent = `Personalise ${basketNames[key]}`;
      }
    });
  });

  // Interactive risk appetite selector in Pane 2
  const riskMixes = {
    conservative: [44, 16, 40],
    balanced: [62, 24, 14],
    growth: [52, 40, 8]
  };
  document.querySelectorAll('#pflow-risk-group .pflow-risk-pill').forEach(pill => {
    pill.addEventListener('click', (e) => {
      e.stopPropagation();
      document.querySelectorAll('#pflow-risk-group .pflow-risk-pill').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      const risk = pill.getAttribute('data-risk');
      const mix = riskMixes[risk];
      const rows = document.querySelectorAll('#pflow-maker-bars .pmb-row');
      if (mix && rows.length === 3) {
        rows.forEach((row, i) => {
          const fill = row.querySelector('.pmb-fill');
          const val = row.querySelector('b');
          if (fill) fill.style.width = `${mix[i]}%`;
          if (val) val.textContent = `${mix[i]}%`;
        });
      }
    });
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
