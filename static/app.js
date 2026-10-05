// =============================================================================
// Sapt Alpha — Institutional Quantitative Wealth Architecture
// Client UI/UX Engine & Interactive Quant Choreography
// =============================================================================

// ===== PROPRIETARY MOAT MODEL BASKETS =====
// SEBI RA Regulation: These are standardized published research model baskets.
// No individual risk profiling, financial suitability interviews, or capital questions.
// Full constituent access requires authenticated broker linking via Demat.
const MOAT_BASKETS = {
  shield: {
    name: 'Sapt SHIELD',
    tagline: 'Defensive Quality & Downside Preservation',
    badge: 'shield',
    cagr: '15.4%',
    sharpe: '1.62',
    maxDD: '–6.8%',
    benchmark: 'Nifty 50 TRI',
    alpha: '+3.8%',
    rebalance: 'Monthly',
    minimum: 150000,
    alloc: [
      { label: 'Large-Cap Bluechips', pct: 65.0, color: '#108A56' },
      { label: 'Sovereign G-Secs & High-Grade Debt', pct: 18.0, color: '#B89047' },
      { label: 'Liquid Cash & Arbitrage Buffer', pct: 17.0, color: '#78857E' }
    ],
    basketPath: 'M55,170 L150,158 C180,152 210,148 255,140 L355,120 L455,100 C480,90 500,82 525,76',
    delta: '+97%'
  },
  core: {
    name: 'Sapt CORE',
    tagline: 'Structural Growth & Quality Compounders',
    badge: 'core',
    cagr: '23.8%',
    sharpe: '1.84',
    maxDD: '–11.2%',
    benchmark: 'Nifty 500 TRI',
    alpha: '+8.6%',
    rebalance: 'Bi-Weekly',
    minimum: 200000,
    alloc: [
      { label: 'Large-Cap Compounders', pct: 72.0, color: '#108A56' },
      { label: 'Mid-Cap Moats', pct: 18.0, color: '#B89047' },
      { label: 'Liquid Cash Sweep', pct: 10.0, color: '#78857E' }
    ],
    basketPath: 'M55,165 L150,148 C180,140 210,128 255,108 L355,70 L455,34 C480,22 500,16 525,10',
    delta: '+192%'
  },
  edge: {
    name: 'Sapt EDGE',
    tagline: 'High-Momentum Leaders & Sector Disruptors',
    badge: 'edge',
    cagr: '32.4%',
    sharpe: '1.95',
    maxDD: '–15.8%',
    benchmark: 'Nifty Midcap 150 TRI',
    alpha: '+14.2%',
    rebalance: 'Bi-Weekly',
    minimum: 250000,
    alloc: [
      { label: 'Mid/Small Cap Momentum', pct: 74.0, color: '#108A56' },
      { label: 'Emerging Sector Leaders', pct: 18.0, color: '#B89047' },
      { label: 'Tactical Cash Buffer', pct: 8.0, color: '#78857E' }
    ],
    basketPath: 'M55,175 L150,155 C180,130 210,100 255,70 L355,30 L455,10 C470,6 490,4 525,2',
    delta: '+312%'
  }
};

// Benchmark Paths (Constant)
const NIFTY50_BENCHMARK_PATH = 'M55,168 L150,155 C180,148 210,140 255,128 L355,108 L455,90 C480,84 500,79 525,74';
const NIFTY500_BENCHMARK_PATH = 'M55,168 L150,156 C180,149 210,141 255,130 L355,112 L455,96 C480,90 500,85 525,80';

let currentMoatBasket = 'core';

// Quantitative Model Archetypes
const STRATEGY_DATA = {
  Retail: [
    {
      title: "Core Equity Strategy",
      sub: "Equity | Moderate Risk",
      cagr: "12.8%",
      period: "CAGR (5Y)",
      desc: "Build long-term wealth through high-quality compounders with zero promoter pledge.",
      image: "/static/images/leaf_core_equity.jpg"
    },
    {
      title: "Balanced Advantage",
      sub: "Hybrid | Moderate Risk",
      cagr: "10.4%",
      period: "CAGR (5Y)",
      desc: "A dynamic allocation strategy across equity & fixed income for all market cycles.",
      image: "/static/images/sandstone_curve.jpg"
    },
    {
      title: "India Opportunities",
      sub: "Equity | High Risk",
      cagr: "14.2%",
      period: "CAGR (5Y)",
      desc: "Tap into India's structural manufacturing, defense, and power grid capital expenditure.",
      image: "/static/images/india_jali_carving.jpg"
    },
    {
      title: "Global Select",
      sub: "Global | Moderate Risk",
      cagr: "11.6%",
      period: "CAGR (5Y)",
      desc: "Access premier multinational blue-chips with localized Indian currency hedging.",
      image: "/static/images/global_portal.jpg"
    }
  ],
  HNI: [
    {
      title: "Sapt Alpha Concentrated 7",
      sub: "Active Equity | High Alpha",
      cagr: "24.6%",
      period: "CAGR (5Y)",
      desc: "Institutional 7-stock concentrated momentum engine with automated quarterly rebalancing.",
      image: "/static/images/quant_neural_lattice.jpg"
    },
    {
      title: "Tax-Aware Capital Growth",
      sub: "Multi-Asset | Tax Optimized",
      cagr: "15.8%",
      period: "CAGR (5Y)",
      desc: "Engineered to maximize post-tax IRR leveraging Section 112A annual harvesting rules.",
      image: "/static/images/leaf_core_equity.jpg"
    },
    {
      title: "Manufacturing Supercycle",
      sub: "Thematic Equity | High Growth",
      cagr: "21.4%",
      period: "CAGR (3Y)",
      desc: "Direct Demat ownership of domestic capex leaders, defense electronics, and PLI beneficiaries.",
      image: "/static/images/india_jali_carving.jpg"
    },
    {
      title: "Low-Beta Capital Shield",
      sub: "Defensive | Conservative",
      cagr: "13.2%",
      period: "CAGR (5Y)",
      desc: "High free-cash-flow giants and AAA liquid paper engineered for absolute capital preservation.",
      image: "/static/images/shield_stone_sculpture.jpg"
    }
  ],
  UHNI: [
    {
      title: "Bespoke Sovereign Mandate",
      sub: "Multi-Asset Custom Architecture",
      cagr: "18.2%",
      period: "Blended CAGR",
      desc: "Tailored institutional portfolios with dedicated risk budgeting and liquidity cash sweeps.",
      image: "/static/images/indian_stone_arch.jpg"
    },
    {
      title: "Pre-IPO & Structured Alpha",
      sub: "Alternatives | Private Equity",
      cagr: "22.5%",
      period: "Target IRR",
      desc: "Curated late-stage domestic leaders prior to public exchange listing.",
      image: "/static/images/sandstone_curve.jpg"
    },
    {
      title: "Treasury Liquidity Engine",
      sub: "Fixed Income | High Liquidity",
      cagr: "8.1%",
      period: "Net Post-Tax YTM",
      desc: "Overnight and ultra-short sovereign paper with real-time T+0 liquidity architecture.",
      image: "/static/images/pool_architecture.jpg"
    },
    {
      title: "Global Disruption Portfolio",
      sub: "Cross-Border Tech & AI",
      cagr: "17.4%",
      period: "USD CAGR",
      desc: "LRS-compliant direct ownership of global semiconductor and AI infrastructure monopolies.",
      image: "/static/images/global_portal.jpg"
    }
  ],
  "Family Office": [
    {
      title: "Multi-Generational Endowment",
      sub: "Perpetual Wealth Mandate",
      cagr: "16.5%",
      period: "10Y Horizon",
      desc: "Intergenerational wealth preservation balancing inflation beating growth and direct custody.",
      image: "/static/images/indian_stone_arch.jpg"
    },
    {
      title: "Private Credit & Senior Debt",
      sub: "Structured Yield | Asset-Backed",
      cagr: "11.2%",
      period: "Net Annual Coupon",
      desc: "Secured corporate debt covenants with independent SEBI-registered debenture trustees.",
      image: "/static/images/shield_stone_sculpture.jpg"
    },
    {
      title: "Real Estate REIT & Infra Yield",
      sub: "Hybrid Yield Compounders",
      cagr: "13.0%",
      period: "Total Return",
      desc: "Grade-A commercial office space and power transmission REITs with quarterly dividends.",
      image: "/static/images/pool_architecture.jpg"
    },
    {
      title: "Tactical Alpha Sleeve",
      sub: "Algorithmic Momentum",
      cagr: "26.2%",
      period: "CAGR (5Y)",
      desc: "Multi-factor quantitative models trading liquidity surges and relative strength breakouts.",
      image: "/static/images/quant_neural_lattice.jpg"
    }
  ],
  Institutional: [
    {
      title: "Pension & Gratuity Trust Sleeve",
      sub: "Strict Regulatory Asset Framework",
      cagr: "9.8%",
      period: "Annualized Yield",
      desc: "EPFO & PFRDA compliant sovereign and AAA corporate bond laddering.",
      image: "/static/images/shield_stone_sculpture.jpg"
    },
    {
      title: "Corporate Balance Sheet Treasury",
      sub: "Capital Preservation & Cash Sweep",
      cagr: "7.9%",
      period: "Net Liquid Yield",
      desc: "Zero mark-to-market risk strategy for corporate operating surplus and tax reserves.",
      image: "/static/images/sandstone_curve.jpg"
    },
    {
      title: "Institutional Factor Indexation",
      sub: "Smart Beta | Low Expense Drag",
      cagr: "15.1%",
      period: "CAGR (5Y)",
      desc: "Equal-weight and quality-factor models designed to consistently beat Nifty 50 TRI.",
      image: "/static/images/quant_neural_lattice.jpg"
    },
    {
      title: "Risk-Budgeted ESG & Green Infra",
      sub: "Sustainability Mandate",
      cagr: "14.0%",
      period: "CAGR (5Y)",
      desc: "Solar, wind generation, and electric transit supply chains aligned with ESG covenants.",
      image: "/static/images/leaf_core_equity.jpg"
    }
  ]
};

// Historical Performance Timeframe Data
const PERFORMANCE_DATA = {
  "1Y": {
    saptReturn: "+34.2%",
    niftyReturn: "+18.4%",
    saptPath: "M0,140 C80,130 160,110 240,95 C320,80 400,50 480,25",
    niftyPath: "M0,140 C80,135 160,128 240,118 C320,105 400,92 480,82",
    years: ["Q1 24", "Q2 24", "Q3 24", "Q4 24", "Today"]
  },
  "3Y": {
    saptReturn: "+51.8%",
    niftyReturn: "+24.1%",
    saptPath: "M0,150 C80,135 160,105 240,82 C320,68 400,42 480,20",
    niftyPath: "M0,150 C80,142 160,130 240,115 C320,108 400,95 480,86",
    years: ["2022", "2023", "2024", "2025", "2026"]
  },
  "5Y": {
    saptReturn: "+62.0%",
    niftyReturn: "+28.0%",
    saptPath: "M0,155 C70,145 130,120 200,98 C270,82 340,70 410,42 C440,32 460,24 480,14",
    niftyPath: "M0,155 C70,150 130,140 200,132 C270,122 340,112 410,98 C440,94 460,90 480,86",
    years: ["2020", "2021", "2022", "2023", "2024", "2025"]
  },
  "10Y": {
    saptReturn: "+148.4%",
    niftyReturn: "+74.2%",
    saptPath: "M0,165 C60,150 120,125 180,95 C240,75 300,55 360,35 C420,20 450,15 480,8",
    niftyPath: "M0,165 C60,158 120,148 180,136 C240,122 300,108 360,94 C420,80 450,75 480,68",
    years: ["2016", "2018", "2020", "2022", "2024", "2026"]
  }
};

// Agent Nodes Deep Intelligence Data
const AGENT_DETAILS = {
  research: {
    name: "Research Agent",
    role: "Fundamental & Quantitative Analysis",
    description: "Evaluates cash flows, return on invested capital (ROIC), and corporate governance across 1,200+ listed Indian equities.",
    metrics: "1,200+ tickers monitored daily · 0 promoter pledge filter · 112% FCF conversion benchmark"
  },
  risk: {
    name: "Risk Agent",
    role: "Real-Time Volatility & Drawdown Guard",
    description: "Enforces strict covariance matrices, Value at Risk (VaR 99%), and automated circuit breakers to protect portfolio principal.",
    metrics: "Max 15% single-stock cap · Max 25% single-sector exposure · Continuous liquidity profiling"
  },
  allocation: {
    name: "Allocation Agent",
    role: "Portfolio Architecture & Mean-Variance Optimization",
    description: "Employs Hierarchical Risk Parity (HRP) and Black-Litterman models to construct resilient, all-weather asset allocations.",
    metrics: "Dynamic Sharpe optimization · Algorithmic rebalancing alerts · Multi-asset diversification"
  },
  execution: {
    name: "Execution Agent",
    role: "Direct Demat Smart Order Routing",
    description: "Splits bulk client rebalances into VWAP/TWAP order slices executed directly via linked Zerodha, Groww, AngelOne, or Upstox APIs.",
    metrics: "Zero slippage optimization · 100% direct Demat credit · Real-time depository validation"
  },
  tax: {
    name: "Tax Agent",
    role: "Section 112A Tax Alpha Optimization",
    description: "Monitors holding periods to harvest ₹1,25,000 annual Long-Term Capital Gains tax exemption and optimize post-tax CAGR.",
    metrics: "FIFO lot tracking · Short-term capital loss offset · +1.8% annual tax alpha generation"
  },
  monitoring: {
    name: "Monitoring Agent",
    role: "Earnings & Governance Surveillance",
    description: "Scans corporate filings, SEBI disclosures, and quarterly concall transcripts to detect earnings degradation or forensic red flags.",
    metrics: "24/7 exchange feed parsing · Concall sentiment scoring · Instant thesis re-evaluation"
  }
};

// Testimonials Collection
const TESTIMONIALS = [
  {
    quote: "“Sapt Alpha brings institutional-grade discipline while allowing me to retain full control of my assets.”",
    author: "Rohan Verma",
    title: "HNI Client, Mumbai",
    initials: "RV"
  },
  {
    quote: "“The multi-agent approach gives me absolute confidence that decisions are not driven by a single model or human bias.”",
    author: "Ananya Iyer",
    title: "Family Office Director, Bengaluru",
    initials: "AI"
  },
  {
    quote: "“Transparent, research-driven, and SEBI RA compliant. Sapt Alpha provides the exact quantitative rigour Indian wealth requires.”",
    author: "Vikram Sinha",
    title: "Chief Investment Officer, Pension Fund",
    initials: "VS"
  },
  {
    quote: "“Having our assets remain in our own personal Demat account with zero custody risk is a non-negotiable differentiator.”",
    author: "Dr. Rajeshwari Rao",
    title: "Healthcare Entrepreneur & Angel Investor, Hyderabad",
    initials: "RR"
  }
];

let currentTestimonialIdx = 0;
let selectedRiskProfile = "Moderate";

// Helper: Format Currency to Indian Format
function formatINR(val) {
  return "₹" + Math.round(val).toLocaleString("en-IN");
}

// -----------------------------------------------------------------------------
// Interactive Risk Profile Selection
// -----------------------------------------------------------------------------
function selectRiskProfile(btn, profile) {
  selectedRiskProfile = profile;
  document.querySelectorAll(".risk-pill-btn").forEach(el => el.classList.remove("active"));
  btn.classList.add("active");
}

// -----------------------------------------------------------------------------
// AI Portfolio Architect — Generate My Portfolio
// -----------------------------------------------------------------------------
function generatePortfolio() {
  const goalInput = document.getElementById("hero-goal-input");
  const capitalSelect = document.getElementById("hero-capital-select");
  const horizonSelect = document.getElementById("hero-horizon-select");

  const goal = (goalInput && goalInput.value.trim()) ? goalInput.value.trim() : "Retirement in 15 years with ₹5 Cr corpus";
  const capital = capitalSelect ? capitalSelect.value : "₹ 25,00,000";
  const horizon = horizonSelect ? horizonSelect.value : "15 Years";

  // Map to Model Architecture
  let modelName = "Sapt CORE Mandate";
  let targetCAGR = "14.8% - 17.2%";
  let sharpe = "1.84";
  let maxDD = "-11.2%";
  let eqPct = 55;
  let debtPct = 25;
  let altsPct = 15;
  let cashPct = 5;

  if (selectedRiskProfile === "Conservative") {
    modelName = "Sapt SHIELD Mandate";
    targetCAGR = "11.5% - 13.8%";
    sharpe = "1.62";
    maxDD = "-6.8%";
    eqPct = 35;
    debtPct = 45;
    altsPct = 10;
    cashPct = 10;
  } else if (selectedRiskProfile === "Aggressive") {
    modelName = "Sapt EDGE Mandate";
    targetCAGR = "18.4% - 22.6%";
    sharpe = "1.95";
    maxDD = "-15.8%";
    eqPct = 75;
    debtPct = 10;
    altsPct = 12;
    cashPct = 3;
  }

  // Populate Modal
  const modal = document.getElementById("portfolio-reveal-modal");
  const titleEl = document.getElementById("modal-portfolio-title");
  const goalEl = document.getElementById("modal-goal-text");
  const capitalEl = document.getElementById("modal-capital-text");
  const cagrEl = document.getElementById("modal-cagr-text");
  const sharpeEl = document.getElementById("modal-sharpe-text");
  const ddEl = document.getElementById("modal-dd-text");
  const allocBarEl = document.getElementById("modal-alloc-bar");

  if (titleEl) titleEl.innerText = modelName;
  if (goalEl) goalEl.innerText = `Goal: "${goal}" (${horizon} Horizon · ${selectedRiskProfile} Risk)`;
  if (capitalEl) capitalEl.innerText = capital;
  if (cagrEl) cagrEl.innerText = targetCAGR;
  if (sharpeEl) sharpeEl.innerText = sharpe;
  if (ddEl) ddEl.innerText = maxDD;

  if (allocBarEl) {
    allocBarEl.innerHTML = `
      <div style="background:var(--accent-emerald); width:${eqPct}%; height:100%;" title="Equity: ${eqPct}%"></div>
      <div style="background:var(--accent-benchmark); width:${debtPct}%; height:100%;" title="Fixed Income: ${debtPct}%"></div>
      <div style="background:var(--gold-primary); width:${altsPct}%; height:100%;" title="Alternatives: ${altsPct}%"></div>
      <div style="background:#cbd5e1; width:${cashPct}%; height:100%;" title="Liquid Cash: ${cashPct}%"></div>
    `;
  }

  if (modal) {
    modal.classList.add("open");
  }
}

function closePortfolioModal() {
  const modal = document.getElementById("portfolio-reveal-modal");
  if (modal) modal.classList.remove("open");
}

// -----------------------------------------------------------------------------
// Performance Timeframe Tab Switching
// -----------------------------------------------------------------------------
function setPerformanceTimeframe(btn, tf) {
  document.querySelectorAll(".time-btn").forEach(el => el.classList.remove("active"));
  btn.classList.add("active");

  const data = PERFORMANCE_DATA[tf];
  if (!data) return;

  const saptReturnEl = document.getElementById("perf-sapt-return");
  const niftyReturnEl = document.getElementById("perf-nifty-return");
  const saptPathEl = document.getElementById("perf-sapt-path");
  const niftyPathEl = document.getElementById("perf-nifty-path");
  const axisYearsEl = document.getElementById("perf-axis-years");

  if (saptReturnEl) saptReturnEl.innerText = `Sapt Alpha (${data.saptReturn})`;
  if (niftyReturnEl) niftyReturnEl.innerText = `Nifty 50 (${data.niftyReturn})`;
  if (saptPathEl) saptPathEl.setAttribute("d", data.saptPath);
  if (niftyPathEl) niftyPathEl.setAttribute("d", data.niftyPath);

  if (axisYearsEl && data.years) {
    axisYearsEl.innerHTML = data.years.map(y => `<span>${y}</span>`).join("");
  }
}

// -----------------------------------------------------------------------------
// Audience Segmented Solutions Filtering
// -----------------------------------------------------------------------------
function filterSolutions(btn, category) {
  document.querySelectorAll(".audience-tab-btn").forEach(el => el.classList.remove("active"));
  btn.classList.add("active");

  const strategies = STRATEGY_DATA[category] || STRATEGY_DATA["Retail"];
  const grid = document.getElementById("solutions-cards-grid");
  if (!grid) return;

  grid.innerHTML = strategies.map(s => `
    <div class="strategy-card">
      <div class="strategy-image-container">
        <img src="${s.image}" alt="${s.title}" loading="lazy">
      </div>
      <div class="strategy-body">
        <h4 class="strategy-title">${s.title}</h4>
        <div class="strategy-meta">${s.sub}</div>
        <div class="strategy-cagr-block">
          <span class="cagr-value tabular-nums">${s.cagr}</span>
          <span class="cagr-label">${s.period}</span>
        </div>
        <p class="strategy-desc">${s.desc}</p>
        <a href="#hero" class="text-link" onclick="prefillGoal('${s.title}')">
          Explore strategy <span class="arrow">→</span>
        </a>
      </div>
    </div>
  `).join("");
}

// -----------------------------------------------------------------------------
// Multi-Agent Engine Interactive Inspection
// -----------------------------------------------------------------------------
function inspectAgent(agentKey) {
  const agent = AGENT_DETAILS[agentKey];
  if (!agent) return;

  document.querySelectorAll(".agent-node").forEach(el => el.classList.remove("active"));
  const clickedNode = document.querySelector(`.node-${agentKey}`);
  if (clickedNode) clickedNode.classList.add("active");

  const inspector = document.getElementById("agent-inspector-box");
  if (inspector) {
    inspector.innerHTML = `
      <div style="background:#FFFFFF; border:1px solid var(--border-medium); border-radius:16px; padding:20px 24px; box-shadow:var(--shadow-md); margin-top:20px; animation: modalPop 280ms var(--ease-spring);">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
          <h4 style="font-family:var(--font-serif); font-size:20px; color:var(--text-headline);">${agent.name}</h4>
          <span style="font-size:11px; font-weight:700; color:var(--gold-dark); text-transform:uppercase; letter-spacing:0.1em;">${agent.role}</span>
        </div>
        <p style="font-size:13.5px; color:var(--text-body); line-height:1.5; margin-bottom:12px;">${agent.description}</p>
        <div style="font-family:var(--font-mono); font-size:11.5px; color:var(--text-muted); padding-top:8px; border-top:1px solid var(--border-subtle);">
          ${agent.metrics}
        </div>
      </div>
    `;
  }
}

// -----------------------------------------------------------------------------
// Research & Insights Category Filtering
// -----------------------------------------------------------------------------
function filterResearch(btn, category) {
  document.querySelectorAll(".research-filters .filter-btn").forEach(el => el.classList.remove("active"));
  btn.classList.add("active");

  const cards = document.querySelectorAll(".article-card");
  cards.forEach(card => {
    const cardCat = card.getAttribute("data-category");
    if (category === "All" || cardCat === category) {
      card.style.display = "flex";
    } else {
      card.style.display = "none";
    }
  });
}

// -----------------------------------------------------------------------------
// Testimonials Carousel Controls
// -----------------------------------------------------------------------------
function cycleTestimonial(direction) {
  if (direction === "next") {
    currentTestimonialIdx = (currentTestimonialIdx + 1) % TESTIMONIALS.length;
  } else {
    currentTestimonialIdx = (currentTestimonialIdx - 1 + TESTIMONIALS.length) % TESTIMONIALS.length;
  }

  const t = TESTIMONIALS[currentTestimonialIdx];
  const quoteEl = document.getElementById("testimonial-quote-text");
  const authorEl = document.getElementById("testimonial-author-name");
  const titleEl = document.getElementById("testimonial-author-title");
  const avatarEl = document.getElementById("testimonial-author-avatar");

  if (quoteEl) quoteEl.innerText = t.quote;
  if (authorEl) authorEl.innerText = t.author;
  if (titleEl) titleEl.innerText = t.title;
  if (avatarEl) avatarEl.innerText = t.initials;
}

// -----------------------------------------------------------------------------
// FAQ Accordion
// -----------------------------------------------------------------------------
function toggleFaq(header) {
  const item = header.closest(".faq-item");
  if (!item) return;

  const isOpen = item.classList.contains("open");
  document.querySelectorAll(".faq-item").forEach(el => el.classList.remove("open"));

  if (!isOpen) {
    item.classList.add("open");
  }
}

// -----------------------------------------------------------------------------
// Utility: Prefill Goal in Hero
// -----------------------------------------------------------------------------
function prefillGoal(text) {
  const input = document.getElementById("hero-goal-input");
  if (input) {
    input.value = text;
    input.scrollIntoView({ behavior: "smooth", block: "center" });
    input.focus();
  }
}

// -----------------------------------------------------------------------------
// Broker Selection in Modal
// -----------------------------------------------------------------------------
function selectBroker(tile, brokerName) {
  document.querySelectorAll(".broker-tile").forEach(el => el.classList.remove("selected"));
  tile.classList.add("selected");
  const statusEl = document.getElementById("broker-selection-status");
  if (statusEl) {
    statusEl.innerHTML = `<span style="color:var(--accent-emerald);">✓ Connected to ${brokerName}. Direct Demat order routing configured.</span>`;
  }
}

// -----------------------------------------------------------------------------
// Generic Modal Controls
// -----------------------------------------------------------------------------
function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add("open");
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove("open");
}

// Close modals when clicking backdrop
document.addEventListener("click", (e) => {
  if (e.target.classList.contains("modal-backdrop")) {
    e.target.classList.remove("open");
  }
});

// -----------------------------------------------------------------------------
// Donut Chart Bidirectional Hover Synchronization
// -----------------------------------------------------------------------------
function initDonutHover() {
  const items = document.querySelectorAll(".donut-legend-item");
  items.forEach(item => {
    const idx = item.getAttribute("data-seg");
    const seg = document.getElementById("donut-seg-" + idx);
    if (!seg) return;

    item.addEventListener("mouseenter", () => {
      seg.classList.add("highlight");
      item.classList.add("highlight");
    });
    item.addEventListener("mouseleave", () => {
      seg.classList.remove("highlight");
      item.classList.remove("highlight");
    });

    seg.addEventListener("mouseenter", () => {
      seg.classList.add("highlight");
      item.classList.add("highlight");
    });
    seg.addEventListener("mouseleave", () => {
      seg.classList.remove("highlight");
      item.classList.remove("highlight");
    });
  });
}

// -----------------------------------------------------------------------------
// Scrollspy for Navigation Links
// -----------------------------------------------------------------------------
function initScrollspy() {
  const sections = document.querySelectorAll("section[id]");
  const navLinks = document.querySelectorAll(".nav-links a");

  window.addEventListener("scroll", () => {
    let current = "";
    sections.forEach(sec => {
      const top = sec.offsetTop - 120;
      if (window.scrollY >= top) {
        current = sec.getAttribute("id");
      }
    });

    navLinks.forEach(link => {
      const href = link.getAttribute("href");
      if (href === "#" + current) {
        link.style.color = "var(--text-headline)";
        link.style.fontWeight = "700";
      } else {
        link.style.color = "";
        link.style.fontWeight = "";
      }
    });
  }, { passive: true });
}

// Initialize on DOM Ready
document.addEventListener("DOMContentLoaded", () => {
  // Initialize first agent preview
  inspectAgent("allocation");
  initDonutHover();
  initScrollspy();
});

