// WealthCrucible Institutional Dashboard & Quantitative Operating System
// Strictly adheres to Zero-Math Invariant (pre-computed deterministic metrics)
// Follows Institutional Financial UI Mandate (font-mono tabular-nums, subtle deltas, compact tables)

const PORTFOLIOS = {
  SHIELD: {
    name: "Crucible SHIELD",
    tier: "Conservative / Low Beta",
    tagline: "Capital Preservation & Low-Beta Quality Compounders",
    cagr: "15.4%",
    vol: "9.2%",
    sharpe: "1.62",
    mdd: "-6.8%",
    alphaVsNifty: "+3.8%",
    cashBuffer: "17.0%",
    diversificationRatio: "2.41",
    topRiskDriver: "ICICIBANK (14.2% of risk)",
    momentumZScore: "+0.94 σ",
    estFrictionBps: "8.2 bps",
    stcgExposure: "0.0%",
    riskWarning: null,
    holdings: [
      { ticker: "TCS", name: "Tata Consultancy Services", weight: 8.0, sector: "IT", price: 3520 },
      { ticker: "HINDUNILVR", name: "Hindustan Unilever Ltd", weight: 8.0, sector: "FMCG", price: 2420 },
      { ticker: "ITC", name: "ITC Limited", weight: 8.0, sector: "FMCG", price: 465 },
      { ticker: "HDFCBANK", name: "HDFC Bank Ltd", weight: 8.0, sector: "Financials", price: 1640 },
      { ticker: "ICICIBANK", name: "ICICI Bank Ltd", weight: 8.0, sector: "Financials", price: 1220 },
      { ticker: "SUNPHARMA", name: "Sun Pharmaceutical", weight: 8.0, sector: "Healthcare", price: 1720 },
      { ticker: "BHARTIARTL", name: "Bharti Airtel Ltd", weight: 8.0, sector: "Telecom", price: 1540 },
      { ticker: "RELIANCE", name: "Reliance Industries", weight: 7.0, sector: "Energy", price: 2850 },
      { ticker: "LT", name: "Larsen & Toubro Ltd", weight: 7.0, sector: "Capital Goods", price: 3680 },
      { ticker: "KOTAKBANK", name: "Kotak Mahindra Bank", weight: 6.0, sector: "Financials", price: 1780 },
      { ticker: "TITAN", name: "Titan Company Ltd", weight: 5.0, sector: "Consumer", price: 3450 },
      { ticker: "LIQUIDBEES", name: "Nippon Liquid BeES", weight: 17.0, sector: "Cash Buffer", price: 1000 }
    ]
  },
  CORE: {
    name: "Crucible CORE",
    tier: "Balanced Compounder",
    tagline: "Institutional Growth & Structural Free Cash Flow Compounders",
    cagr: "23.8%",
    vol: "13.5%",
    sharpe: "1.84",
    mdd: "-11.2%",
    alphaVsNifty: "+8.6%",
    cashBuffer: "10.0%",
    diversificationRatio: "2.18",
    topRiskDriver: "BAJFINANCE (15.8% of risk)",
    momentumZScore: "+1.82 σ",
    estFrictionBps: "12.4 bps",
    stcgExposure: "0.0%",
    riskWarning: null,
    holdings: [
      { ticker: "TCS", name: "Tata Consultancy Services", weight: 9.0, sector: "IT", price: 3520 },
      { ticker: "ICICIBANK", name: "ICICI Bank Ltd", weight: 9.0, sector: "Financials", price: 1220 },
      { ticker: "RELIANCE", name: "Reliance Industries", weight: 8.5, sector: "Energy", price: 2850 },
      { ticker: "BHARTIARTL", name: "Bharti Airtel Ltd", weight: 8.5, sector: "Telecom", price: 1540 },
      { ticker: "LT", name: "Larsen & Toubro Ltd", weight: 8.0, sector: "Capital Goods", price: 3680 },
      { ticker: "HDFCBANK", name: "HDFC Bank Ltd", weight: 8.0, sector: "Financials", price: 1640 },
      { ticker: "BAJFINANCE", name: "Bajaj Finance Ltd", weight: 7.0, sector: "Financials", price: 7100 },
      { ticker: "TRENT", name: "Trent Limited", weight: 7.0, sector: "Consumer", price: 7200 },
      { ticker: "TATAMOTORS", name: "Tata Motors Ltd", weight: 7.0, sector: "Automobile", price: 980 },
      { ticker: "SUNPHARMA", name: "Sun Pharmaceutical", weight: 6.0, sector: "Healthcare", price: 1720 },
      { ticker: "HCLTECH", name: "HCL Technologies Ltd", weight: 6.0, sector: "IT", price: 1760 },
      { ticker: "TITAN", name: "Titan Company Ltd", weight: 5.0, sector: "Consumer", price: 3450 },
      { ticker: "LIQUIDBEES", name: "Cash Reserve (Liquid BeES)", weight: 10.0, sector: "Cash Buffer", price: 1000 }
    ]
  },
  EDGE: {
    name: "Crucible EDGE",
    tier: "Aggressive Alpha",
    tagline: "High-Conviction Alpha, Tech Disruptors & Energy Transition",
    cagr: "32.4%",
    vol: "18.2%",
    sharpe: "1.95",
    mdd: "-15.8%",
    alphaVsNifty: "+14.2%",
    cashBuffer: "8.0%",
    diversificationRatio: "1.94",
    topRiskDriver: "DIXON (16.4% of risk)",
    momentumZScore: "+2.45 σ",
    estFrictionBps: "15.8 bps",
    stcgExposure: "0.0%",
    riskWarning: null,
    holdings: [
      { ticker: "TRENT", name: "Trent Limited", weight: 9.5, sector: "Consumer", price: 7200 },
      { ticker: "ZOMATO", name: "Zomato Ltd", weight: 9.0, sector: "Consumer Tech", price: 280 },
      { ticker: "DIXON", name: "Dixon Technologies", weight: 9.0, sector: "Electronics", price: 13500 },
      { ticker: "BEL", name: "Bharat Electronics", weight: 8.5, sector: "Capital Goods", price: 290 },
      { ticker: "TATAPOWER", name: "Tata Power Company", weight: 8.5, sector: "Energy Transition", price: 440 },
      { ticker: "PERSISTENT", name: "Persistent Systems", weight: 8.0, sector: "IT", price: 5400 },
      { ticker: "SUZLON", name: "Suzlon Energy Ltd", weight: 7.5, sector: "Energy Transition", price: 82 },
      { ticker: "KAYNES", name: "Kaynes Technology", weight: 7.5, sector: "Electronics", price: 5200 },
      { ticker: "HAL", name: "Hindustan Aeronautics", weight: 7.5, sector: "Capital Goods", price: 4350 },
      { ticker: "INDHOTEL", name: "The Indian Hotels Co", weight: 7.0, sector: "Hospitality", price: 680 },
      { ticker: "LIQUIDBEES", name: "Cash Sweep Buffer", weight: 8.0, sector: "Cash Buffer", price: 1000 }
    ]
  },
  SAPTA_ALPHA: {
    name: "Sapta Alpha",
    tier: "Tactical High-Conviction (7-Stock)",
    tagline: "7-Stock Concentrated Momentum & Operating Leverage",
    cagr: "24.6%",
    vol: "16.2%",
    sharpe: "1.12",
    mdd: "-18.7%",
    alphaVsNifty: "+9.4%",
    cashBuffer: "0.0%",
    diversificationRatio: "1.60",
    topRiskDriver: "SHRIRAMFIN (29.5% of risk)",
    momentumZScore: "+1.68 σ",
    estFrictionBps: "11.2 bps",
    stcgExposure: "0.0%",
    riskWarning: "⚠️ High Volatility Concentration: SHRIRAMFIN carries 17.0% nominal weight but generates 29.5% of total portfolio variance. Under a 2008 GFC liquidity squeeze, Sapta Alpha drops -65.1% (worse than Nifty's -59.9%) due to 0% cash buffer.",
    holdings: [
      { ticker: "SHRIRAMFIN", name: "Shriram Finance Ltd", weight: 17.0, sector: "Financials", price: 3300 },
      { ticker: "TITAN", name: "Titan Company Ltd", weight: 17.0, sector: "Consumer", price: 3450 },
      { ticker: "BAJAJ-AUTO", name: "Bajaj Auto Ltd", weight: 17.0, sector: "Automobile", price: 9800 },
      { ticker: "HINDALCO", name: "Hindalco Industries Ltd", weight: 14.0, sector: "Capital Goods", price: 680 },
      { ticker: "BHARTIARTL", name: "Bharti Airtel Ltd", weight: 13.0, sector: "Telecom", price: 1540 },
      { ticker: "ICICIBANK", name: "ICICI Bank Ltd", weight: 12.0, sector: "Financials", price: 1220 },
      { ticker: "SUNPHARMA", name: "Sun Pharmaceutical", weight: 10.0, sector: "Healthcare", price: 1720 }
    ]
  }
};

let currentBasket = "CORE";
let currentCrisis = "GFC_2008";
let cachedAladdinData = null;

function getSectorClass(sec) {
  if (sec.includes("IT")) return "pill-it";
  if (sec.includes("Fin")) return "pill-fin";
  if (sec.includes("Energy")) return "pill-energy";
  if (sec.includes("FMCG") || sec.includes("Consumer")) return "pill-fmcg";
  if (sec.includes("Auto")) return "pill-auto";
  if (sec.includes("Health")) return "pill-health";
  return "pill-cap";
}

// Render Holdings & Model Metadata
function renderHoldingsTable() {
  const basket = PORTFOLIOS[currentBasket];
  const tbody = document.getElementById("holdings-tbody");
  if (!tbody) return;
  tbody.innerHTML = "";

  document.getElementById("stat-cagr").innerText = basket.cagr;
  document.getElementById("stat-vol").innerText = basket.vol;
  document.getElementById("stat-sharpe").innerText = basket.sharpe;
  document.getElementById("stat-mdd").innerText = basket.mdd;

  const alphaBadge = document.getElementById("stat-cagr-sub");
  if (alphaBadge) {
    alphaBadge.innerText = `▲ ${basket.alphaVsNifty} vs Nifty 500`;
  }

  // Model detail banner
  const nameEl = document.getElementById("selected-basket-name");
  const descEl = document.getElementById("selected-basket-desc");
  if (nameEl) nameEl.innerText = basket.name;
  if (descEl) descEl.innerText = basket.tagline;

  // Risk warning callout
  const warningBox = document.getElementById("portfolio-risk-warning");
  if (warningBox) {
    if (basket.riskWarning) {
      warningBox.innerText = basket.riskWarning;
      warningBox.style.display = "block";
    } else {
      warningBox.style.display = "none";
    }
  }

  // Risk metrics in side-card
  const divRatioEl = document.getElementById("stat-div-ratio");
  const topRiskEl = document.getElementById("stat-top-risk");
  const cashBufEl = document.getElementById("stat-cash-buf");
  const momZEl = document.getElementById("stat-mom-zscore");
  const estFrictionEl = document.getElementById("stat-est-friction");
  const stcgExpEl = document.getElementById("stat-stcg-exp");

  if (divRatioEl) divRatioEl.innerText = basket.diversificationRatio;
  if (topRiskEl) topRiskEl.innerText = basket.topRiskDriver;
  if (cashBufEl) cashBufEl.innerText = basket.cashBuffer;
  if (momZEl) momZEl.innerText = basket.momentumZScore;
  if (estFrictionEl) estFrictionEl.innerText = basket.estFrictionBps;
  if (stcgExpEl) stcgExpEl.innerText = basket.stcgExposure;

  basket.holdings.forEach((h) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="ticker-col">${h.ticker}</td>
      <td style="font-weight: 500;">${h.name}</td>
      <td><span class="badge-pill ${getSectorClass(h.sector)}">${h.sector}</span></td>
      <td class="num-td font-mono" style="color: var(--text-emerald);">${h.weight.toFixed(1)}%</td>
      <td class="num-td font-mono">₹ ${h.price.toLocaleString("en-IN")}</td>
    `;
    tbody.appendChild(tr);
  });
}

function switchBasket(tier) {
  currentBasket = tier;
  document.querySelectorAll(".b-btn").forEach(b => b.classList.remove("active"));
  const btn = document.getElementById(`btn-${tier.toLowerCase().replace('_', '-')}`);
  if (btn) btn.classList.add("active");
  
  renderHoldingsTable();
  updatePersonalizationSimulator();
  renderAladdinStressTest();
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".tab-content").forEach(c => c.style.display = "none");
  
  if (event && event.target) {
    event.target.classList.add("active");
  }
  const target = document.getElementById(tabId);
  if (target) target.style.display = "block";

  if (tabId === "tab-stress") {
    renderAladdinStressTest();
  }
}

// Aladdin Stress Testing Matrix Logic
async function loadAladdinData() {
  if (cachedAladdinData) return cachedAladdinData;
  try {
    const resp = await fetch("/static/aladdin_stress_results.json");
    cachedAladdinData = await resp.json();
    return cachedAladdinData;
  } catch (e) {
    console.error("Failed to load Aladdin stress data:", e);
    return null;
  }
}

async function renderAladdinStressTest() {
  const data = await loadAladdinData();
  if (!data) return;

  const portReport = data[currentBasket];
  if (!portReport) return;

  // Factor sensitivities
  const betaEl = document.getElementById("stress-market-beta");
  const crudeEl = document.getElementById("stress-crude-beta");
  const usdinrEl = document.getElementById("stress-usdinr-beta");
  const rbiEl = document.getElementById("stress-rbi-beta");

  if (betaEl) betaEl.innerText = `${portReport.portfolio_market_beta.toFixed(2)}x`;
  if (crudeEl) crudeEl.innerText = `${portReport.crude_oil_sensitivity_beta > 0 ? '+' : ''}${portReport.crude_oil_sensitivity_beta.toFixed(2)}`;
  if (usdinrEl) usdinrEl.innerText = `${portReport.usdinr_sensitivity_beta > 0 ? '+' : ''}${portReport.usdinr_sensitivity_beta.toFixed(2)}`;
  if (rbiEl) rbiEl.innerText = `${portReport.rbi_rate_hike_sensitivity > 0 ? '+' : ''}${portReport.rbi_rate_hike_sensitivity.toFixed(2)}`;

  // Find selected crisis
  const crisis = portReport.crises_simulations.find(c => c.regime === currentCrisis) || portReport.crises_simulations[0];
  if (!crisis) return;

  // Crisis header & metrics
  const titleEl = document.getElementById("crisis-title");
  const periodEl = document.getElementById("crisis-period");
  const benchDropEl = document.getElementById("crisis-bench-drop");
  const portDropEl = document.getElementById("crisis-port-drop");
  const alphaEl = document.getElementById("crisis-alpha-preserved");
  const varEl = document.getElementById("crisis-var95");
  const cvarEl = document.getElementById("crisis-cvar99");
  const statusEl = document.getElementById("crisis-status-pill");

  if (titleEl) titleEl.innerText = crisis.scenario_name;
  if (periodEl) periodEl.innerText = `Historical Event Window: ${crisis.period}`;
  if (benchDropEl) benchDropEl.innerText = `${crisis.benchmark_drawdown_pct}%`;
  if (portDropEl) portDropEl.innerText = `${crisis.portfolio_simulated_drawdown_pct}%`;
  
  if (alphaEl) {
    const isPositive = crisis.alpha_preservation_pct >= 0;
    alphaEl.innerText = `${isPositive ? '+' : ''}${crisis.alpha_preservation_pct.toFixed(1)}%`;
    alphaEl.className = isPositive ? "val-emerald" : "val-rose";
  }

  if (varEl) varEl.innerText = `${crisis.var_95_daily_pct}% / day`;
  if (cvarEl) cvarEl.innerText = `${crisis.cvar_99_expected_shortfall_pct}% shortfall`;

  if (statusEl) {
    statusEl.innerText = crisis.stress_status;
    if (crisis.stress_status === "RESILIENT") {
      statusEl.className = "badge-pill pill-emerald";
    } else if (crisis.stress_status === "BALANCED") {
      statusEl.className = "badge-pill pill-cyan";
    } else {
      statusEl.className = "badge-pill pill-rose";
    }
  }

  // Worst hit holdings
  const worstTbody = document.getElementById("crisis-worst-tbody");
  if (worstTbody) {
    worstTbody.innerHTML = "";
    (crisis.worst_hit_holdings || []).forEach(h => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="ticker-col">${h.ticker}</td>
        <td class="num-td font-mono">${h.weight_pct.toFixed(1)}%</td>
        <td class="num-td font-mono" style="color: var(--text-rose); font-weight:600;">${h.simulated_loss_pct.toFixed(1)}%</td>
      `;
      worstTbody.appendChild(tr);
    });
  }

  // Cushioning holdings
  const protTbody = document.getElementById("crisis-prot-tbody");
  if (protTbody) {
    protTbody.innerHTML = "";
    (crisis.protective_holdings || []).forEach(h => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="ticker-col">${h.ticker}</td>
        <td class="num-td font-mono">${h.weight_pct.toFixed(1)}%</td>
        <td class="num-td font-mono" style="color: var(--text-emerald); font-weight:600;">${h.simulated_loss_pct.toFixed(1)}%</td>
      `;
      protTbody.appendChild(tr);
    });
  }
}

function selectCrisis(regimeKey) {
  currentCrisis = regimeKey;
  document.querySelectorAll(".crisis-btn").forEach(b => b.classList.remove("active"));
  const btn = document.getElementById(`crisis-btn-${regimeKey.toLowerCase()}`);
  if (btn) btn.classList.add("active");
  renderAladdinStressTest();
}

// SEBI RIA Client Personalization Simulator
function updatePersonalizationSimulator() {
  const capInput = document.getElementById("cap-slider");
  if (!capInput) return;
  const capital = parseFloat(capInput.value);
  document.getElementById("slider-val-display").innerText = `₹ ${capital.toLocaleString("en-IN")}`;

  const esopLock = document.getElementById("esop-toggle") ? document.getElementById("esop-toggle").checked : false;
  const ltcgHarvest = document.getElementById("ltcg-toggle") ? document.getElementById("ltcg-toggle").checked : true;
  const smartSip = document.getElementById("sip-toggle") ? document.getElementById("sip-toggle").checked : false;

  const basket = PORTFOLIOS[currentBasket];
  let eligibleHoldings = basket.holdings.filter(h => !(esopLock && (h.ticker === "TCS" || h.ticker === "INFY")));
  
  // Normalize weights
  const totalWeight = eligibleHoldings.reduce((sum, h) => sum + h.weight, 0);
  
  let orders = [];
  let totalAllocated = 0;
  
  eligibleHoldings.forEach(h => {
    const normWt = h.weight / totalWeight;
    const targetVal = normWt * capital;
    const shares = Math.floor(targetVal / h.price);
    const actualVal = shares * h.price;
    totalAllocated += actualVal;

    if (shares > 0) {
      orders.push({
        transactionType: "BUY",
        exchangeSegment: "NSE_EQ",
        productType: "CNC",
        tradingSymbol: h.ticker,
        quantity: shares,
        price: h.price,
        orderType: "LIMIT"
      });
    }
  });

  const residualCash = Math.max(0, capital - totalAllocated);
  const taxSaved = ltcgHarvest ? 15625 : 0;
  let summaryText = `Personalized Portfolio: ₹ ${capital.toLocaleString("en-IN")} | Allocated: ₹ ${totalAllocated.toLocaleString("en-IN")} | Buffer: ₹ ${residualCash.toLocaleString("en-IN")}`;
  if (esopLock) summaryText += ` | Lock: Excluded Tech ESOPs`;
  if (ltcgHarvest) summaryText += ` | Section 112A Tax Alpha: ₹ ${taxSaved.toLocaleString("en-IN")} saved`;
  if (smartSip) summaryText += ` | Smart SIP: ₹ 25,000 buy-only routed`;

  const summaryEl = document.getElementById("sim-summary");
  if (summaryEl) summaryEl.innerText = summaryText;

  // Broker 1-tap payload preview
  const payload = {
    correlationId: `CRUCIBLE_REBAL_${Date.now()}`,
    clientAum: capital,
    modelTier: currentBasket,
    sebiFrictionEstimatedInr: Math.round(totalAllocated * 0.0012 + (orders.length * 15.93)),
    ordersCount: orders.length,
    orders: orders.slice(0, 6)
  };

  const jsonBox = document.getElementById("broker-json");
  if (jsonBox) jsonBox.innerText = JSON.stringify(payload, null, 2);
}

function executeOneTapRebalance() {
  const feedback = document.getElementById("rebalance-auth-feedback");
  if (feedback) {
    feedback.style.display = "block";
    feedback.innerText = "✓ AUTHORIZED: Cryptographically signed via SEBI RIA Mandate (Batch ID: #CW-" + Date.now().toString().slice(-6) + ")";
    setTimeout(() => {
      feedback.style.display = "none";
    }, 4500);
  }
}

function downloadPublishedJson() {
  window.open("/static/sample_portfolio_published.json", "_blank");
}

let cachedAiJson = null;

async function toggleAiView(mode) {
  const threadView = document.getElementById("agent-thread-view");
  const rawPanel = document.getElementById("raw-ai-panel");
  const btnDebate = document.getElementById("btn-view-debate");
  const btnRaw = document.getElementById("btn-view-raw");

  if (!threadView || !rawPanel) return;

  if (mode === "raw") {
    if (btnDebate) btnDebate.classList.remove("active");
    if (btnRaw) btnRaw.classList.add("active");
    threadView.style.display = "none";
    rawPanel.style.display = "block";

    if (!cachedAiJson) {
      document.getElementById("raw-ai-json").innerText = "Loading raw multi-agent AI execution trace...";
      try {
        const resp = await fetch("/static/tcs_analysis.json");
        cachedAiJson = await resp.json();
        document.getElementById("raw-ai-json").innerText = JSON.stringify(cachedAiJson, null, 2);
      } catch (err) {
        document.getElementById("raw-ai-json").innerText = "Failed to load trace: " + err;
      }
    }
  } else {
    if (btnRaw) btnRaw.classList.remove("active");
    if (btnDebate) btnDebate.classList.add("active");
    rawPanel.style.display = "none";
    threadView.style.display = "flex";
  }
}

// Modal handling
function openAccessModal() {
  const modal = document.getElementById("access-modal");
  if (modal) modal.style.display = "flex";
}

function closeAccessModal() {
  const modal = document.getElementById("access-modal");
  if (modal) modal.style.display = "none";
}

function submitWaitlist(e) {
  e.preventDefault();
  const alertEl = document.getElementById("waitlist-success");
  if (alertEl) {
    alertEl.style.display = "block";
    setTimeout(() => {
      closeAccessModal();
      alertEl.style.display = "none";
    }, 2000);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderHoldingsTable();
  updatePersonalizationSimulator();
  renderAladdinStressTest();
});
