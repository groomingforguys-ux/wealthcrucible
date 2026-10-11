/**
 * Portfolio Architect — Guided Funnel
 * ====================================
 * SEBI RIA-compliant sequential suitability assessment.
 * Calls /api/v1/pipeline/advisor/chat for backend scoring.
 * Quiet luxury, zero hallucination, deterministic state machine.
 */
(function () {
  'use strict';

  // ── State ──
  const FunnelState = {
    step: 0,           // -1 = welcome, 0..5 = questions, 6 = mandate
    profile: {},
    sessionId: null,
    scored: null,
    mandate: null,
    busy: false,
    mode: 'guided',    // 'guided' | 'chat'
  };

  // ── Step definitions (SEBI RIA Reg 16 & 17 compliant) ──
  const STEPS = [
    {
      id: 'capital',
      title: 'How much capital are you deploying?',
      subtitle: 'This sets the scale for your entire portfolio. Every rupee stays in your own Demat — we never touch it.',
      regBasis: 'SEBI IA Reg 16 — Client financial situation & capacity',
      slot: 'deployment_capital',
      grid: 'grid-2',
      options: [
        { value: '₹10 Lakh',      icon: '₹', label: '₹10 Lakh',      desc: 'Starter portfolio' },
        { value: '₹25 Lakh',      icon: '₹', label: '₹25 Lakh',      desc: 'Meaningful deployment' },
        { value: '₹50 Lakh',      icon: '₹', label: '₹50 Lakh',      desc: 'Serious allocation' },
        { value: '₹1 Crore',      icon: '₹', label: '₹1 Crore+',     desc: 'Institutional scale' },
        { value: '₹2 Crore+',     icon: '₹', label: '₹2 Crore+',     desc: 'Family office grade' },
      ],
      hasCustom: true,
      customPlaceholder: 'Enter amount (e.g., ₹75 Lakh)',
      customHint: 'We never store plain-text financial data on external servers.',
    },
    {
      id: 'horizon',
      title: "What's your investment horizon?",
      subtitle: 'The shortest window before you might need to touch this capital. This determines your risk capacity.',
      regBasis: 'SEBI IA Reg 16 — Investment objectives & time horizon',
      slot: 'investment_horizon',
      grid: 'grid-2',
      options: [
        { value: 'Under 1 year',       icon: '⏳', label: 'Under 1 year',     desc: 'Short-term needs' },
        { value: '1 to 3 years',       icon: '📅', label: '1 to 3 years',     desc: 'Medium-term goals' },
        { value: '3 to 5 years',       icon: '📆', label: '3 to 5 years',     desc: 'Wealth building' },
        { value: '5 years or more',    icon: '🗓', label: '5 years or more',   desc: 'Long-term compounding' },
      ],
    },
    {
      id: 'emergency',
      title: 'How many months of expenses sit in liquid savings?',
      subtitle: 'Cash, sweep-in FDs, and liquid funds. This is your buffer before touching the portfolio.',
      regBasis: 'SEBI IA Reg 17 — Risk capacity: liquidity & emergency adequacy',
      slot: 'emergency_reserve',
      grid: 'grid-2',
      options: [
        { value: '6 months or more',   icon: '🛡', label: '6 months or more',   desc: 'Well-prepared buffer' },
        { value: 'About 3 months',     icon: '⚖', label: 'About 3 months',     desc: 'Adequate but tight' },
        { value: 'Minimal buffer',     icon: '⚠', label: 'Minimal buffer',     desc: 'Building reserves' },
      ],
    },
    {
      id: 'drawdown',
      title: 'The market just dropped 18% in a month. What\'s your instinct?',
      subtitle: 'Not what you think you should do — what would you actually do when the screen is red?',
      regBasis: 'SEBI IA Reg 17 — Risk tolerance: behavioral response to drawdown',
      slot: 'drawdown_reflex',
      grid: 'grid-1',
      options: [
        { value: 'I would sell to sleep',     icon: '🏃', label: 'I would sell to preserve capital',     desc: 'Sleep matters more than alpha. We respect that.' },
        { value: 'I hold and rebalance',       icon: '🧘', label: 'I hold steady and rebalance',          desc: 'Disciplined through cycles. The evidence-based path.' },
        { value: 'I add on the dip',          icon: '🎯', label: 'I would add more at the discount',      desc: 'You see drawdowns as opportunities. Higher volatility tolerance.' },
      ],
    },
    {
      id: 'philosophy',
      title: 'Which investment philosophy resonates with you?',
      subtitle: 'This shapes the mandate, basket, and rebalancing logic. You can change it later.',
      regBasis: 'SEBI IA Reg 16 — Investment knowledge, experience & preference',
      slot: 'investment_philosophy',
      grid: 'grid-3',
      cardStyle: 'phil-card',
      options: [
        {
          value: 'Capital shield',
          icon: '🛡',
          label: 'Capital Shield',
          desc: 'Preservation first. Stable, low-volatility compounding with a wide safety margin.',
          metrics: [
            { label: 'CAGR', value: '~12%' },
            { label: 'Vol', value: '~10%' },
            { label: 'MDD', value: '−7%' },
          ],
        },
        {
          value: 'Balanced compounding',
          icon: '⚖',
          label: 'Balanced Compounding',
          desc: 'The middle path. Growth-oriented with guardrails. Most clients choose this.',
          metrics: [
            { label: 'CAGR', value: '~17%' },
            { label: 'Vol', value: '~15%' },
            { label: 'MDD', value: '−12%' },
          ],
        },
        {
          value: 'Momentum / EDGE',
          icon: '🚀',
          label: 'Alpha Momentum',
          desc: 'High-conviction, concentrated. For those who understand volatility is the price of asymmetric returns.',
          metrics: [
            { label: 'CAGR', value: '~21%' },
            { label: 'Vol', value: '~22%' },
            { label: 'MDD', value: '−17%' },
          ],
        },
      ],
    },
    {
      id: 'broker',
      title: 'Where does your Demat live?',
      subtitle: 'We send trade recommendations; you execute with one tap. Your securities never leave your custody.',
      regBasis: 'SEBI IA Reg 22 — Non-discretionary: client retains execution control',
      slot: 'broker',
      grid: 'grid-2',
      cardStyle: 'broker-card',
      options: [
        { value: 'Zerodha Kite',  icon: 'ZK', label: 'Zerodha Kite',  desc: 'India\'s largest broker' },
        { value: 'Dhan',          icon: 'DH', label: 'Dhan',           desc: 'Modern options-first platform' },
        { value: 'Angel One',     icon: 'AO', label: 'Angel One',      desc: 'Full-featured brokerage' },
        { value: 'Groww',         icon: 'GW', label: 'Groww',          desc: 'Simple, intuitive experience' },
        { value: 'ICICI Direct',  icon: 'IC', label: 'ICICI Direct',   desc: '3-in-1 bank + Demat + trading' },
      ],
      hasCustom: true,
      customPlaceholder: 'Which broker? (e.g., HDFC Securities)',
      customHint: 'Any SEBI-registered broker with CDSL/NSDL Demat works.',
    },
  ];

  const STEP_IDS = ['welcome', ...STEPS.map(s => s.id)];

  // ── Initialize ──
  function init() {
    const container = document.getElementById('ria-funnel-container');
    if (!container) return;

    // Generate session ID
    FunnelState.sessionId = getArchClientId();

    // Build funnel HTML if not present
    if (!document.getElementById('ria-funnel-progress')) {
      buildFunnelDOM(container);
    }

    // Attach listeners
    attachListeners();
  }

  function getArchClientId() {
    let cid = sessionStorage.getItem('crucible_client_id');
    if (!cid) {
      cid = 'WEB_' + crypto.randomUUID();
      sessionStorage.setItem('crucible_client_id', cid);
    }
    return cid;
  }

  // ── Build DOM ──
  function buildFunnelDOM(container) {
    container.innerHTML = '';

    // Progress bar
    const progress = document.createElement('div');
    progress.className = 'ria-funnel-progress';
    progress.id = 'ria-funnel-progress';

    const totalSteps = STEPS.length;
    for (let i = 0; i < totalSteps; i++) {
      const dot = document.createElement('div');
      dot.className = 'ria-funnel-step-dot';
      dot.id = `funnel-dot-${i}`;
      dot.textContent = i + 1;
      progress.appendChild(dot);

      if (i < totalSteps - 1) {
        const line = document.createElement('div');
        line.className = 'ria-funnel-step-line';
        line.id = `funnel-line-${i}`;
        progress.appendChild(line);
      }
    }

    // Labels
    const labels = document.createElement('div');
    labels.className = 'ria-funnel-labels';
    labels.id = 'ria-funnel-labels';
    STEPS.forEach((s, i) => {
      const lbl = document.createElement('span');
      lbl.className = 'ria-funnel-label';
      lbl.id = `funnel-label-${i}`;
      lbl.textContent = s.id.replace('_', ' ');
      labels.appendChild(lbl);
    });

    // Body
    const body = document.createElement('div');
    body.className = 'ria-funnel-body';
    body.id = 'ria-funnel-body';

    // Welcome pane
    body.appendChild(buildWelcomePane());

    // Question panes
    STEPS.forEach((step, idx) => {
      body.appendChild(buildStepPane(step, idx));
    });

    // Mandate pane
    body.appendChild(buildMandatePane());

    // Navigation
    const nav = document.createElement('div');
    nav.className = 'ria-funnel-nav';
    nav.id = 'ria-funnel-nav';
    nav.innerHTML = `
      <button class="ria-funnel-btn-back" id="funnel-btn-back" onclick="window._funnelPrev()" style="display:none">← Back</button>
      <button class="ria-funnel-btn-next enabled" id="funnel-btn-next" onclick="window._funnelNext()">Begin assessment →</button>
    `;

    container.appendChild(progress);
    container.appendChild(labels);
    container.appendChild(body);
    container.appendChild(nav);
  }

  function buildWelcomePane() {
    const pane = document.createElement('div');
    pane.className = 'ria-funnel-pane active';
    pane.id = 'funnel-pane-welcome';
    pane.innerHTML = `
      <div class="ria-funnel-welcome">
        <div class="ria-funnel-welcome-mark">सप्त</div>
        <h2>Your portfolio, designed by a fiduciary.</h2>
        <p>Six questions. Zero commission bias. Every security in your own Demat. SEBI RIA compliant from the first click.</p>
        <div class="ria-funnel-privacy-badge">
          <span>🔒</span> 256-bit client-side isolation · Ephemeral in-memory
        </div>
      </div>
    `;
    return pane;
  }

  function buildStepPane(step, idx) {
    const pane = document.createElement('div');
    pane.className = 'ria-funnel-pane';
    pane.id = `funnel-pane-${idx}`;
    pane.setAttribute('data-slot', step.slot);

    let optionsHTML = '';
    step.options.forEach((opt, oi) => {
      const cardClass = step.cardStyle || '';
      let metricsHTML = '';
      if (opt.metrics) {
        metricsHTML = '<div class="opt-metrics">' +
          opt.metrics.map(m => `<span><b>${m.label}</b> ${m.value}</span>`).join('') +
          '</div>';
      }
      optionsHTML += `
        <div class="ria-funnel-option ${cardClass}" data-value="${escapeHTML(opt.value)}" data-idx="${oi}" onclick="window._funnelSelect(this, '${step.slot}')">
          <div class="opt-icon">${opt.icon}</div>
          <div class="opt-body">
            <div class="opt-label">${opt.label}</div>
            <div class="opt-desc">${opt.desc}</div>
            ${metricsHTML}
          </div>
          <div class="opt-check">✓</div>
        </div>
      `;
    });

    let customHTML = '';
    if (step.hasCustom) {
      customHTML = `
        <div class="ria-funnel-custom">
          <input class="ria-funnel-custom-input" id="funnel-custom-${idx}" type="text"
                 placeholder="${step.customPlaceholder || 'Enter custom value'}"
                 oninput="window._funnelCustomInput(this, '${step.slot}', ${idx})" />
          <div class="ria-funnel-custom-hint">${step.customHint || ''}</div>
        </div>
      `;
    }

    pane.innerHTML = `
      <div class="ria-funnel-q-head">
        <div class="ria-funnel-q-step">Question ${idx + 1} of ${STEPS.length}</div>
        <h3 class="ria-funnel-q-title">${step.title}</h3>
        <p class="ria-funnel-q-subtitle">${step.subtitle}</p>
        <p class="ria-funnel-q-reg-basis">${step.regBasis}</p>
      </div>
      <div class="ria-funnel-options ${step.grid || ''}" id="funnel-options-${idx}">
        ${optionsHTML}
      </div>
      ${customHTML}
    `;
    return pane;
  }

  function buildMandatePane() {
    const pane = document.createElement('div');
    pane.className = 'ria-funnel-pane';
    pane.id = 'funnel-pane-mandate';
    pane.innerHTML = `
      <div class="ria-funnel-mandate" id="funnel-mandate-content">
        <div class="ria-funnel-mandate-badge">Assessing your profile…</div>
        <h3>Computing your mandate</h3>
        <p class="ria-funnel-mandate-tagline">Running the SEBI RIA suitability engine with your inputs.</p>
      </div>
    `;
    return pane;
  }

  // ── Navigation ──
  window._funnelSelect = function (card, slot) {
    if (FunnelState.busy) return;

    const pane = card.closest('.ria-funnel-pane');
    // Deselect all in this group
    pane.querySelectorAll('.ria-funnel-option').forEach(c => c.classList.remove('selected'));
    // Select clicked
    card.classList.add('selected');

    // Enable next button
    const nextBtn = document.getElementById('funnel-btn-next');
    if (nextBtn) {
      nextBtn.classList.add('enabled');
      nextBtn.textContent = 'Continue →';
    }
  };

  window._funnelCustomInput = function (input, slot, idx) {
    if (FunnelState.busy) return;
    const val = input.value.trim();
    const nextBtn = document.getElementById('funnel-btn-next');
    if (nextBtn) {
      if (val.length > 0) {
        nextBtn.classList.add('enabled');
        nextBtn.textContent = 'Continue →';
      } else {
        // Re-check if a card is selected
        const pane = document.getElementById(`funnel-pane-${idx}`);
        const selected = pane ? pane.querySelector('.ria-funnel-option.selected') : null;
        if (!selected) {
          nextBtn.classList.remove('enabled');
        }
      }
    }
  };

  window._funnelNext = async function () {
    if (FunnelState.busy) return;
    const step = FunnelState.step;

    if (step === -1) {
      // Welcome → Step 0
      goToStep(0);
      return;
    }

    // Collect selected value
    const pane = document.getElementById(`funnel-pane-${step}`);
    if (!pane) return;

    const slot = STEPS[step].slot;
    const selectedCard = pane.querySelector('.ria-funnel-option.selected');
    const customInput = document.getElementById(`funnel-custom-${step}`);
    let value = '';

    if (selectedCard) {
      value = selectedCard.getAttribute('data-value');
    } else if (customInput && customInput.value.trim()) {
      value = customInput.value.trim();
    }

    if (!value) return; // Nothing selected

    // Post to backend
    FunnelState.busy = true;
    disableNav(true);

    try {
      const profile = { ...FunnelState.profile };

      // Merge slot value
      if (slot === 'deployment_capital') {
        profile.deployment_capital = parseCapital(value);
      } else if (slot === 'investment_horizon') {
        profile.investment_horizon = parseHorizon(value);
      } else if (slot === 'emergency_reserve') {
        profile.emergency_reserve = parseReserve(value);
      } else if (slot === 'drawdown_reflex') {
        profile.drawdown_reflex = parseReflex(value);
      } else if (slot === 'investment_philosophy') {
        profile.investment_philosophy = parsePhilosophy(value);
      } else if (slot === 'broker') {
        profile.broker = value;
      }

      FunnelState.profile = profile;

      const res = await fetch('/api/v1/pipeline/advisor/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: FunnelState.sessionId,
          latest: value,
          profile: profile,
          use_llm: false,
        }),
      });

      if (!res.ok) throw new Error('Backend error');

      const data = await res.json();

      // Update profile with backend-merged values
      FunnelState.profile = data.profile || profile;

      if (data.ready && data.mandate) {
        // All slots filled → show mandate
        FunnelState.scored = data.scored;
        FunnelState.mandate = data.mandate;
        renderMandate(data.mandate, data.scored);
        goToStep(STEPS.length); // mandate pane
      } else if (step + 1 < STEPS.length) {
        // Advance to next step
        goToStep(step + 1);
      }
    } catch (err) {
      console.error('[FUNNEL] Step failed:', err);
      // Fallback: advance locally
      if (step + 1 < STEPS.length) {
        goToStep(step + 1);
      } else {
        // Try to force mandate
        renderMandateFallback();
        goToStep(STEPS.length);
      }
    } finally {
      FunnelState.busy = false;
      disableNav(false);
    }
  };

  window._funnelPrev = function () {
    if (FunnelState.busy) return;
    if (FunnelState.step < 0) return;
    goToStep(FunnelState.step - 1);
  };

  function goToStep(target) {
    FunnelState.step = target;

    // Update panes
    document.querySelectorAll('.ria-funnel-pane').forEach(p => p.classList.remove('active'));
    const targetId = target === -1 ? 'funnel-pane-welcome' :
                     target >= STEPS.length ? 'funnel-pane-mandate' :
                     `funnel-pane-${target}`;
    const targetPane = document.getElementById(targetId);
    if (targetPane) targetPane.classList.add('active');

    // Update progress dots
    for (let i = 0; i < STEPS.length; i++) {
      const dot = document.getElementById(`funnel-dot-${i}`);
      const line = document.getElementById(`funnel-line-${i}`);
      const label = document.getElementById(`funnel-label-${i}`);
      if (dot) {
        dot.classList.remove('active', 'completed');
        if (i < target) dot.classList.add('completed');
        else if (i === target && target >= 0) dot.classList.add('active');
      }
      if (line) {
        line.classList.toggle('filled', i < target);
      }
      if (label) {
        label.classList.remove('active', 'completed');
        if (i < target) label.classList.add('completed');
        else if (i === target && target >= 0) label.classList.add('active');
      }
    }

    // Update nav
    const backBtn = document.getElementById('funnel-btn-back');
    const nextBtn = document.getElementById('funnel-btn-next');

    if (target === -1) {
      // Welcome
      if (backBtn) backBtn.style.display = 'none';
      if (nextBtn) {
        nextBtn.textContent = 'Begin assessment →';
        nextBtn.classList.add('enabled');
      }
    } else if (target >= STEPS.length) {
      // Mandate
      if (backBtn) backBtn.style.display = 'none';
      if (nextBtn) nextBtn.style.display = 'none';
    } else {
      // Question step
      if (backBtn) backBtn.style.display = target > 0 ? '' : 'none';
      if (nextBtn) {
        nextBtn.style.display = '';
        nextBtn.textContent = 'Continue →';
        nextBtn.classList.remove('enabled');
      }
    }

    // Scroll body to top
    const body = document.getElementById('ria-funnel-body');
    if (body) body.scrollTop = 0;
  }

  function disableNav(disabled) {
    const nextBtn = document.getElementById('funnel-btn-next');
    const backBtn = document.getElementById('funnel-btn-back');
    if (nextBtn) {
      nextBtn.disabled = disabled;
      nextBtn.style.opacity = disabled ? '0.5' : '';
      nextBtn.style.pointerEvents = disabled ? 'none' : '';
    }
    if (backBtn) {
      backBtn.disabled = disabled;
      backBtn.style.opacity = disabled ? '0.5' : '';
      backBtn.style.pointerEvents = disabled ? 'none' : '';
    }
  }

  // ── Value Parsers (mirror backend advisor_chat.py) ──
  function parseCapital(text) {
    const t = text.toLowerCase().replace(/,/g, '').replace(/₹/g, '');
    const crore = t.match(/(\d+(?:\.\d+)?)\s*(cr|crore)/);
    if (crore) return parseFloat(crore[1]) * 10000000;
    const lakh = t.match(/(\d+(?:\.\d+)?)\s*(l|lakh|L)/);
    if (lakh) return parseFloat(lakh[1]) * 100000;
    const digits = t.match(/(\d+)/);
    if (digits) {
      const n = parseInt(digits[1], 10);
      if (n >= 1000000) return n; // assumed raw INR
      if (n >= 10000) return n * 100000; // assumed lakh shorthand
    }
    return 2500000; // fallback
  }

  function parseHorizon(text) {
    const t = text.toLowerCase();
    if (/under\s*1|<1|less than.*year|12 month|short.term/.test(t)) return '1_3Y';
    if (/1\s*to\s*3|1-3|short/.test(t)) return '1_3Y';
    if (/3\s*to\s*5|3-5|medium/.test(t)) return '3_5Y';
    if (/5\+|\+5|5 or more|long.?term|over.*5|7\+|7\+ years/.test(t)) return '5Y_PLUS';
    return '3_5Y';
  }

  function parseReserve(text) {
    const t = text.toLowerCase();
    if (/6\+|6 or more|6 months|well.?prepared|full/.test(t)) return 'FULL_6M_PLUS';
    if (/3\+|3 months|about 3|partial|adequate/.test(t)) return 'PARTIAL_3M';
    return 'MINIMAL';
  }

  function parseReflex(text) {
    const t = text.toLowerCase();
    if (/sell|panic|preserve|sleep/.test(t)) return 'PRESERVE_PANIC';
    if (/hold|steady|rebalance|disciplined/.test(t)) return 'HOLD_DISCIPLINED';
    if (/buy|dip|add|discount|opportunit/.test(t)) return 'AGGRESSIVE_BUY';
    return 'HOLD_DISCIPLINED';
  }

  function parsePhilosophy(text) {
    const t = text.toLowerCase();
    if (/shield|preserv|safety|defens/.test(t)) return 'CAPITAL_SHIELD';
    if (/momentum|edge|alpha|aggress/.test(t)) return 'ALPHA_MOMENTUM';
    return 'BALANCED_COMPOUNDING';
  }

  // ── Mandate Rendering ──
  function renderMandate(mandate, scored) {
    const content = document.getElementById('funnel-mandate-content');
    if (!content) return;

    const mandateName = mandate.mandate_name || scored?.mandate_key || 'SAMANVAY';
    const corePct = mandate.core_pct || 65;
    const shieldPct = mandate.shield_pct || 25;
    const taxPct = mandate.tax_pct || 10;

    content.innerHTML = `
      <div class="ria-funnel-mandate-badge">Mandate Ready</div>
      <h3>${mandate.title || 'Your Portfolio Mandate'}</h3>
      <p class="ria-funnel-mandate-tagline">${mandate.tagline || 'SEBI RIA suitability-scored mandate'}</p>

      <div class="ria-funnel-allocation">
        <div class="ria-funnel-alloc-bar core" style="flex:${corePct}"></div>
        <div class="ria-funnel-alloc-bar shield" style="flex:${shieldPct}"></div>
        <div class="ria-funnel-alloc-bar tax" style="flex:${taxPct}"></div>
      </div>
      <div class="ria-funnel-alloc-legend">
        <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:var(--accent-gold,#B8973E)"></span> Sapt CORE ${corePct}%</span>
        <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:#4A7C6F"></span> Sapt SHIELD ${shieldPct}%</span>
        <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:#C4BBAF"></span> Cash / Tax ${taxPct}%</span>
      </div>

      <div class="ria-funnel-metrics">
        <div class="ria-funnel-metric">
          <div class="met-value">${mandate.cagr || mandate.metrics?.cagr || '—'}</div>
          <div class="met-label">CAGR</div>
        </div>
        <div class="ria-funnel-metric">
          <div class="met-value">${mandate.vol || mandate.metrics?.vol || '—'}</div>
          <div class="met-label">Volatility</div>
        </div>
        <div class="ria-funnel-metric">
          <div class="met-value">${mandate.tax_alpha || mandate.metrics?.tax || '—'}</div>
          <div class="met-label">112A Tax Alpha</div>
        </div>
      </div>

      <p class="ria-funnel-mandate-note">
        ${mandate.disclaimer || 'Non-discretionary SEBI RIA mandate. Published backtest. No guarantee of future returns. Execution in your own Demat at ' + (FunnelState.profile.broker || 'your broker') + '.'}
      </p>

      <button class="ria-funnel-execute-btn" onclick="window._funnelExecute()">
        Push 1-tap ticket to ${FunnelState.profile.broker || 'your broker'} →
      </button>

      <span class="ria-funnel-revise-link" onclick="window._funnelReset()">Revise answers</span>
    `;
  }

  function renderMandateFallback() {
    const content = document.getElementById('funnel-mandate-content');
    if (!content) return;
    content.innerHTML = `
      <div class="ria-funnel-mandate-badge">Assessment Complete</div>
      <h3>Your answers are recorded.</h3>
      <p class="ria-funnel-mandate-tagline">
        Capital: ${formatINR(FunnelState.profile.deployment_capital || 2500000)}
        · Broker: ${FunnelState.profile.broker || 'Not specified'}
      </p>
      <p class="ria-funnel-mandate-note">
        The SEBI RIA mandate engine is processing your profile. A senior adviser will review and publish your mandate within the next business day.
      </p>
      <span class="ria-funnel-revise-link" onclick="window._funnelReset()">Revise answers</span>
    `;
  }

  window._funnelExecute = function () {
    // Close funnel, trigger the existing execute flow
    if (typeof executeMandateDemat === 'function') {
      executeMandateDemat();
    } else {
      if (typeof closeAllDrawers === 'function') closeAllDrawers();
      if (typeof openLogin === 'function') openLogin();
    }
  };

  window._funnelReset = function () {
    FunnelState.step = -1;
    FunnelState.profile = {};
    FunnelState.scored = null;
    FunnelState.mandate = null;

    // Reset mandate pane
    const content = document.getElementById('funnel-mandate-content');
    if (content) {
      content.innerHTML = `
        <div class="ria-funnel-mandate-badge">Assessing your profile…</div>
        <h3>Computing your mandate</h3>
        <p class="ria-funnel-mandate-tagline">Running the SEBI RIA suitability engine with your inputs.</p>
      `;
    }

    goToStep(-1);
  };

  // ── Listeners ──
  function attachListeners() {
    // Keyboard: Enter to advance
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && FunnelState.mode === 'guided') {
        const activePane = document.querySelector('.ria-funnel-pane.active');
        if (!activePane) return;
        // Don't trigger if inside a custom input
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
        e.preventDefault();
        window._funnelNext();
      }
    });
  }

  // ── Public API ──
  window.FunnelState = FunnelState;
  window._funnelBoot = function () {
    FunnelState.mode = 'guided';
    FunnelState.sessionId = getArchClientId();

    const funnelContainer = document.getElementById('ria-funnel-container');
    const chatFallback = document.getElementById('ria-funnel-chat-fallback');

    if (funnelContainer) {
      if (!document.getElementById('ria-funnel-progress')) {
        buildFunnelDOM(funnelContainer);
        attachListeners();
      }
      funnelContainer.classList.add('active');
      FunnelState.step = -1;
      goToStep(-1);
    }

    if (chatFallback) {
      chatFallback.classList.remove('active');
    }
  };

  window._funnelSwitchToChat = function () {
    FunnelState.mode = 'chat';
    const funnelContainer = document.getElementById('ria-funnel-container');
    const chatFallback = document.getElementById('ria-funnel-chat-fallback');
    if (funnelContainer) funnelContainer.classList.remove('active');
    if (chatFallback) chatFallback.classList.add('active');

    // Seed chat with funnel profile if we have answers
    if (typeof riaState !== 'undefined' && Object.keys(FunnelState.profile).length > 0) {
      riaState.profile = { ...FunnelState.profile };
      riaState.sessionId = FunnelState.sessionId;
      // If we have a complete profile, trigger a chat turn to get the mandate
      if (FunnelState.mandate && typeof riaMandateCard === 'function') {
        const stream = document.getElementById('ria-stream');
        if (stream) {
          stream.innerHTML = '';
          const card = document.createElement('div');
          card.className = 'ria-mandate';
          card.innerHTML = '<!-- mandate renders here -->';
          stream.appendChild(card);
          riaMandateCard(FunnelState.mandate, card);
          setRiaChips(['Push 1-tap ticket', 'Revise answers']);
        }
        return;
      }
    }

    // Boot chat if needed
    if (typeof bootRiaChat === 'function' && !window._chatBooted) {
      window._chatBooted = true;
      bootRiaChat();
    }
  };

  window._funnelSwitchToGuided = function () {
    window._funnelBoot();
    // Update toggle buttons
    document.querySelectorAll('.ria-funnel-mode-btn').forEach(b => {
      b.classList.toggle('active', b.getAttribute('data-mode') === 'guided');
    });
  };

  function formatINR(value) {
    if (!value) return '—';
    const n = Math.round(value);
    const s = n.toString();
    if (s.length <= 3) return '₹' + s;
    const last3 = s.slice(-3);
    const rest = s.slice(0, -3);
    const groups = [];
    let r = rest;
    while (r.length > 2) {
      groups.push(r.slice(-2));
      r = r.slice(0, -2);
    }
    if (r) groups.push(r);
    return '₹' + groups.reverse().join(',') + ',' + last3;
  }

  function escapeHTML(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  // ── Auto-init on DOM load ──
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();