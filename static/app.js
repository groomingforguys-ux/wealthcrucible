// WealthCrucible Interactive Dashboard Logic

const PORTFOLIOS = {
  SHIELD: {
    name: "Crucible SHIELD",
    cagr: "15.4%",
    vol: "9.2%",
    sharpe: "1.62",
    mdd: "-6.8%",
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
    cagr: "23.8%",
    vol: "13.5%",
    sharpe: "1.84",
    mdd: "-11.2%",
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
    cagr: "32.4%",
    vol: "18.2%",
    sharpe: "1.95",
    mdd: "-15.8%",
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
  }
};

let currentBasket = "CORE";

function getSectorClass(sec) {
  if (sec.includes("IT")) return "pill-it";
  if (sec.includes("Fin")) return "pill-fin";
  if (sec.includes("Energy")) return "pill-energy";
  if (sec.includes("FMCG") || sec.includes("Consumer")) return "pill-fmcg";
  return "pill-cap";
}

function renderHoldingsTable() {
  const basket = PORTFOLIOS[currentBasket];
  const tbody = document.getElementById("holdings-tbody");
  tbody.innerHTML = "";

  document.getElementById("stat-cagr").innerText = basket.cagr;
  document.getElementById("stat-vol").innerText = basket.vol;
  document.getElementById("stat-sharpe").innerText = basket.sharpe;
  document.getElementById("stat-mdd").innerText = basket.mdd;

  basket.holdings.forEach((h, idx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="ticker-col">${h.ticker}</td>
      <td>${h.name}</td>
      <td><span class="badge-pill ${getSectorClass(h.sector)}">${h.sector}</span></td>
      <td style="font-family: var(--font-mono); font-weight:700; color: var(--accent-emerald);">${h.weight.toFixed(1)}%</td>
      <td style="font-family: var(--font-mono);">₹${h.price.toLocaleString("en-IN")}</td>
    `;
    tbody.appendChild(tr);
  });
}

function switchBasket(tier) {
  currentBasket = tier;
  document.querySelectorAll(".b-btn").forEach(b => b.classList.remove("active"));
  document.getElementById(`btn-${tier.toLowerCase()}`).classList.add("active");
  renderHoldingsTable();
  updatePersonalizationSimulator();
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".tab-content").forEach(c => c.style.display = "none");
  
  event.target.classList.add("active");
  document.getElementById(tabId).style.display = "block";
}

function updatePersonalizationSimulator() {
  const capital = parseFloat(document.getElementById("cap-slider").value);
  document.getElementById("slider-val-display").innerText = `₹${capital.toLocaleString("en-IN")}`;

  const esopLock = document.getElementById("esop-toggle").checked;
  const ltcgHarvest = document.getElementById("ltcg-toggle").checked;
  const smartSip = document.getElementById("sip-toggle").checked;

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

  let taxSaved = ltcgHarvest ? 15625 : 0;
  let summaryText = `Personalized Portfolio: ₹${capital.toLocaleString("en-IN")} | Allocated: ₹${totalAllocated.toLocaleString("en-IN")} | Cash Buffer: ₹${residualCash.toLocaleString("en-IN")}`;
  if (esopLock) summaryText += ` | Lock: Excluded Tech ESOPs`;
  if (ltcgHarvest) summaryText += ` | Tax Alpha: ₹${taxSaved.toLocaleString("en-IN")} saved`;
  if (smartSip) summaryText += ` | Smart SIP: ₹25,000 buy-only routed`;

  document.getElementById("sim-summary").innerText = summaryText;

  // Render broker payload preview
  const payload = {
    correlationId: `CRUCIBLE_REBAL_${Date.now()}`,
    clientAum: capital,
    modelTier: currentBasket,
    sebiFrictionEstimatedInr: Math.round(totalAllocated * 0.0012 + (orders.length * 15.93)),
    ordersCount: orders.length,
    orders: orders.slice(0, 5) // Show top 5
  };

  document.getElementById("broker-json").innerText = JSON.stringify(payload, null, 2);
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

  if (mode === "raw") {
    btnDebate.classList.remove("active");
    btnRaw.classList.add("active");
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
    btnRaw.classList.remove("active");
    btnDebate.classList.add("active");
    rawPanel.style.display = "none";
    threadView.style.display = "flex";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderHoldingsTable();
  updatePersonalizationSimulator();
});
