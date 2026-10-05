"""
Script to inject the dedicated 'Tax Alpha & Expense Arbitrage' section into static/index.html
"""
import sys
from pathlib import Path

index_path = Path(__file__).resolve().parent.parent / "static" / "index.html"
content = index_path.read_text(encoding="utf-8")

if "id=\"tax-alpha\"" in content:
    print("Tax Alpha section already present!")
    sys.exit(0)

# 1. CSS to inject before </style>
css_to_add = """
  /* =============================================================================
     TAX ALPHA & EXPENSE ARBITRAGE SECTION
     ============================================================================= */
  .tax-alpha-section {
    background: var(--surface-soft, #f7f5ef);
    border-top: 1px solid var(--line);
    border-bottom: 1px solid var(--line);
    padding: 88px 0;
    position: relative;
    z-index: 1;
  }
  .tax-alpha-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 32px;
    margin-bottom: 36px;
  }
  @media (max-width: 840px) {
    .tax-alpha-head { flex-direction: column; align-items: flex-start; }
  }
  .tax-highlight-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(16, 138, 86, 0.08);
    border: 1px solid rgba(16, 138, 86, 0.25);
    color: var(--green);
    font-size: 12px;
    font-weight: 600;
    padding: 6px 14px;
    border-radius: var(--radius-pill);
    white-space: nowrap;
  }
  .tax-highlight-pill.gold {
    background: rgba(184, 144, 71, 0.1);
    border-color: rgba(184, 144, 71, 0.3);
    color: #8C6E38;
  }
  .tax-calc-card {
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--radius-xl);
    box-shadow: var(--shadow-card);
    padding: 32px;
    margin-bottom: 40px;
  }
  @media (max-width: 640px) {
    .tax-calc-card { padding: 20px; }
  }
  .tax-calc-top {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 32px;
    align-items: center;
    padding-bottom: 24px;
    border-bottom: 1px solid var(--line);
    margin-bottom: 24px;
  }
  @media (max-width: 800px) {
    .tax-calc-top { grid-template-columns: 1fr; gap: 20px; }
  }
  .tax-calc-badge {
    font-size: 10px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    font-weight: 700;
    color: var(--gold);
  }
  .tax-slider-wrap {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .tax-slider-label {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 14px;
    color: var(--body-text);
  }
  .tax-slider-label b {
    font-family: var(--font-serif);
    font-size: 24px;
    color: var(--green);
  }
  .tax-slider {
    width: 100%;
    height: 6px;
    border-radius: 3px;
    background: #e2decb;
    accent-color: var(--green);
    cursor: pointer;
  }
  .tax-slider-chips {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
  .tax-slider-chips button {
    border: 1px solid var(--line-medium);
    background: var(--cream3, #eae5d9);
    border-radius: var(--radius-sm);
    padding: 4px 10px;
    font-size: 11.5px;
    font-family: var(--font-sans);
    font-weight: 600;
    cursor: pointer;
    color: var(--body-text);
    transition: all 0.15s ease;
  }
  .tax-slider-chips button.active, .tax-slider-chips button:hover {
    background: var(--green);
    color: #fff;
    border-color: var(--green);
  }
  .tax-calc-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
  }
  @media (max-width: 800px) {
    .tax-calc-grid { grid-template-columns: 1fr; }
  }
  .tax-col {
    border-radius: var(--radius-lg);
    padding: 24px;
    display: flex;
    flex-direction: column;
  }
  .tax-col-mf {
    background: #fdfaf7;
    border: 1px solid #ebd9c8;
  }
  .tax-col-crucible {
    background: #f2f7f4;
    border: 1px solid #c2ded0;
  }
  .tax-col-tag {
    font-size: 10.5px;
    letter-spacing: 1.2px;
    font-weight: 700;
    text-transform: uppercase;
    color: #9c5836;
    margin-bottom: 8px;
  }
  .tax-col-tag.gold {
    color: #108A56;
  }
  .tax-col-val {
    font-family: var(--font-serif);
    font-size: 32px;
    font-weight: 400;
    line-height: 1.1;
    color: #b33927;
    margin-bottom: 4px;
  }
  .tax-col-val.green {
    color: #108A56;
  }
  .tax-col-val small {
    font-size: 14px;
    font-family: var(--font-sans);
    color: var(--muted);
  }
  .tax-col-sub {
    font-size: 12.5px;
    color: var(--muted);
    margin-bottom: 20px;
  }
  .tax-col-badge-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }
  .net-save-pill {
    background: #108A56;
    color: #fff;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.8px;
    padding: 3px 8px;
    border-radius: var(--radius-pill);
  }
  .tax-breakdown-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-top: auto;
  }
  .tax-b-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12.5px;
    padding-bottom: 6px;
    border-bottom: 1px solid rgba(0,0,0,0.05);
  }
  .tax-b-row b.green {
    color: #108A56;
  }
  .tax-calc-footer {
    margin-top: 24px;
    padding-top: 20px;
    border-top: 1px solid var(--line);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 24px;
  }
  @media (max-width: 800px) {
    .tax-calc-footer { flex-direction: column; align-items: stretch; text-align: left; }
  }
  .tax-foot-text {
    font-size: 13.5px;
    color: var(--body-text);
    line-height: 1.5;
    max-width: 65ch;
  }
  .tax-features-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
  }
  @media (max-width: 960px) {
    .tax-features-grid { grid-template-columns: repeat(2, 1fr); }
  }
  @media (max-width: 560px) {
    .tax-features-grid { grid-template-columns: 1fr; }
  }
  .tax-feat-card {
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--radius-lg);
    padding: 24px 20px;
    box-shadow: var(--shadow-sm);
    transition: transform var(--dur-ui) var(--ease-out), box-shadow var(--dur-ui) var(--ease-out);
  }
  .tax-feat-card:hover {
    transform: translateY(-3px);
    box-shadow: var(--shadow-card-hover);
  }
  .tax-feat-icon {
    font-size: 24px;
    margin-bottom: 12px;
  }
  .tax-feat-badge {
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 6px;
  }
  .tax-feat-card h4 {
    font-family: var(--font-serif);
    font-size: 19px;
    color: var(--green);
    margin-bottom: 8px;
    font-weight: 400;
  }
  .tax-feat-card p {
    font-size: 12.5px;
    color: var(--body-text);
    line-height: 1.55;
  }
</style>
"""

content = content.replace("</style>", css_to_add, 1)

# 2. Nav Link
nav_old = '<div class="nav-links">\n      <a href="#methodology">Methodology</a>'
nav_new = '<div class="nav-links">\n      <a href="#tax-alpha">Tax Alpha</a>\n      <a href="#methodology">Methodology</a>'
content = content.replace(nav_old, nav_new, 1)

# 3. HTML Section to inject before <!-- 05 AGENTS -->
section_html = """
<!-- 04B / TAX ALPHA & EXPENSE ARBITRAGE: WHY WEALTHCRUCIBLE BEATS MUTUAL FUNDS -->
<div id="tax-alpha" style="position:relative;top:-70px;"></div>
<section class="section tax-alpha-section" id="tax-alpha-sec">
  <div class="wrap">
    <div class="eyebrow reveal">The Mathematical Arbitrage</div>
    <div class="tax-alpha-head">
      <div>
        <h2 class="serif reveal reveal-delay-1">Why direct indexing outperforms mutual funds &amp; PMS.</h2>
        <p class="lead reveal reveal-delay-1">Mutual funds quietly deduct 1.5% to 2.2% every year in hidden expense ratios while wasting your annual ₹1,25,000 tax-free capital gains. Our automated engine resets your cost basis, eliminates intermediary fee drag, and personalizes around your existing wealth.</p>
      </div>
      <div class="reveal reveal-delay-2" style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
        <span class="tax-highlight-pill">✓ Saves up to ₹15,625 / yr in LTCG Tax</span>
        <span class="tax-highlight-pill gold">✓ 0% Fund Expense Ratio Drag</span>
      </div>
    </div>

    <!-- Interactive Live Comparison Calculator -->
    <div class="tax-calc-card reveal reveal-delay-2">
      <div class="tax-calc-top">
        <div class="tax-calc-header">
          <span class="tax-calc-badge">LIVE EXPENSE &amp; TAX ARBITRAGE CALCULATOR</span>
          <h3 class="serif" style="font-size:22px; margin-top:6px; color:var(--green);">Calculate your annual savings on Crucible</h3>
        </div>
        <div class="tax-slider-wrap">
          <div class="tax-slider-label">
            <span>Portfolio Capital:</span>
            <b class="tabular-nums" id="tax-cap-display">₹15,00,000</b>
          </div>
          <input type="range" class="tax-slider" id="tax-capital-slider" min="200000" max="5000000" step="50000" value="1500000" aria-label="Portfolio Capital Slider">
          <div class="tax-slider-chips">
            <button type="button" onclick="setTaxSlider(300000)">₹3L</button>
            <button type="button" onclick="setTaxSlider(500000)">₹5L</button>
            <button type="button" onclick="setTaxSlider(1000000)">₹10L</button>
            <button type="button" class="active" onclick="setTaxSlider(1500000)">₹15L</button>
            <button type="button" onclick="setTaxSlider(2500000)">₹25L</button>
            <button type="button" onclick="setTaxSlider(5000000)">₹50L</button>
          </div>
        </div>
      </div>

      <!-- Side-by-Side Comparison -->
      <div class="tax-calc-grid">
        <!-- Box 1: Mutual Funds -->
        <div class="tax-col tax-col-mf">
          <div class="tax-col-tag">TRADITIONAL MUTUAL FUNDS</div>
          <div class="tax-col-val tabular-nums" id="mf-total-drag">–₹41,875 <small>/ year</small></div>
          <p class="tax-col-sub">Silent annual drag from fees &amp; unharvested tax exemptions</p>
          <div class="tax-breakdown-list">
            <div class="tax-b-row">
              <span>Annual TER Fee Drag (1.75% avg)</span>
              <b class="tabular-nums" id="mf-ter-val">–₹26,250</b>
            </div>
            <div class="tax-b-row">
              <span>Wasted Sec 112A Tax Exemption</span>
              <b class="tabular-nums">–₹15,625</b>
            </div>
            <div class="tax-b-row">
              <span>ESOP Overconcentration Protection</span>
              <b style="color:var(--muted)">None</b>
            </div>
            <div class="tax-b-row">
              <span>Asset Custody</span>
              <b style="color:var(--muted)">Pooled AMC Pool</b>
            </div>
          </div>
        </div>

        <!-- Box 2: WealthCrucible -->
        <div class="tax-col tax-col-crucible">
          <div class="tax-col-badge-row">
            <div class="tax-col-tag gold">WEALTHCRUCIBLE DIRECT DEMAT</div>
            <span class="net-save-pill">PLATFORM PAYS FOR ITSELF</span>
          </div>
          <div class="tax-col-val tabular-nums green" id="crucible-net-save">+₹22,876 <small>/ year net profit</small></div>
          <p class="tax-col-sub">Direct cash savings &amp; tax alpha put back into your pocket</p>
          <div class="tax-breakdown-list">
            <div class="tax-b-row">
              <span>Automated Sec 112A Basis Reset</span>
              <b class="tabular-nums green">+₹15,625 saved</b>
            </div>
            <div class="tax-b-row">
              <span>Zero-TER Direct Demat Savings</span>
              <b class="tabular-nums green" id="crucible-ter-save">+₹26,250 saved</b>
            </div>
            <div class="tax-b-row">
              <span>Annual Flat Advisory Fee</span>
              <b class="tabular-nums" id="crucible-fee-val">–₹18,999</b>
            </div>
            <div class="tax-b-row">
              <span>Asset Custody</span>
              <b class="green">100% in your Demat (Zero-Custody)</b>
            </div>
          </div>
        </div>
      </div>

      <div class="tax-calc-footer">
        <div class="tax-foot-text">
          <b>The Net Bottom Line:</b> Even before our multi-factor quant models generate alpha, our automated tax-loss reset and zero-TER execution deliver a <b>guaranteed net financial gain</b> on your capital.
        </div>
        <button type="button" class="btn btn-dark" onclick="openPortfolioArchitect()">Personalize Your Demat Mandate →</button>
      </div>
    </div>

    <!-- 4 Proprietary Features Grid -->
    <div class="tax-features-grid reveal reveal-delay-2">
      <div class="tax-feat-card">
        <div class="tax-feat-icon">⚡</div>
        <div class="tax-feat-badge">FREE ₹15,625 EVERY MARCH</div>
        <h4 class="serif">Section 112A Basis Reset</h4>
        <p>The first ₹1,25,000 of annual LTCG is tax-free under Indian law. Every March, our engine automatically sells and rebuys qualifying lots, locking in ₹15,625 in tax savings without altering your portfolio.</p>
      </div>
      <div class="tax-feat-card">
        <div class="tax-feat-icon">🔒</div>
        <div class="tax-feat-badge">100% ZERO-CUSTODY</div>
        <h4 class="serif">Direct Demat Ownership</h4>
        <p>Never transfer funds to a third-party pool or PMS custodian. Every stock is bought directly in your personal Demat account at Zerodha, Dhan, or Angel One. 1-tap consent for every rebalance.</p>
      </div>
      <div class="tax-feat-card">
        <div class="tax-feat-icon">⚖️</div>
        <div class="tax-feat-badge">TRUE PERSONALIZATION</div>
        <h4 class="serif">Single-Stock &amp; ESOP Lockout</h4>
        <p>Hold ₹20L in Infosys, TCS, or startup ESOPs? Our quadratic knapsack solver locks out company shares and mathematically redistributes factor weights to uncorrelated sectors to eliminate concentration risk.</p>
      </div>
      <div class="tax-feat-card">
        <div class="tax-feat-icon">📑</div>
        <div class="tax-feat-badge">ITR-READY AUDIT VAULT</div>
        <h4 class="serif">CA Co-Pilot &amp; FIFO Ledger</h4>
        <p>Section 45(2A) compliant FIFO accounting logs every lot. Export pre-formatted capital gains tax statements and cryptographic SHA-256 audit manifests for your Chartered Accountant in 60 seconds.</p>
      </div>
    </div>
  </div>
</section>
"""

agents_anchor = "<!-- 05 AGENTS -->"
content = content.replace(agents_anchor, section_html + "\n" + agents_anchor, 1)

# 4. JS functions to add before // === INIT on DOMContentLoaded ===
js_to_add = """
  // =============================================================================
  // Tax Alpha & Expense Arbitrage Calculator
  // =============================================================================
  function formatINRCompact(n) {
    return '₹' + Math.round(n).toLocaleString('en-IN');
  }

  function setTaxSlider(val) {
    const slider = document.getElementById('tax-capital-slider');
    if (slider) {
      slider.value = val;
      updateTaxArbitrage(val);
    }
    document.querySelectorAll('.tax-slider-chips button').forEach(function(b) {
      const match = parseInt(b.textContent.replace(/[^\\d]/g, ''), 10) * 100000;
      b.classList.toggle('active', match === val);
    });
  }

  function updateTaxArbitrage(capital) {
    capital = Number(capital) || 1500000;
    const disp = document.getElementById('tax-cap-display');
    if (disp) disp.textContent = formatINRCompact(capital);

    // Mutual Fund costs: 1.75% avg TER + ₹15,625 wasted LTCG exemption
    const mfTerDrag = capital * 0.0175;
    const wastedLtcgTax = 15625;
    const totalMfDrag = mfTerDrag + wastedLtcgTax;

    // Crucible tiered fee
    let crucibleFee = 18999;
    if (capital <= 500000) crucibleFee = 7999;
    else if (capital <= 1000000) crucibleFee = 12499;
    else if (capital <= 2500000) crucibleFee = 18999;
    else if (capital <= 5000000) crucibleFee = 24999;
    else crucibleFee = 34999;

    const crucibleTaxSaved = wastedLtcgTax;
    const crucibleTerSaved = mfTerDrag;
    const netClientProfit = (crucibleTerSaved + crucibleTaxSaved) - crucibleFee;

    const mfTotalEl = document.getElementById('mf-total-drag');
    const mfTerEl = document.getElementById('mf-ter-val');
    const crucNetEl = document.getElementById('crucible-net-save');
    const crucTerEl = document.getElementById('crucible-ter-save');
    const crucFeeEl = document.getElementById('crucible-fee-val');

    if (mfTotalEl) mfTotalEl.innerHTML = '–' + formatINRCompact(totalMfDrag) + ' <small>/ year</small>';
    if (mfTerEl) mfTerEl.textContent = '–' + formatINRCompact(mfTerDrag);
    if (crucNetEl) crucNetEl.innerHTML = '+' + formatINRCompact(netClientProfit) + ' <small>/ year net profit</small>';
    if (crucTerEl) crucTerEl.textContent = '+' + formatINRCompact(crucibleTerSaved) + ' saved';
    if (crucFeeEl) crucFeeEl.textContent = '–' + formatINRCompact(crucibleFee);
  }

  function initTaxArbitrageCalculator() {
    const slider = document.getElementById('tax-capital-slider');
    if (slider) {
      slider.addEventListener('input', function(e) {
        updateTaxArbitrage(e.target.value);
        document.querySelectorAll('.tax-slider-chips button').forEach(function(b) {
          const match = parseInt(b.textContent.replace(/[^\\d]/g, ''), 10) * 100000;
          b.classList.toggle('active', match === Number(slider.value));
        });
      });
      updateTaxArbitrage(slider.value);
    }
  }

"""

dom_anchor = "  // === INIT on DOMContentLoaded ==="
content = content.replace(dom_anchor, js_to_add + "\n" + dom_anchor, 1)

init_call_anchor = "calcFamilyOfficeWealth();"
content = content.replace(init_call_anchor, init_call_anchor + "\n    initTaxArbitrageCalculator();", 1)

index_path.write_text(content, encoding="utf-8")
print("Successfully injected Tax Alpha & Expense Arbitrage section into static/index.html!")
