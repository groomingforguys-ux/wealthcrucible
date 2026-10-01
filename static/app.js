// WealthCrucible — Conversational Wealth Architecture & Intuitive Onboarding
// Institutional Dual-Engine Architecture: Mutual Fund Core & Satellite + Sapta Alpha Direct Equity
// SEBI Registered Research Analyst (RA) & AMFI Mutual Fund Distributor (MFD) Framework

const MODEL_TIERS = {
  SHIELD: {
    name: "Sapt SHIELD",
    headline: "Low-Beta Capital Preservation",
    cagr: "15.4%",
    vol: "9.2%",
    sharpe: "1.62",
    mdd: "-6.8%",
    cashBuffer: "17.0% Liquid BeES",
    summary: "Engineered for defensive compounding with deep FMCG, banking quality, and an active cash sweep buffer."
  },
  CORE: {
    name: "Sapt CORE",
    headline: "Institutional Quality Compounders",
    cagr: "23.8%",
    vol: "13.5%",
    sharpe: "1.84",
    mdd: "-11.2%",
    cashBuffer: "10.0% Liquid BeES",
    summary: "Balanced long-term compounding across market leaders with pristine return-on-equity and zero promoter pledge."
  },
  EDGE: {
    name: "Sapt EDGE",
    headline: "High-Conviction Alpha",
    cagr: "32.4%",
    vol: "18.2%",
    sharpe: "1.95",
    mdd: "-15.8%",
    cashBuffer: "8.0% Liquid BeES",
    summary: "Asymmetric alpha targeting high-momentum innovators across energy transition, defense, and electronics manufacturing."
  },
  SAPTA_ALPHA: {
    name: "Sapta Alpha",
    headline: "7-Stock Concentrated Momentum",
    cagr: "24.6%",
    vol: "16.2%",
    sharpe: "1.12",
    mdd: "-18.7%",
    cashBuffer: "0.0% Active Equity",
    summary: "Tactical 7-stock institutional momentum model focusing on high earnings acceleration and operating leverage."
  }
};

const MF_BASKET_DATA = [
  {
    name: "HDFC Flexicap Fund",
    plan: "Direct Plan · Growth",
    category: "Flexi Cap",
    role: "Core",
    badgeClass: "badge-role-core",
    weight: 50,
    rationale: "Core Anchor: Large & multi-cap compounders providing long-term compounding foundation and drawdown resilience."
  },
  {
    name: "Invesco India Mid Cap Fund",
    plan: "Direct Plan · Growth",
    category: "Mid Cap",
    role: "Growth",
    badgeClass: "badge-role-growth",
    weight: 25,
    rationale: "Growth Engine: High return-on-equity mid-caps capturing domestic capital expenditure and industrial expansion."
  },
  {
    name: "Bandhan Small Cap Fund",
    plan: "Direct Plan · Growth",
    category: "Small Cap",
    role: "Satellite Alpha",
    badgeClass: "badge-role-satellite",
    weight: 15,
    rationale: "Satellite Alpha: Asymmetric small-cap growth frontier capturing emerging market leaders and niche champions."
  },
  {
    name: "Quant Momentum Fund",
    plan: "Direct Plan · Growth",
    category: "Factor Momentum",
    role: "Satellite Alpha",
    badgeClass: "badge-role-satellite",
    weight: 10,
    rationale: "Satellite Alpha: Algorithmic momentum tilt capitalizing on relative strength velocity and dynamic factor rebalancing."
  }
];

const SAPTA_ALPHA_DATA = [
  {
    ticker: "SHRIRAMFIN",
    name: "Shriram Finance Ltd",
    sector: "Financials / NBFC",
    weight: 15.0,
    cmp: 3250.0,
    thesis: "Net interest margin expansion & commercial vehicle financing cycle tailwind."
  },
  {
    ticker: "TITAN",
    name: "Titan Company Ltd",
    sector: "Consumer Discretionary",
    weight: 15.0,
    cmp: 3450.0,
    thesis: "Structural formalization in jewelry & premium lifestyle market share gains."
  },
  {
    ticker: "BAJAJ-AUTO",
    name: "Bajaj Auto Ltd",
    sector: "Automobile",
    weight: 14.0,
    cmp: 8900.0,
    thesis: "Export recovery & premium EV two-wheeler ramp-up with high ROIC."
  },
  {
    ticker: "TCS",
    name: "Tata Consultancy Services Ltd",
    sector: "Information Technology",
    weight: 12.0,
    cmp: 3520.0,
    thesis: "Premier AAA balance sheet, 24.8% operating margin, 112% FCF conversion, and AI.Cloud market leadership."
  },
  {
    ticker: "HINDALCO",
    name: "Hindalco Industries Ltd",
    sector: "Capital Goods / Metals",
    weight: 12.0,
    cmp: 680.0,
    thesis: "Downstream Novelis beverage can resilience and global green metal demand."
  },
  {
    ticker: "BHARTIARTL",
    name: "Bharti Airtel Ltd",
    sector: "Telecom",
    weight: 11.0,
    cmp: 1650.0,
    thesis: "Consistent ARPU compounding & enterprise digital cloud infrastructure."
  },
  {
    ticker: "ICICIBANK",
    name: "ICICI Bank Ltd",
    sector: "Financials / Private Bank",
    weight: 11.0,
    cmp: 1280.0,
    thesis: "Industry-leading return on assets (2.3%+) and pristine risk-adjusted NIMs."
  },
  {
    ticker: "SUNPHARMA",
    name: "Sun Pharmaceutical Industries",
    sector: "Healthcare",
    weight: 10.0,
    cmp: 1820.0,
    thesis: "Global specialty pharmaceutical pipeline expansion and high free cash flow."
  }
];

function formatINR(val) {
  return "₹" + Math.round(val).toLocaleString("en-IN");
}

let userProfile = {
  capital: 2500000,
  capitalStr: "₹25 Lakhs",
  annualIncome: "₹25L - ₹50L",
  emergencyBuffer: "Yes (6+ Months)",
  horizon: "3-7 Years (Disciplined Compounding)",
  lossReflex: "HOLD_STEADY",
  lossReflexText: "Hold steady and allow algorithmic rebalancing to work",
  hasEsop: false,
  excludedSectors: [],
  assignedModel: "CORE",
  selectedBilling: "PERCENTAGE",
  broker: "ZERODHA"
};

let currentStep = 1;

function toggleDrawer(open) {
  const backdrop = document.getElementById("drawer-backdrop");
  if (!backdrop) return;
  if (open) {
    backdrop.classList.add("open");
  } else {
    backdrop.classList.remove("open");
  }
}

function handlePromptSubmit(customText = null) {
  const input = document.getElementById("hero-prompt-input");
  const query = customText || (input ? input.value.trim() : "");
  
  const dialogueModal = document.getElementById("ai-dialogue-modal");
  const chipsContainer = document.getElementById("starter-chips-container");
  const promptBarCard = document.getElementById("prompt-bar-card");

  if (dialogueModal) {
    dialogueModal.style.display = "block";
    dialogueModal.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  if (chipsContainer) chipsContainer.style.display = "none";
  if (promptBarCard) promptBarCard.style.display = "none";

  renderStep1(query);
}

function handleChipClick(chipText) {
  const input = document.getElementById("hero-prompt-input");
  if (input) input.value = chipText;
  handlePromptSubmit(chipText);
}

// -----------------------------------------------------------------------------
// STEP 1: Capital Capacity & Allocation
// -----------------------------------------------------------------------------
function renderStep1(initialQuery) {
  currentStep = 1;
  const thread = document.getElementById("ai-chat-thread");
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 1 of 4 · Capital Capacity & Net Worth";

  let greeting = "Welcome to Sapt Alpha. Institutional quantitative research and model portfolio architecture under SEBI Research Analyst (RA) framework.";
  if (initialQuery) greeting += ` Regarding your allocation: "${initialQuery}".`;
  greeting += "<br><br><strong>What deployment capital are you allocating into your personal Demat account?</strong>";

  thread.innerHTML = `
    <div class="chat-bubble-ai">
      ${greeting}
      <div class="interactive-options-row" style="margin-top:10px;">
        <button class="option-btn" onclick="selectCapital('₹1 Lakh', 100000)">₹1 Lakh (Pilot Allocation)</button>
        <button class="option-btn" onclick="selectCapital('₹5 Lakhs', 500000)">₹5 Lakhs (Core Allocation)</button>
        <button class="option-btn" onclick="selectCapital('₹15 Lakhs', 1500000)">₹15 Lakhs (Growth Tier)</button>
        <button class="option-btn" onclick="selectCapital('₹25 Lakhs', 2500000)">₹25 Lakhs (Affluent Mandate)</button>
        <button class="option-btn" onclick="selectCapital('₹50 Lakhs', 5000000)">₹50 Lakhs (HNI Tier)</button>
        <button class="option-btn" onclick="selectCapital('₹1 Crore+', 10000000)">₹1 Crore+ (Private Wealth)</button>
      </div>
      <div style="display:flex; align-items:center; gap:8px; margin-top:10px;">
        <input type="number" id="custom-capital-input" placeholder="Or enter custom capital (₹)" style="background:rgba(255,255,255,0.06); border:1px solid var(--border-medium); color:#fff; padding:7px 12px; border-radius:6px; font-size:12.5px; width:190px;">
        <button class="option-btn" style="padding:7px 14px; font-weight:600;" onclick="submitCustomCapital()">Set Capital</button>
      </div>
    </div>
  `;
}

function submitCustomCapital() {
  const input = document.getElementById("custom-capital-input");
  const val = input ? parseFloat(input.value) : 0;
  if (!val || val < 10000) {
    alert("Please enter a valid capital deployment (minimum ₹10,000).");
    return;
  }
  selectCapital(formatINR(val), val);
}

function selectCapital(displayStr, amount) {
  userProfile.capitalStr = displayStr;
  userProfile.capital = amount;
  appendUserBubble(`Deploying ${displayStr} into my personal Demat account.`);
  setTimeout(() => renderStep2(), 350);
}

// -----------------------------------------------------------------------------
// STEP 2: Emergency Buffer & Horizon (SEBI Suitability)
// -----------------------------------------------------------------------------
function renderStep2() {
  currentStep = 2;
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 2 of 4 · Emergency Runway & Horizon";

  appendAiBubble(`
    Under SEBI suitability standards, equity mandates require stable emergency liquidity.<br><br>
    <strong>Do you maintain at least 6 months of living expenses safely preserved in liquid savings outside this capital, and what is your investment horizon?</strong>
    <div class="interactive-options-row" style="margin-top:10px;">
      <button class="option-btn" onclick="selectBufferHorizon('Yes (6+ Months)', '3-7 Years (Disciplined Compounding)')">
        ✓ 6+ Months Buffer · 3 to 7 Years Horizon (Disciplined Compounding)
      </button>
      <button class="option-btn" onclick="selectBufferHorizon('Yes (6+ Months)', '7+ Years (Unconstrained Wealth Creation)')">
        ✓ 6+ Months Buffer · 7+ Years Long-Term Alpha
      </button>
      <button class="option-btn" onclick="selectBufferHorizon('Limited (< 3 Months)', '< 3 Years (Capital Preservation)')">
        ⚠ Under 3 Months Buffer · Defensive Capital Preservation
      </button>
    </div>
  `);
}

function selectBufferHorizon(buffer, horizon) {
  userProfile.emergencyBuffer = buffer;
  userProfile.horizon = horizon;
  appendUserBubble(`Emergency Buffer: ${buffer} · Horizon: ${horizon}`);
  setTimeout(() => renderStep3(), 350);
}

// -----------------------------------------------------------------------------
// STEP 3: Rupee-Anchored Drawdown Reflex (Behavioral Scenario Psychology)
// -----------------------------------------------------------------------------
function renderStep3() {
  currentStep = 3;
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 3 of 4 · Behavioral Drawdown Reflex";

  const capital = userProfile.capital;
  const loss10 = Math.round(capital * 0.10);
  const remaining90 = capital - loss10;

  appendAiBubble(`
    Rather than asking abstract risk questions, we examine your visceral reaction to market volatility:<br><br>
    <strong>If a sudden market shock causes your portfolio of ${formatINR(capital)} to drop to ${formatINR(remaining90)} (-${formatINR(loss10)}) within 30 days, what is your instinctive reflex?</strong>
    <div class="interactive-options-row" style="margin-top:10px;">
      <button class="option-btn" onclick="selectLossReflex('PANIC', 'Liquidate immediately to cash to prevent further capital erosion')">
        Liquidate immediately to cash to prevent further capital erosion
      </button>
      <button class="option-btn" onclick="selectLossReflex('ANXIOUS', 'Feel uncomfortable; pause fresh investments and wait for recovery')">
        Feel uncomfortable; pause fresh investments and wait for recovery
      </button>
      <button class="option-btn" onclick="selectLossReflex('HOLD_STEADY', 'Hold steady according to the mathematical plan without emotional tampering')">
        Hold steady according to the mathematical plan without emotional tampering
      </button>
      <button class="option-btn" onclick="selectLossReflex('OPPORTUNITY', 'View the dip as an opportunistic discount and deploy fresh surplus capital')">
        View the dip as an opportunistic discount and deploy fresh surplus capital
      </button>
    </div>
  `);
}

function selectLossReflex(reflex, text) {
  userProfile.lossReflex = reflex;
  userProfile.lossReflexText = text;
  appendUserBubble(`Reflex in Drawdown: ${text}`);
  setTimeout(() => renderStep4(), 350);
}

// -----------------------------------------------------------------------------
// STEP 4: Asset Concentration & Custom Exclusions Survey
// -----------------------------------------------------------------------------
function renderStep4() {
  currentStep = 4;
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 4 of 4 · Exclusions & Governance";

  appendAiBubble(`
    Do you hold substantial single-stock exposure (e.g. employer ESOPs) or specific sector exclusions you wish to lock out of this mandate?
    <div class="interactive-options-row" style="margin-top:10px;">
      <button class="option-btn" onclick="selectExclusion('ESOP_TECH', true, ['IT / Tech'])">
        Yes — Hedge out IT / Tech (heavy employer ESOP exposure)
      </button>
      <button class="option-btn" onclick="selectExclusion('ESG_SIN', false, ['Tobacco / Sin Stocks'])">
        Yes — Exclude Sin / ESG restricted sectors (Tobacco / Alcohol)
      </button>
      <button class="option-btn" onclick="selectExclusion('NONE', false, [])">
        No — Unconstrained allocation across Nifty 500 champions
      </button>
    </div>
  `);
}

function selectExclusion(type, hasEsop, excludedSectors) {
  userProfile.hasEsop = hasEsop;
  userProfile.excludedSectors = excludedSectors;
  if (hasEsop) {
    appendUserBubble("Lock out IT / Tech to hedge employer ESOP concentration.");
  } else if (excludedSectors.length > 0) {
    appendUserBubble(`Exclude ${excludedSectors.join(", ")}.`);
  } else {
    appendUserBubble("No restrictions. Unconstrained Nifty 500 allocation.");
  }
  setTimeout(() => unlockPortfolio(), 500);
}

// -----------------------------------------------------------------------------
// STEP 5: Unlock Mandate & Dynamically Scale Portfolios
// -----------------------------------------------------------------------------
function unlockPortfolio() {
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Audit Complete · Allocation Unlocked";

  const capital = userProfile.capital || 2500000;
  const capitalStr = userProfile.capitalStr || formatINR(capital);

  // Assign model based on behavioral scenario & horizon
  if (userProfile.lossReflex === "PANIC" || userProfile.emergencyBuffer.includes("Limited")) {
    userProfile.assignedModel = "SHIELD";
  } else if (userProfile.lossReflex === "OPPORTUNITY") {
    userProfile.assignedModel = userProfile.hasEsop ? "SAPTA_ALPHA" : "EDGE";
  } else {
    userProfile.assignedModel = "CORE";
  }

  appendAiBubble(`
    <strong>Bespoke Quantitative Mandate Assembled.</strong><br>
    Based on your ${capitalStr} capital deployment, horizon of <em>${userProfile.horizon}</em>, and behavioral reflex:
    <br><br>
    ◈ <strong>Mutual Fund Core & Satellite Engine:</strong><br>
    • <strong>50% HDFC Flexicap</strong> (Core Anchor · ${formatINR(capital * 0.50)})<br>
    • <strong>25% Invesco India Mid Cap</strong> (Growth Engine · ${formatINR(capital * 0.25)})<br>
    • <strong>15% Bandhan Small Cap</strong> (Satellite Alpha · ${formatINR(capital * 0.15)})<br>
    • <strong>10% Quant Momentum</strong> (Satellite Alpha · ${formatINR(capital * 0.10)})<br><br>
    ⚡ <strong>Sapta Alpha Direct Equity Engine (100% Direct Demat):</strong><br>
    • 7 Conviction Scrips: Shriram Finance, Titan, Bajaj Auto, Hindalco, Bharti Airtel, ICICI Bank, Sun Pharma.<br>
    • Discrete integer share counts and residual cash buffer calculated below.
  `);

  renderPortfolioHoldings(capital);
  renderDynamicPricing(capital);

  const card = document.getElementById("unlocked-portfolio-card");
  if (!card) return;

  const descEl = document.getElementById("unlocked-tier-desc");
  if (descEl) {
    descEl.innerText = `Calibrated for your ${capitalStr} deployment towards ${userProfile.horizon}. Explore the Mutual Fund Basket, Sapta Alpha Direct Equity, and dynamic pricing architecture below.`;
  }

  card.style.display = "block";
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// -----------------------------------------------------------------------------
// Render Portfolio Holdings with Integer Shares and Real CMPs
// -----------------------------------------------------------------------------
function renderPortfolioHoldings(capital) {
  const mfMandateEl = document.getElementById("mf-mandate-val");
  const eqMandateEl = document.getElementById("equity-mandate-val");
  if (mfMandateEl) mfMandateEl.innerText = formatINR(capital);
  if (eqMandateEl) eqMandateEl.innerText = formatINR(capital);

  // 1. Render MF Table
  const mfBody = document.getElementById("mf-holdings-body");
  if (mfBody) {
    mfBody.innerHTML = MF_BASKET_DATA.map(f => {
      const inrVal = formatINR(capital * (f.weight / 100));
      return `
        <tr>
          <td>
            <span class="holding-primary-name">${f.name}</span>
            <span class="holding-sub-name">${f.plan} · ${f.category}</span>
          </td>
          <td><span class="badge-role ${f.badgeClass}">${f.role}</span></td>
          <td class="text-right tabular-nums" style="font-weight:700; color:var(--gold-light);">${f.weight}%</td>
          <td class="text-right tabular-nums" style="font-weight:700; color:var(--text-pure);">${inrVal}</td>
          <td style="font-size:12px; color:var(--text-secondary); max-width:280px; line-height:1.4;">${f.rationale}</td>
        </tr>
      `;
    }).join("");
  }

  // 2. Render Equity Table with Discrete Integer Share Sizing
  const eqBody = document.getElementById("equity-holdings-body");
  if (eqBody) {
    let totalEqActual = 0;
    eqBody.innerHTML = SAPTA_ALPHA_DATA.map(s => {
      const targetInr = capital * (s.weight / 100);
      const shares = Math.floor(targetInr / s.cmp);
      const actualVal = shares * s.cmp;
      totalEqActual += actualVal;

      return `
        <tr>
          <td>
            <span class="holding-ticker">${s.ticker}</span>
            <span class="holding-primary-name" style="font-size:13px; font-weight:500;">${s.name}</span>
            <span style="font-size:10.5px; color:var(--text-dim); display:block;">CMP: ₹${s.cmp.toLocaleString('en-IN')}</span>
          </td>
          <td><span style="font-size:12px; color:var(--text-secondary);">${s.sector}</span></td>
          <td class="text-right tabular-nums" style="font-weight:700; color:var(--gold-light);">
            ${s.weight.toFixed(1)}%
            <span style="display:block; font-size:11px; font-weight:400; color:var(--text-muted);">${shares} Shares</span>
          </td>
          <td class="text-right tabular-nums" style="font-weight:700; color:var(--text-pure);">
            ${formatINR(actualVal)}
            <span style="display:block; font-size:10px; color:var(--text-dim);">Target: ${formatINR(targetInr)}</span>
          </td>
          <td style="font-size:12px; color:var(--text-secondary); max-width:280px; line-height:1.4;">${s.thesis}</td>
        </tr>
      `;
    }).join("");

    const cashSweep = capital - totalEqActual;
    const esopNoteEl = document.getElementById("unlocked-esop-note");
    if (esopNoteEl) {
      esopNoteEl.innerHTML = `<strong>100% Direct Demat Allocation:</strong> Total scrip deployment: ${formatINR(totalEqActual)}. Residual cash buffer of ${formatINR(cashSweep)} swept into overnight Liquid BeES collateral to maintain zero tracking error. Systematic Section 112A tax harvesting active.`;
    }
  }
}

// -----------------------------------------------------------------------------
// Render Dynamic Pricing Card under SEBI Reg 15A
// -----------------------------------------------------------------------------
function renderDynamicPricing(capital) {
  const badgeEl = document.getElementById("dyn-pricing-badge");
  const titleEl = document.getElementById("dyn-pricing-title");
  const rateEl = document.getElementById("dyn-pricing-rate");
  const descEl = document.getElementById("dyn-pricing-desc");
  const arbBanner = document.getElementById("dyn-arbitrage-banner");
  const arbText = document.getElementById("dyn-arbitrage-text");
  const optionsEl = document.getElementById("dyn-billing-options");

  if (!rateEl) return;

  if (capital < 1500000) {
    // Retail / Starter Tier: 2.5% p.a. OR Flat Starter
    const pctFeeAnnual = Math.round(capital * 0.025);
    const pctFeeQtr = Math.round(pctFeeAnnual / 4);

    if (badgeEl) badgeEl.innerText = "SEBI REG 15A · RETAIL PERCENTAGE / STARTER TIER";
    if (titleEl) titleEl.innerText = "Retail Advisory Fee Architecture";
    rateEl.innerHTML = `₹${pctFeeQtr.toLocaleString('en-IN')} <span style="font-size:13px; font-weight:400; color:var(--text-muted);">/ quarter</span>`;
    if (descEl) {
      descEl.innerHTML = `Calibrated at <strong>2.50% p.a. of capital</strong> (maximum SEBI statutory cap), equivalent to ~₹${pctFeeAnnual.toLocaleString('en-IN')}/year. Alternatively, choose our discounted annual starter subscription of ₹4,999/year. Direct mutual fund plans save you ~₹${Math.round(capital * 0.015).toLocaleString('en-IN')}/yr in distributor commissions.`;
    }
    if (arbBanner) arbBanner.style.display = "none";

    if (optionsEl) {
      optionsEl.innerHTML = `
        <button class="billing-pill ${userProfile.selectedBilling === 'PERCENTAGE' ? 'active' : ''}" onclick="setDynamicBilling('PERCENTAGE', ${pctFeeQtr}, '/ quarter')">2.5% p.a. (₹${pctFeeQtr.toLocaleString('en-IN')}/qtr)</button>
        <button class="billing-pill ${userProfile.selectedBilling === 'STARTER' ? 'active' : ''}" onclick="setDynamicBilling('STARTER', 4999, '/ year')">Flat Starter Subscription (₹4,999/yr · Save 17%)</button>
      `;
    }
  } else if (capital < 5000000) {
    // Mid-Tier: Flat Pro Alpha Pass
    const tradPms = Math.round(capital * 0.02);
    const savings = tradPms - 19999;

    if (badgeEl) badgeEl.innerText = "SEBI RA · PRO ALPHA MODEL PASS";
    if (titleEl) titleEl.innerText = "Pro Alpha Research Pass";
    rateEl.innerHTML = `₹19,999 <span style="font-size:13px; font-weight:400; color:var(--text-muted);">/ year (Flat Research Pass)</span>`;
    if (descEl) {
      descEl.innerHTML = `SEBI Research Analyst compliant: Full institutional quantitative factor weighting, bi-weekly rebalance execution signals, and direct Demat custody. 0% profit share. Direct plans save you ~₹${Math.round(capital * 0.015).toLocaleString('en-IN')}/yr.`;
    }
    if (arbBanner) arbBanner.style.display = "none";
    if (optionsEl) {
      optionsEl.innerHTML = `
        <button class="billing-pill active">₹19,999/yr · Flat Annual Research Subscription</button>
      `;
    }
  } else {
    // HNI / Institutional Strategy Pass: Flat Retainer of ₹49,999 / year
    const tradPms = Math.round(capital * 0.02);
    const savings = tradPms - 49999;

    if (badgeEl) badgeEl.innerText = "SEBI RA · INSTITUTIONAL STRATEGY PASS";
    if (titleEl) titleEl.innerText = "Institutional Retainer Pass";
    rateEl.innerHTML = `₹49,999 <span style="font-size:13px; font-weight:400; color:var(--text-muted);">/ year (Flat Cap)</span>`;
    if (descEl) {
      descEl.innerHTML = `Institutional quant models published under SEBI RA framework. Traditional PMS charges 2% AUM + 20% carry; Sapt Alpha charges a disruptive flat <strong>₹49,999/year</strong>. 100% Direct Demat custody. 0% profit sharing.`;
    }
    if (arbBanner) {
      arbBanner.style.display = "block";
      if (arbText) {
        arbText.innerHTML = `Traditional 2.0% PMS charges <strong>₹${tradPms.toLocaleString('en-IN')}/yr</strong> (+ 20% carry). Sapt Alpha's capped flat retainer saves you <strong>₹${savings.toLocaleString('en-IN')}+ every year</strong>!`;
      }
    }
    if (optionsEl) {
      optionsEl.innerHTML = `
        <button class="billing-pill active">Capped Flat Retainer (₹49,999 / year · Direct Demat)</button>
      `;
    }
  }
}

function setDynamicBilling(mode, amount, cycleStr) {
  userProfile.selectedBilling = mode;
  const rateEl = document.getElementById("dyn-pricing-rate");
  if (rateEl) {
    rateEl.innerHTML = `₹${amount.toLocaleString('en-IN')} <span style="font-size:13px; font-weight:400; color:var(--text-muted);">${cycleStr}</span>`;
  }
  document.querySelectorAll("#dyn-billing-options .billing-pill").forEach(p => p.classList.remove("active"));
  event.target.classList.add("active");
}

function switchBasketTab(tab) {
  document.querySelectorAll(".basket-tab-btn").forEach(btn => btn.classList.remove("active"));
  document.querySelectorAll(".basket-view-panel").forEach(p => p.classList.remove("active"));

  const targetBtn = document.getElementById(`tab-btn-${tab}`);
  const targetPanel = document.getElementById(`basket-view-${tab}`);

  if (targetBtn) targetBtn.classList.add("active");
  if (targetPanel) targetPanel.classList.add("active");
}

function appendAiBubble(htmlContent) {
  const thread = document.getElementById("ai-chat-thread");
  if (!thread) return;
  const bubble = document.createElement("div");
  bubble.className = "chat-bubble-ai";
  bubble.innerHTML = htmlContent;
  thread.appendChild(bubble);
  thread.scrollTop = thread.scrollHeight;
}

function appendUserBubble(text) {
  const thread = document.getElementById("ai-chat-thread");
  if (!thread) return;
  const bubble = document.createElement("div");
  bubble.className = "chat-bubble-user";
  bubble.innerText = text;
  thread.appendChild(bubble);
  thread.scrollTop = thread.scrollHeight;
}

// -----------------------------------------------------------------------------
// Market-Hours 1-Tap Execution Terminal
// -----------------------------------------------------------------------------
function openExecutionTerminal() {
  const modal = document.getElementById("execution-modal-backdrop");
  if (!modal) return;
  modal.classList.add("open");
  modal.style.display = "flex";
  document.body.style.overflow = "hidden";

  checkMarketHours();
  updateTerminalAlertPreview();
}

function closeExecutionTerminal(e) {
  if (e && e.target && e.target.id !== "execution-modal-backdrop" && !e.target.closest("button[onclick*='closeExecutionTerminal']")) {
    return;
  }
  const modal = document.getElementById("execution-modal-backdrop");
  if (modal) {
    modal.classList.remove("open");
    modal.style.display = "none";
  }
  document.body.style.overflow = "";
}

function selectBroker(brokerName, btn) {
  userProfile.broker = brokerName;
  document.querySelectorAll(".broker-pill-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  updateTerminalAlertPreview();
}

function updateTerminalAlertPreview() {
  const msgEl = document.getElementById("simulated-alert-msg");
  if (msgEl) {
    const capStr = formatINR(userProfile.capital);
    msgEl.innerText = `"Sapt Alpha Model Portfolio: Authorize 1-click execution batch for 4 Direct Mutual Funds + 8 Direct Conviction Equities (${capStr} total) into linked ${userProfile.broker} Demat. Tap to confirm."`;
  }
}

async function checkMarketHours() {
  const dot = document.getElementById("market-status-dot");
  const badge = document.getElementById("market-status-badge");
  const clock = document.getElementById("terminal-ist-clock");

  try {
    const res = await fetch("/api/v1/market-status");
    if (res.ok) {
      const data = await res.json();
      if (clock) clock.innerText = data.current_time_ist;
      if (data.is_open) {
        if (dot) dot.style.background = "#10b981";
        if (badge) badge.innerText = "● LIVE MARKET EXECUTION ACTIVE (09:15 - 15:30 IST)";
      } else {
        if (dot) dot.style.background = "#f59e0b";
        if (badge) badge.innerText = "◐ MARKET CLOSED · AFTER MARKET ORDER (AMO) SCHEDULED FOR 09:15 AM";
      }
      return;
    }
  } catch (err) {
    // Fallback to local IST calculation
  }

  const now = new Date();
  const utc = now.getTime() + (now.getTimezoneOffset() * 60000);
  const ist = new Date(utc + (3600000 * 5.5));
  const day = ist.getDay();
  const mins = ist.getHours() * 60 + ist.getMinutes();
  const isOpen = (day >= 1 && day <= 5) && (mins >= 555 && mins <= 930);

  if (clock) clock.innerText = ist.toLocaleTimeString("en-IN") + " IST";
  if (isOpen) {
    if (dot) dot.style.background = "#10b981";
    if (badge) badge.innerText = "● LIVE MARKET EXECUTION ACTIVE (09:15 - 15:30 IST)";
  } else {
    if (dot) dot.style.background = "#f59e0b";
    if (badge) badge.innerText = "◐ MARKET CLOSED · AFTER MARKET ORDER (AMO) SCHEDULED FOR 09:15 AM";
  }
}

async function startOrderExecutionFlow() {
  const btn = document.getElementById("btn-trigger-execution");
  const progressContainer = document.getElementById("execution-progress-container");
  const progressFill = document.getElementById("execution-progress-fill");
  const progressPct = document.getElementById("execution-progress-pct");
  const log = document.getElementById("execution-terminal-log");
  const successCard = document.getElementById("post-execution-success-card");

  if (btn) {
    btn.disabled = true;
    btn.style.opacity = "0.7";
    btn.innerText = "Transmitting Demat Mandate...";
  }
  if (progressContainer) progressContainer.style.display = "block";
  if (log) log.innerHTML = "";

  const steps = [
    { pct: 20, text: `[1/5] CDSL Demat Handshake: PAN Verified for linked ${userProfile.broker} account... OK` },
    { pct: 45, text: `[2/5] BSE StAR MF Batch Gateway: 4 Direct Plan Orders Dispatched (0% Commission)... FILLED` },
    { pct: 70, text: `[3/5] Smart Order Router: Slicing 8 Direct Equity Scrips into Exchange Lots...` },
    { pct: 90, text: `[4/5] Real-Time Fills: SHRIRAMFIN, TITAN, BAJAJ-AUTO, TCS, HINDALCO, BHARTIARTL, ICICIBANK, SUNPHARMA... 8/8 FILLED` },
    { pct: 100, text: `[5/5] CDSL T+1 Demat Settlement Confirmed. BO-ID [12081600-98421035] generated.` }
  ];

  let current = 0;
  async function runNextStep() {
    if (current < steps.length) {
      const step = steps[current];
      if (progressFill) progressFill.style.width = step.pct + "%";
      if (progressPct) progressPct.innerText = step.pct + "%";
      if (log) {
        log.innerHTML += `<div>${step.text}</div>`;
        log.scrollTop = log.scrollHeight;
      }
      current++;
      setTimeout(runNextStep, 350);
    } else {
      try {
        const res = await fetch("/api/v1/execute-mandate-simulation", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            mandate_id: "CRUCIBLE_MANDATE_" + Date.now(),
            broker: userProfile.broker,
            capital: userProfile.capital,
            confirmed_by_client: true
          })
        });
        if (res.ok) {
          const simData = await res.json();
          if (log) {
            log.innerHTML += `<div style="color:var(--accent-emerald); font-weight:600; margin-top:4px;">[GATEWAY] Ref: ${simData.order_id} · Demat: ${simData.demat_custody.depository} · ${simData.demat_custody.custody_type}</div>`;
            log.scrollTop = log.scrollHeight;
          }
        }
      } catch (err) {
        console.warn("Executed locally with mock fallbacks", err);
      }
      if (successCard) successCard.style.display = "block";
      if (btn) btn.style.display = "none";
    }
  }

  runNextStep();
}

function setBillingCycle(cycle) {
  const pillQ = document.getElementById("pill-quarterly");
  const pillY = document.getElementById("pill-yearly");
  const priceDisplay = document.getElementById("sub-price-display");
  const noteDisplay = document.getElementById("sub-effective-note");

  if (cycle === "quarterly") {
    if (pillQ) pillQ.classList.add("active");
    if (pillY) pillY.classList.remove("active");
    if (priceDisplay) priceDisplay.innerHTML = '₹1,499 <span id="sub-price-cycle">/ quarter</span>';
    if (noteDisplay) noteDisplay.innerText = "Equivalent to ~₹499/month · Billed quarterly";
  } else {
    if (pillQ) pillQ.classList.remove("active");
    if (pillY) pillY.classList.add("active");
    if (priceDisplay) priceDisplay.innerHTML = '₹4,999 <span id="sub-price-cycle">/ year</span>';
    if (noteDisplay) noteDisplay.innerText = "Save 17% · Equivalent to ~₹416/month · Billed annually";
  }
}

function toggleFaq(btn) {
  const item = btn.closest(".faq-item");
  if (!item) return;
  const wasActive = item.classList.contains("active");
  document.querySelectorAll(".faq-item").forEach(i => i.classList.remove("active"));
  if (!wasActive) item.classList.add("active");
}

document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("hero-prompt-input");
  if (input) {
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handlePromptSubmit();
      }
    });
  }
  // Initialize SIP calculator defaults if present
  calcSIP();
});

// -----------------------------------------------------------------------------
// Slide-Over Navigation Drawer & Tabs
// -----------------------------------------------------------------------------
function toggleDrawer(open) {
  const drawer = document.getElementById("drawer-backdrop");
  if (!drawer) return;
  if (open) {
    drawer.classList.add("open");
    document.body.style.overflow = "hidden";
  } else {
    drawer.classList.remove("open");
    document.body.style.overflow = "";
  }
}

function switchDrawerTab(tabId) {
  document.querySelectorAll(".drawer-tab-btn").forEach(btn => {
    btn.classList.toggle("active", btn.getAttribute("data-tab") === tabId);
  });
  document.querySelectorAll(".drawer-tab-content").forEach(content => {
    content.style.display = (content.id === `drawer-tab-${tabId}`) ? "block" : "none";
  });
}

// -----------------------------------------------------------------------------
// CA Co-Pilot Interactive Tax & Advisory Intelligence
// -----------------------------------------------------------------------------
async function sendCaCopilotQuery(overrideText) {
  const input = document.getElementById("ca-copilot-input");
  const log = document.getElementById("ca-copilot-chat-log");
  const query = overrideText || (input ? input.value.trim() : "");
  if (!query) return;

  if (input) input.value = "";

  // Append user bubble
  if (log) {
    const userMsg = document.createElement("div");
    userMsg.className = "copilot-msg user-msg";
    userMsg.innerHTML = `<div class="copilot-bubble">${escapeHtml(query)}</div>`;
    log.appendChild(userMsg);
    log.scrollTop = log.scrollHeight;
  }

  // Append assistant loading placeholder
  let loadingMsg;
  if (log) {
    loadingMsg = document.createElement("div");
    loadingMsg.className = "copilot-msg bot-msg";
    loadingMsg.innerHTML = `<div class="copilot-bubble loading-bubble"><em>Consulting SEBI RA & Indian Tax Knowledge Base...</em></div>`;
    log.appendChild(loadingMsg);
    log.scrollTop = log.scrollHeight;
  }

  try {
    const res = await fetch("/api/v1/ca-copilot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: query,
        client_context: {
          capital: userProfile.capital,
          annual_income: userProfile.annualIncome,
          model: userProfile.assignedModel
        }
      })
    });

    if (res.ok) {
      const data = await res.json();
      if (loadingMsg) {
        // Convert markdown bold and bullets into clean HTML
        let formatted = data.answer_markdown
          .replace(/###\s*(.*)/g, "<h4 style='font-family:var(--font-serif); font-size:16px; color:var(--gold-light); margin-bottom:8px;'>$1</h4>")
          .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
          .replace(/\*(.*?)\*/g, "<em>$1</em>")
          .replace(/\n\n/g, "<br><br>")
          .replace(/\n-\s*(.*)/g, "<li style='margin-left:16px; margin-top:4px;'>$1</li>");

        loadingMsg.innerHTML = `
          <div class="copilot-bubble">
            <div style="font-family:var(--font-mono); font-size:10.5px; color:var(--gold-primary); letter-spacing:0.04em; margin-bottom:6px;">
              [CA ADVISORY · ${data.summary}]
            </div>
            <div>${formatted}</div>
            <div style="margin-top:10px; padding-top:8px; border-top:1px solid var(--border-subtle); font-size:11px; color:var(--text-muted); display:flex; justify-content:space-between; align-items:center;">
              <span>${data.applicable_sections.join(" • ")}</span>
              <span style="color:var(--accent-emerald);">● Ephemeral Memory</span>
            </div>
          </div>
        `;
      }
    } else {
      if (loadingMsg) {
        loadingMsg.innerHTML = `<div class="copilot-bubble" style="color:#ef4444;">Unable to connect to advisory service. Please retry.</div>`;
      }
    }
  } catch (err) {
    if (loadingMsg) {
      loadingMsg.innerHTML = `<div class="copilot-bubble">Local Advisory Fallback: Under Section 112A, LTCG on listed equities/units is taxed at 12.5% with a ₹1,25,000 annual exemption limit. Direct Demat execution prevents intermediary distribution fees.</div>`;
    }
  }

  if (log) log.scrollTop = log.scrollHeight;
}

function escapeHtml(text) {
  const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return text.replace(/[&<>"']/g, m => map[m]);
}

// -----------------------------------------------------------------------------
// Interactive Wealth & SIP Compounding Calculator
// -----------------------------------------------------------------------------
function calcSIP() {
  const monthlyInput = document.getElementById("sip-monthly-slider");
  const rateInput = document.getElementById("sip-rate-slider");
  const yearsInput = document.getElementById("sip-years-slider");

  if (!monthlyInput || !rateInput || !yearsInput) return;

  const P = parseFloat(monthlyInput.value) || 25000;
  const annualRate = parseFloat(rateInput.value) || 15.0;
  const years = parseInt(yearsInput.value) || 10;

  // Update slider badge labels
  const monthlyValEl = document.getElementById("sip-monthly-val");
  const rateValEl = document.getElementById("sip-rate-val");
  const yearsValEl = document.getElementById("sip-years-val");

  if (monthlyValEl) monthlyValEl.innerText = formatINR(P);
  if (rateValEl) rateValEl.innerText = annualRate.toFixed(1) + "%";
  if (yearsValEl) yearsValEl.innerText = years + " Yrs";

  const i = (annualRate / 100) / 12;
  const n = years * 12;

  // Future Value of monthly SIP
  const FV = P * (((Math.pow(1 + i, n) - 1) / i)) * (1 + i);
  const totalInvested = P * n;
  const wealthGain = FV - totalInvested;

  const investedEl = document.getElementById("sip-res-invested");
  const gainEl = document.getElementById("sip-res-gain");
  const totalEl = document.getElementById("sip-res-total");

  if (investedEl) investedEl.innerText = formatINR(totalInvested);
  if (gainEl) gainEl.innerText = formatINR(wealthGain);
  if (totalEl) totalEl.innerText = formatINR(FV);
}

// =============================================================================
// Quantitative Tools Suite (5 Bespoke Calculators)
// =============================================================================

function switchTool(toolKey) {
  // Update nav pills
  document.querySelectorAll(".tool-nav-pill").forEach(pill => {
    pill.classList.toggle("active", pill.getAttribute("data-tool") === toolKey);
  });
  // Update panels
  document.querySelectorAll(".tool-panel").forEach(panel => {
    panel.classList.toggle("active", panel.id === `tool-panel-${toolKey}`);
  });
}

// -----------------------------------------------------------------------------
// Calculator 1: Asset Planning & Multi-Year Goal Compounding (Image 1)
// -----------------------------------------------------------------------------
function calcAssetPlanning() {
  const initialInput = document.getElementById("plan-initial-slider");
  const sipInput = document.getElementById("plan-sip-slider");
  const cagrInput = document.getElementById("plan-cagr-slider");
  const yearsInput = document.getElementById("plan-years-slider");

  if (!initialInput || !sipInput || !cagrInput || !yearsInput) return;

  const initialLump = parseFloat(initialInput.value) || 10000000;
  const monthlySip = parseFloat(sipInput.value) || 100000;
  const yearlySip = monthlySip * 12;
  const cagr = parseFloat(cagrInput.value) || 14.0;
  const totalYears = parseInt(yearsInput.value) || 10;

  // Update badge labels
  const initBadge = document.getElementById("plan-initial-val");
  const sipBadge = document.getElementById("plan-sip-val");
  const cagrBadge = document.getElementById("plan-cagr-val");
  const yearsBadge = document.getElementById("plan-years-val");

  if (initBadge) initBadge.innerText = formatINR(initialLump);
  if (sipBadge) sipBadge.innerText = formatINR(monthlySip) + " / mo (" + formatINR(yearlySip) + "/yr)";
  if (cagrBadge) cagrBadge.innerText = cagr.toFixed(1) + "%";
  if (yearsBadge) yearsBadge.innerText = totalYears + " Years";

  // Simulate year-by-year compounding matching Image 1: Final = Prev * (1 + r) + Yearly_SIP
  let balance = initialLump;
  let totalInvested = initialLump;
  const milestoneMap = {};

  for (let yr = 1; yr <= Math.max(totalYears, 20); yr++) {
    balance = balance * (1 + (cagr / 100)) + yearlySip;
    totalInvested += yearlySip;
    milestoneMap[yr] = {
      invested: totalInvested,
      corpus: balance,
      gain: balance - totalInvested,
      pctGain: Math.round(((balance - totalInvested) / totalInvested) * 100)
    };
  }

  const curMilestone = milestoneMap[totalYears] || milestoneMap[10];
  const invEl = document.getElementById("plan-res-invested");
  const corpusEl = document.getElementById("plan-res-corpus");
  const gainEl = document.getElementById("plan-res-gain");
  const multEl = document.getElementById("plan-res-mult");

  if (invEl) invEl.innerText = formatINR(curMilestone.invested);
  if (corpusEl) corpusEl.innerText = formatINR(curMilestone.corpus);
  if (gainEl) gainEl.innerText = "+" + formatINR(curMilestone.gain) + " (" + curMilestone.pctGain + "%)";
  if (multEl) multEl.innerText = (curMilestone.corpus / curMilestone.invested).toFixed(2) + "×";

  // Update 5-yr, 10-yr, 15-yr, 20-yr milestone badges
  const m5 = milestoneMap[5];
  const m10 = milestoneMap[10];
  const m15 = milestoneMap[15];
  const m20 = milestoneMap[20];

  const m5El = document.getElementById("plan-m5-val");
  const m10El = document.getElementById("plan-m10-val");
  const m15El = document.getElementById("plan-m15-val");
  const m20El = document.getElementById("plan-m20-val");

  if (m5El && m5) m5El.innerText = formatINR(m5.corpus) + " (+" + m5.pctGain + "%)";
  if (m10El && m10) m10El.innerText = formatINR(m10.corpus) + " (+" + m10.pctGain + "%)";
  if (m15El && m15) m15El.innerText = formatINR(m15.corpus) + " (+" + m15.pctGain + "%)";
  if (m20El && m20) m20El.innerText = formatINR(m20.corpus) + " (+" + m20.pctGain + "%)";
}

// -----------------------------------------------------------------------------
// Calculator 2: SWP & Retirement Runway Simulator (Systematic Withdrawal Plan)
// -----------------------------------------------------------------------------
function calcSWP() {
  const corpusInput = document.getElementById("swp-corpus-slider");
  const monthlyInput = document.getElementById("swp-monthly-slider");
  const cagrInput = document.getElementById("swp-cagr-slider");
  const yearsInput = document.getElementById("swp-years-slider");
  const inflationCheck = document.getElementById("swp-inflation-toggle");

  if (!corpusInput || !monthlyInput || !cagrInput || !yearsInput) return;

  const corpus = parseFloat(corpusInput.value) || 25000000;
  const initialMonthly = parseFloat(monthlyInput.value) || 100000;
  const cagr = parseFloat(cagrInput.value) || 10.5;
  const years = parseInt(yearsInput.value) || 25;
  const hasInflation = inflationCheck ? inflationCheck.checked : true;
  const inflationRate = hasInflation ? 0.06 : 0.0;

  // Update badge labels
  const corpusBadge = document.getElementById("swp-corpus-val");
  const monthlyBadge = document.getElementById("swp-monthly-val");
  const cagrBadge = document.getElementById("swp-cagr-val");
  const yearsBadge = document.getElementById("swp-years-val");

  if (corpusBadge) corpusBadge.innerText = formatINR(corpus);
  if (monthlyBadge) monthlyBadge.innerText = formatINR(initialMonthly) + " / mo";
  if (cagrBadge) cagrBadge.innerText = cagr.toFixed(1) + "%";
  if (yearsBadge) yearsBadge.innerText = years + " Years";

  // Safe Withdrawal Rate (SWR)
  const annualWithdrawal = initialMonthly * 12;
  const swr = (annualWithdrawal / corpus) * 100;
  const swrBadge = document.getElementById("swp-res-swr");
  const swrStatus = document.getElementById("swp-res-status");

  if (swrBadge) swrBadge.innerText = swr.toFixed(2) + "%";

  if (swrStatus) {
    if (swr <= 5.0) {
      swrStatus.innerHTML = '<span style="color:var(--accent-emerald);">● Perpetual Sovereign Engine (SWR ≤ 5%)</span>';
    } else if (swr <= 7.0) {
      swrStatus.innerHTML = '<span style="color:var(--accent-amber);">◐ Balanced Consumption (20-30 Yrs Runway)</span>';
    } else {
      swrStatus.innerHTML = '<span style="color:#ef4444;">▲ High Depletion Risk (SWR > 7%)</span>';
    }
  }

  // Month-by-month simulation
  let balance = corpus;
  let totalWithdrawn = 0;
  let exhaustedMonth = null;
  let curMonthly = initialMonthly;
  const monthlyReturn = Math.pow(1 + (cagr / 100), 1 / 12) - 1;

  for (let m = 1; m <= years * 12; m++) {
    if (balance <= 0) {
      if (exhaustedMonth === null) exhaustedMonth = m;
      break;
    }
    // Growth first, then withdrawal
    balance = balance * (1 + monthlyReturn);
    balance -= curMonthly;
    totalWithdrawn += curMonthly;

    if (m % 12 === 0 && hasInflation) {
      curMonthly *= (1 + inflationRate);
    }
  }

  const withdrawnEl = document.getElementById("swp-res-withdrawn");
  const balanceEl = document.getElementById("swp-res-balance");
  const longevityEl = document.getElementById("swp-res-longevity");

  if (withdrawnEl) withdrawnEl.innerText = formatINR(totalWithdrawn);

  if (balanceEl) {
    if (balance > 0) {
      balanceEl.innerText = formatINR(balance);
      balanceEl.style.color = "var(--gold-light)";
    } else {
      balanceEl.innerText = "₹0 (Depleted)";
      balanceEl.style.color = "#ef4444";
    }
  }

  if (longevityEl) {
    if (exhaustedMonth === null) {
      longevityEl.innerText = "Perpetual (" + years + "+ Yrs)";
      longevityEl.style.color = "var(--accent-emerald)";
    } else {
      const exhYears = (exhaustedMonth / 12).toFixed(1);
      longevityEl.innerText = "Exhausts in " + exhYears + " Yrs";
      longevityEl.style.color = "#ef4444";
    }
  }
}

// -----------------------------------------------------------------------------
// Calculator 3: Pre-Tax vs Post-Tax Returns & Annual Tax Drag (Image 4)
// -----------------------------------------------------------------------------
function calcTaxDrag() {
  const capInput = document.getElementById("tax-capital-slider");
  const eqAllocInput = document.getElementById("tax-eq-alloc");
  const debtAllocInput = document.getElementById("tax-debt-alloc");
  const altsAllocInput = document.getElementById("tax-alts-alloc");
  const liqAllocInput = document.getElementById("tax-liq-alloc");

  if (!capInput || !eqAllocInput || !debtAllocInput || !altsAllocInput || !liqAllocInput) return;

  const capital = parseFloat(capInput.value) || 20000000;
  const wEq = parseFloat(eqAllocInput.value) || 50.0;
  const wDebt = parseFloat(debtAllocInput.value) || 10.0;
  const wAlts = parseFloat(altsAllocInput.value) || 25.0;
  const wLiq = parseFloat(liqAllocInput.value) || 15.0;

  // Normalized weights
  const totalW = (wEq + wDebt + wAlts + wLiq) || 100;
  const pEq = wEq / totalW;
  const pDebt = wDebt / totalW;
  const pAlts = wAlts / totalW;
  const pLiq = wLiq / totalW;

  // Pre-tax and Post-tax rates matching Image 4
  const preEq = 12.00, postEq = 10.20;     // 12.5% LTCG + STT haircut
  const preDebt = 10.00, postDebt = 7.00;   // 30% slab rate
  const preAlts = 12.00, postAlts = 9.36;   // 22% blended tax
  const preLiq = 8.00, postLiq = 5.60;      // 30% slab rate

  const capBadge = document.getElementById("tax-capital-val");
  if (capBadge) capBadge.innerText = formatINR(capital);

  // Blended rates
  const blendedPre = (pEq * preEq) + (pDebt * preDebt) + (pAlts * preAlts) + (pLiq * preLiq);
  const blendedPost = (pEq * postEq) + (pDebt * postDebt) + (pAlts * postAlts) + (pLiq * postLiq);
  const taxDragPct = blendedPre - blendedPost;
  const annualBleedInr = capital * (taxDragPct / 100);

  // 10-year compounding drag calculation
  const fvPre = capital * Math.pow(1 + (blendedPre / 100), 10);
  const fvPost = capital * Math.pow(1 + (blendedPost / 100), 10);
  const wealthLost10Yr = fvPre - fvPost;

  const preEl = document.getElementById("tax-res-pre");
  const postEl = document.getElementById("tax-res-post");
  const dragEl = document.getElementById("tax-res-drag");
  const bleedEl = document.getElementById("tax-res-bleed");
  const loss10El = document.getElementById("tax-res-loss10");

  if (preEl) preEl.innerText = blendedPre.toFixed(2) + "%";
  if (postEl) postEl.innerText = blendedPost.toFixed(2) + "%";
  if (dragEl) dragEl.innerText = "-" + taxDragPct.toFixed(2) + "% / yr";
  if (bleedEl) bleedEl.innerText = "-" + formatINR(annualBleedInr) + " / yr";
  if (loss10El) loss10El.innerText = "-" + formatINR(wealthLost10Yr);
}

// -----------------------------------------------------------------------------
// Calculator 4: Fixed Income & Debt Fund Net YTM Analyzer (Image 2)
// -----------------------------------------------------------------------------
function calcDebtYTM() {
  const capInput = document.getElementById("debt-capital-slider");
  const grossInput = document.getElementById("debt-gross-slider");
  const expInput = document.getElementById("debt-exp-slider");

  if (!capInput || !grossInput || !expInput) return;

  const capital = parseFloat(capInput.value) || 10000000;
  const grossYtm = parseFloat(grossInput.value) || 7.12;
  const expenseRatio = parseFloat(expInput.value) || 0.70;

  const capBadge = document.getElementById("debt-capital-val");
  const grossBadge = document.getElementById("debt-gross-val");
  const expBadge = document.getElementById("debt-exp-val");

  if (capBadge) capBadge.innerText = formatINR(capital);
  if (grossBadge) grossBadge.innerText = grossYtm.toFixed(2) + "%";
  if (expBadge) expBadge.innerText = expenseRatio.toFixed(2) + "%";

  const netYtm = Math.max(0, grossYtm - expenseRatio);
  const netAnnualIncome = capital * (netYtm / 100);
  const feeBleedAnnual = capital * (expenseRatio / 100);

  // Bank FD benchmark at 7.00% gross -> 4.90% net post-30% tax
  const bankFdNet = capital * 0.049;
  const deltaVsFd = netAnnualIncome - bankFdNet;

  const netYtmEl = document.getElementById("debt-res-netytm");
  const netIncEl = document.getElementById("debt-res-income");
  const feeBleedEl = document.getElementById("debt-res-bleed");
  const deltaFdEl = document.getElementById("debt-res-deltafd");

  if (netYtmEl) netYtmEl.innerText = netYtm.toFixed(2) + "%";
  if (netIncEl) netIncEl.innerText = formatINR(netAnnualIncome);
  if (feeBleedEl) feeBleedEl.innerText = formatINR(feeBleedAnnual);
  if (deltaFdEl) {
    if (deltaVsFd >= 0) {
      deltaFdEl.innerText = "+" + formatINR(deltaVsFd) + " vs Bank FD";
      deltaFdEl.style.color = "var(--accent-emerald)";
    } else {
      deltaFdEl.innerText = formatINR(deltaVsFd) + " vs Bank FD";
      deltaFdEl.style.color = "#f87171";
    }
  }
}

function setDebtFundPreset(fundName, gross, exp) {
  const grossInput = document.getElementById("debt-gross-slider");
  const expInput = document.getElementById("debt-exp-slider");
  const nameLabel = document.getElementById("debt-preset-label");

  if (grossInput) grossInput.value = gross;
  if (expInput) expInput.value = exp;
  if (nameLabel) nameLabel.innerText = "Loaded: " + fundName;
  calcDebtYTM();
}

// -----------------------------------------------------------------------------
// Calculator 5: HNI Total Wealth & Asset Allocation Consolidator (Image 3)
// -----------------------------------------------------------------------------
function calcFamilyOfficeWealth() {
  const eqInput = document.getElementById("fo-equity-input");
  const debtInput = document.getElementById("fo-debt-input");
  const altsInput = document.getElementById("fo-alts-input");
  const reInput = document.getElementById("fo-re-input");

  if (!eqInput || !debtInput || !altsInput || !reInput) return;

  const equityVal = parseFloat(eqInput.value) || 132800000;
  const debtVal = parseFloat(debtInput.value) || 73800000;
  const altsVal = parseFloat(altsInput.value) || 34400000;
  const reVal = parseFloat(reInput.value) || 334000000;

  const totalWealth = equityVal + debtVal + altsVal + reVal;
  if (totalWealth <= 0) return;

  const pEq = Math.round((equityVal / totalWealth) * 100);
  const pDebt = Math.round((debtVal / totalWealth) * 100);
  const pAlts = Math.round((altsVal / totalWealth) * 100);
  const pRe = 100 - (pEq + pDebt + pAlts);

  const liquidWealth = equityVal + debtVal + altsVal;
  const illiquidWealth = reVal;
  const liquidPct = Math.round((liquidWealth / totalWealth) * 100);
  const illiquidPct = 100 - liquidPct;

  const totalEl = document.getElementById("fo-res-total");
  const liquidEl = document.getElementById("fo-res-liquid");
  const illiquidEl = document.getElementById("fo-res-illiquid");
  const healthEl = document.getElementById("fo-res-health");

  if (totalEl) totalEl.innerText = formatINR(totalWealth);
  if (liquidEl) liquidEl.innerText = formatINR(liquidWealth) + " (" + liquidPct + "%)";
  if (illiquidEl) illiquidEl.innerText = formatINR(illiquidWealth) + " (" + illiquidPct + "%)";

  if (healthEl) {
    if (liquidPct >= 40) {
      healthEl.innerHTML = '<span style="color:var(--accent-emerald);">● Optimal Liquidity Architecture (Liquid ≥ 40%)</span>';
    } else if (liquidPct >= 25) {
      healthEl.innerHTML = '<span style="color:var(--accent-amber);">◐ Moderate Illiquid Concentration (' + illiquidPct + '% in Real Estate)</span>';
    } else {
      healthEl.innerHTML = '<span style="color:#ef4444;">▲ High Illiquid Trap (<25% Liquid)</span>';
    }
  }

  // Update meter bar segments
  const segEq = document.getElementById("fo-meter-eq");
  const segDebt = document.getElementById("fo-meter-debt");
  const segAlts = document.getElementById("fo-meter-alts");
  const segRe = document.getElementById("fo-meter-re");

  if (segEq) segEq.style.width = pEq + "%";
  if (segDebt) segDebt.style.width = pDebt + "%";
  if (segAlts) segAlts.style.width = pAlts + "%";
  if (segRe) segRe.style.width = pRe + "%";

  // Update legend labels
  const legEq = document.getElementById("fo-leg-eq");
  const legDebt = document.getElementById("fo-leg-debt");
  const legAlts = document.getElementById("fo-leg-alts");
  const legRe = document.getElementById("fo-leg-re");

  if (legEq) legEq.innerText = "Equity " + pEq + "%";
  if (legDebt) legDebt.innerText = "Debt " + pDebt + "%";
  if (legAlts) legAlts.innerText = "Alternatives " + pAlts + "%";
  if (legRe) legRe.innerText = "Real Estate " + pRe + "%";
}

// Call all calculator initializers on DOM load
document.addEventListener("DOMContentLoaded", () => {
  calcAssetPlanning();
  calcSWP();
  calcTaxDrag();
  calcDebtYTM();
  calcFamilyOfficeWealth();
});

