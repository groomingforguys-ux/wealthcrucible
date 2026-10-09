/**
 * Sapt Alpha — Luxury Phone Scroll Physics & Journey Controller
 * Silky 60fps requestAnimationFrame scroll-bound transforms
 */

(function () {
  'use strict';

  const stage = document.getElementById('journey') || document.getElementById('journey-stage');
  const phone = document.getElementById('luxury-phone');
  const glow = document.getElementById('journey-glow');
  const cards = document.querySelectorAll('.story-card');
  const dock = document.getElementById('byld-dock');
  const chartPath = document.getElementById('phone-curve-path');

  if (!stage || !phone) return;

  let ticking = false;

  function updateScroll() {
    const rect = stage.getBoundingClientRect();
    const stageHeight = stage.offsetHeight;
    const windowHeight = window.innerHeight;

    // Calculate normalized progress: 0 when top enters bottom, 1 when bottom leaves top
    // Or more specifically: 0 when stage starts pinning, 1 when stage finishes
    const scrollDistance = -rect.top;
    const maxScroll = stageHeight - windowHeight;

    let progress = 0;
    if (maxScroll > 0) {
      progress = Math.min(1, Math.max(0, scrollDistance / maxScroll));
    }

    // --- 1. PHONE 3D TRANSFORM ---
    // Start at translateY(48vh), scale(0.92), rotateX(10deg)
    // Reach full center at progress = 0.45, then remain centered with subtle elevation
    let translateY;
    let scale;
    let rotateX;

    if (progress <= 0.5) {
      const enterP = progress / 0.5; // 0 to 1
      translateY = 48 * (1 - enterP); // 48vh -> 0vh
      scale = 0.92 + (0.08 * enterP); // 0.92 -> 1.00
      rotateX = 10 * (1 - enterP);   // 10deg -> 0deg
    } else {
      const settleP = (progress - 0.5) / 0.5; // 0 to 1
      translateY = 0;
      scale = 1.00 + (0.02 * Math.sin(settleP * Math.PI)); // Subtle breathe
      rotateX = 0;
    }

    phone.style.transform = `translate3d(0, ${translateY.toFixed(1)}vh, 0) scale(${scale.toFixed(3)}) rotateX(${rotateX.toFixed(1)}deg)`;

    // --- 2. AMBIENT GLOW INTENSITY ---
    if (glow) {
      const glowOpacity = 0.35 + (0.65 * progress);
      const glowScale = 0.9 + (0.2 * progress);
      glow.style.opacity = glowOpacity.toFixed(2);
      glow.style.transform = `translate(-50%, -45%) scale(${glowScale.toFixed(2)})`;
    }

    // --- 3. STORY CARDS ILLUMINATION ---
    // 4 cards activate progressively
    // Card 0: 0.00 - 0.25
    // Card 1: 0.25 - 0.50
    // Card 2: 0.50 - 0.75
    // Card 3: 0.75 - 1.00
    const activeIndex = Math.min(3, Math.floor(progress * 4));
    cards.forEach((card, idx) => {
      if (idx === activeIndex) {
        card.classList.add('is-active');
      } else {
        card.classList.remove('is-active');
      }
    });

    // --- 4. PHONE SVG CHART REVEAL ---
    if (chartPath) {
      const totalLen = 320;
      const drawLen = Math.min(totalLen, totalLen * Math.min(1, progress * 1.6));
      chartPath.style.strokeDashoffset = (totalLen - drawLen).toFixed(1);
    }

    // --- 5. FLOATING DOCK VISIBILITY ---
    if (dock) {
      if (window.scrollY > 250) {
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

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });

  // Initial calculation on load
  updateScroll();
})();
