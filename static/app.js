// WealthCrucible — Conversational Wealth Architecture & Intuitive Onboarding
// Strictly enforces: "Never mention final portfolios to anyone before completing the dialogue."

const MODEL_TIERS = {
  SHIELD: {
    name: "Crucible SHIELD",
    headline: "Low-Beta Capital Preservation & Compounders",
    cagr: "15.4%",
    vol: "9.2%",
    sharpe: "1.62",
    mdd: "-6.8%",
    cashBuffer: "17.0% Liquid BeES",
    summary: "Engineered for defensive wealth compounding with deep FMCG, banking quality, and an active cash sweep buffer."
  },
  CORE: {
    name: "Crucible CORE",
    headline: "Institutional Growth & Free Cash Flow Compounders",
    cagr: "23.8%",
    vol: "13.5%",
    sharpe: "1.84",
    mdd: "-11.2%",
    cashBuffer: "10.0% Liquid BeES",
    summary: "Engineered for balanced long-term compounding across market leaders with pristine return-on-equity and zero promoter pledge."
  },
  EDGE: {
    name: "Crucible EDGE",
    headline: "High-Conviction Alpha & Sector Disruptors",
    cagr: "32.4%",
    vol: "18.2%",
    sharpe: "1.95",
    mdd: "-15.8%",
    cashBuffer: "8.0% Liquid BeES",
    summary: "Engineered for asymmetric alpha targeting high-momentum innovators across energy transition, defense, and electronics manufacturing."
  },
  SAPTA_ALPHA: {
    name: "Sapta Alpha",
    headline: "7-Stock Concentrated Momentum & Operating Leverage",
    cagr: "24.6%",
    vol: "16.2%",
    sharpe: "1.12",
    mdd: "-18.7%",
    cashBuffer: "0.0% Active Equity",
    summary: "Tactical 7-stock institutional momentum model focusing on high earnings acceleration and operating leverage."
  }
};

// Conversational State Machine
let userProfile = {
  capital: null,
  capitalStr: "₹20,00,000",
  purpose: null,
  hasEsop: false,
  riskTolerance: "BALANCED",
  assignedModel: "CORE"
};

let currentStep = 1;

// Drawer Controls
function toggleDrawer(open) {
  const backdrop = document.getElementById("drawer-backdrop");
  if (!backdrop) return;
  if (open) {
    backdrop.classList.add("open");
  } else {
    backdrop.classList.remove("open");
  }
}

// Start Conversation from Prompt Bar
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

// Step 1: Capital Allocation
function renderStep1(initialQuery) {
  currentStep = 1;
  const thread = document.getElementById("ai-chat-thread");
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 1 of 4 • Financial Baseline";

  let greeting = "Welcome to Crucible Wealth. Rather than offering generic model portfolios, our quantitative engine calibrates a bespoke allocation directly to your life and balance sheet.";
  if (initialQuery) {
    greeting += ` You mentioned: "${initialQuery}".`;
  }
  greeting += " To begin: What initial capital are you deploying into your Demat account?";

  thread.innerHTML = `
    <div class="chat-bubble-ai">
      ${greeting}
      <div class="interactive-options-row">
        <button class="option-btn" onclick="selectCapital('₹10,00,000', 1000000)">₹10 Lakhs (Pilot Allocation)</button>
        <button class="option-btn" onclick="selectCapital('₹25,00,000', 2500000)">₹25 Lakhs (Growth Tier)</button>
        <button class="option-btn" onclick="selectCapital('₹50,00,000', 5000000)">₹50 Lakhs (HNI Tier)</button>
        <button class="option-btn" onclick="selectCapital('₹1 Crore+', 10000000)">₹1 Crore+ (Private Wealth)</button>
      </div>
    </div>
  `;
}

function selectCapital(displayStr, amount) {
  userProfile.capitalStr = displayStr;
  userProfile.capital = amount;

  appendUserBubble(`Deploying ${displayStr} through my Demat account.`);
  setTimeout(() => renderStep2(), 400);
}

// Step 2: Personal Life & Purpose
function renderStep2() {
  currentStep = 2;
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 2 of 4 • Personal Life & Purpose";

  appendAiBubble(`
    Understood. Capital preservation and growth depend heavily on life milestones. What is the primary purpose behind this capital?
    <div class="interactive-options-row">
      <button class="option-btn" onclick="selectPurpose('Generational Family Security')">Generational Family Security</button>
      <button class="option-btn" onclick="selectPurpose('Early Financial Freedom & Career Optionality')">Early Financial Freedom</button>
      <button class="option-btn" onclick="selectPurpose('Pure Long-Term Compounding (7+ Years)')">Pure Long-Term Compounding</button>
    </div>
  `);
}

function selectPurpose(purpose) {
  userProfile.purpose = purpose;
  appendUserBubble(`My goal is ${purpose}.`);
  setTimeout(() => renderStep3(), 400);
}

// Step 3: Career & Single-Stock / ESOP Risk
function renderStep3() {
  currentStep = 3;
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 3 of 4 • Career & Asset Concentrations";

  appendAiBubble(`
    Vital balance sheet check: Do you already hold substantial single-stock exposure or unvested ESOPs from your employer (e.g. Infosys, TCS, Wipro, or global tech)?
    <br><span style="font-size:12px; color:var(--cream-dim);">We dynamically factor-hedge this out to ensure you aren't doubly exposed to your industry.</span>
    <div class="interactive-options-row">
      <button class="option-btn" onclick="selectEsop(true)">Yes — Lock out tech & heavy IT exposure</button>
      <button class="option-btn" onclick="selectEsop(false)">No — Unconstrained allocation across Nifty 500</button>
    </div>
  `);
}

function selectEsop(hasEsop) {
  userProfile.hasEsop = hasEsop;
  appendUserBubble(hasEsop ? "Yes, please hedge out excessive tech/IT concentration." : "No significant tech or single-stock concentration.");
  setTimeout(() => renderStep4(), 400);
}

// Step 4: Market Shock Psychology
function renderStep4() {
  currentStep = 4;
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Step 4 of 4 • Market Volatility Psychology";

  appendAiBubble(`
    Final question: In the event of a severe macro drawdown (like the 2008 Lehman GFC or 2020 COVID shock), what matters most to your peace of mind?
    <div class="interactive-options-row">
      <button class="option-btn" onclick="selectPsychology('CONSERVATIVE')">Strict Capital Preservation (Low Drawdown)</button>
      <button class="option-btn" onclick="selectPsychology('BALANCED')">Systematic Rebalancing (Steady Compounding)</button>
      <button class="option-btn" onclick="selectPsychology('AGGRESSIVE')">High Growth Alpha (Comfortable with Volatility)</button>
    </div>
  `);
}

function selectPsychology(tolerance) {
  userProfile.riskTolerance = tolerance;
  
  if (tolerance === "CONSERVATIVE") {
    userProfile.assignedModel = "SHIELD";
    appendUserBubble("I prioritize capital preservation and minimum drawdowns.");
  } else if (tolerance === "AGGRESSIVE") {
    userProfile.assignedModel = userProfile.hasEsop ? "SAPTA_ALPHA" : "EDGE";
    appendUserBubble("I seek maximum long-term alpha and can stomach cyclical volatility.");
  } else {
    userProfile.assignedModel = "CORE";
    appendUserBubble("I prefer steady, disciplined compounding through market cycles.");
  }

  setTimeout(() => unlockPortfolio(), 600);
}

// The Big Reveal (Unlocks only after conversation)
function unlockPortfolio() {
  const stepIndicator = document.getElementById("ai-dialogue-step");
  if (stepIndicator) stepIndicator.innerText = "Audit Complete • Bespoke Allocation Unlocked";

  const model = MODEL_TIERS[userProfile.assignedModel];

  appendAiBubble(`
    <strong>Bespoke Quantitative Mandate Assembled.</strong><br>
    Based on your ${userProfile.capitalStr} allocation, goal of <em>${userProfile.purpose}</em>, and risk preferences, our optimizer has unlocked your tailored allocation.
  `);

  const card = document.getElementById("unlocked-portfolio-card");
  if (!card) return;

  document.getElementById("unlocked-tier-badge").innerText = `SEBI RIA MANDATE: ${userProfile.assignedModel.replace('_', ' ')}`;
  document.getElementById("unlocked-tier-title").innerText = model.name;
  document.getElementById("unlocked-tier-desc").innerText = model.summary;
  document.getElementById("unlocked-cagr").innerText = model.cagr;
  document.getElementById("unlocked-vol").innerText = model.vol;
  document.getElementById("unlocked-sharpe").innerText = model.sharpe;
  document.getElementById("unlocked-mdd").innerText = model.mdd;
  document.getElementById("unlocked-cash").innerText = model.cashBuffer;

  const esopBadge = document.getElementById("unlocked-esop-note");
  if (esopBadge) {
    esopBadge.innerText = userProfile.hasEsop 
      ? "✓ Tech ESOP Lockout Active (Hedged against sector concentration)"
      : "✓ Section 112A Tax-Loss Harvesting Active (Saves up to ₹15,625/yr)";
  }

  card.style.display = "block";
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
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

// 1-Tap Broker Authorization Trigger
function triggerBrokerAuthorization() {
  const feedback = document.getElementById("broker-auth-status");
  if (feedback) {
    feedback.style.display = "block";
    feedback.innerHTML = `
      ✓ <strong>MANDATE CREATED:</strong> Connect Demat to deploy into <em>${MODEL_TIERS[userProfile.assignedModel].name}</em>.<br>
      <span style="font-size:11px; color:var(--cream-dim);">Supported Brokers: Zerodha • Angel One • Groww • Dhan • Upstox. Direct Demat custody.</span>
    `;
  }
}

// Inception Access Form Submit
function handleInceptionSubmit(e) {
  e.preventDefault();
  const alertEl = document.getElementById("inception-success-msg");
  if (alertEl) {
    alertEl.style.display = "block";
    setTimeout(() => {
      alertEl.style.display = "none";
    }, 4000);
  }
}

function toggleFaq(btn) {
  const item = btn.closest(".faq-item");
  if (!item) return;
  const wasActive = item.classList.contains("active");
  document.querySelectorAll(".faq-item").forEach(i => i.classList.remove("active"));
  if (!wasActive) {
    item.classList.add("active");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Enter key support on hero prompt
  const input = document.getElementById("hero-prompt-input");
  if (input) {
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handlePromptSubmit();
      }
    });
  }
});

