(function () {
  const AGE = { UNDER_35: 8, "35_50": 6, "51_60": 4, OVER_60: 2 };
  const INCOME = { "< ₹25 Lakhs": 3, "₹25L – ₹50L": 5, "₹50L – ₹1 Crore": 7, "₹1 Crore+": 9 };
  const BUFFER = { YES_6M: 8, PARTIAL_3M: 5, MINIMAL: 1 };
  const DEPENDENTS = { NONE: 8, SOME: 5, HIGH: 2 };
  const KNOWLEDGE = { NOVICE: 3, INTERMEDIATE: 6, EXPERIENCED: 8 };
  const HORIZON = { "1_3Y": 2, "3_7Y": 6, "7Y_PLUS": 9 };
  const REFLEX = { DEFENSIVE: 2, BALANCED: 6, AGGRESSIVE: 9 };
  const OBJECTIVE = { PRESERVE: 2, INCOME: 4, GROWTH: 7, MAX_GROWTH: 9 };
  const ORD = { CONSERVATIVE: 0, BALANCED: 1, AGGRESSIVE: 2 };
  const BASKET = { CONSERVATIVE: "SHIELD", BALANCED: "CORE", AGGRESSIVE: "EDGE" };
  const ALLOC = {
    CONSERVATIVE: { equity: 45, debt: 40, gold: 15 },
    BALANCED: { equity: 70, debt: 20, gold: 10 },
    AGGRESSIVE: { equity: 85, debt: 10, gold: 5 }
  };
  const FACTORS = {
    SHIELD: { Quality: 82, "Low vol": 74, Momentum: 28, Size: 18 },
    CORE: { Quality: 70, Momentum: 55, "Low vol": 48, Size: 32 },
    EDGE: { Momentum: 78, Quality: 52, Size: 64, "Low vol": 22 }
  };
  const COPY = {
    CONSERVATIVE: {
      title: "Sapt SHIELD · Capital preservation mandate",
      desc: "Assigned because capacity or tolerance is conservative under SEBI IA suitability rules. SHIELD is the published Direct-plan core book."
    },
    BALANCED: {
      title: "Sapt CORE · Balanced compounding mandate",
      desc: "Assigned because both capacity and tolerance support a balanced equity sleeve. CORE is the published model; debt and gold remain the non-equity buffer."
    },
    AGGRESSIVE: {
      title: "Sapt EDGE · Growth overlay mandate",
      desc: "Assigned only after capacity and tolerance both cleared aggressive gates. EDGE is a concentrated published sleeve. Drawdowns of the published model have historically exceeded 20% and are not capped."
    }
  };

  const answers = {
    capital: 2500000,
    annual_income_tier: "₹25L – ₹50L",
    age_band: "35_50",
    emergency_buffer: "YES_6M",
    investment_horizon: "3_7Y",
    investment_objective: "GROWTH",
    investment_knowledge: "INTERMEDIATE",
    dependents: "SOME",
    loss_scenario_reflex: "BALANCED"
  };

  function mean(vals) {
    return Math.round((vals.reduce(function (a, b) { return a + b; }, 0) / vals.length) * 100) / 100;
  }
  function bandFrom(score) {
    if (score < 4) return "CONSERVATIVE";
    if (score < 7) return "BALANCED";
    return "AGGRESSIVE";
  }
  function inr(n) {
    return "₹" + Math.round(n).toLocaleString("en-IN");
  }

  function score() {
    const capacity = mean([
      AGE[answers.age_band],
      INCOME[answers.annual_income_tier],
      BUFFER[answers.emergency_buffer],
      DEPENDENTS[answers.dependents],
      KNOWLEDGE[answers.investment_knowledge]
    ]);
    const tolerance = mean([
      HORIZON[answers.investment_horizon],
      REFLEX[answers.loss_scenario_reflex],
      OBJECTIVE[answers.investment_objective]
    ]);
    const capBand = bandFrom(capacity);
    const tolBand = bandFrom(tolerance);
    let assigned = ORD[capBand] <= ORD[tolBand] ? capBand : tolBand;
    const gates = [];
    if (answers.investment_horizon === "1_3Y" && assigned !== "CONSERVATIVE") {
      assigned = "CONSERVATIVE";
      gates.push("Horizon 1–3Y caps at conservative");
    }
    if (answers.emergency_buffer === "MINIMAL" && ORD[assigned] > 0) {
      assigned = "CONSERVATIVE";
      gates.push("Minimal emergency buffer caps at conservative");
    }
    if (answers.investment_knowledge === "NOVICE" && assigned === "AGGRESSIVE") {
      assigned = "BALANCED";
      gates.push("Novice knowledge caps at balanced");
    }
    if (answers.age_band === "OVER_60" && assigned === "AGGRESSIVE") {
      assigned = "BALANCED";
      gates.push("Age over 60 caps at balanced");
    }
    return {
      capacity: capacity,
      tolerance: tolerance,
      capBand: capBand,
      tolBand: tolBand,
      assigned: assigned,
      basket: BASKET[assigned],
      alloc: ALLOC[assigned],
      gates: gates,
      copy: COPY[assigned]
    };
  }

  const $ = function (id) { return document.getElementById(id); };

  function renderScore() {
    const r = score();
    $("cap-score").textContent = r.capacity.toFixed(1);
    $("tol-score").textContent = r.tolerance.toFixed(1);
    $("cap-band").textContent = r.capBand.toLowerCase();
    $("tol-band").textContent = r.tolBand.toLowerCase();
    $("cap-meter").style.width = Math.min(100, (r.capacity / 9) * 100) + "%";
    $("tol-meter").style.width = Math.min(100, (r.tolerance / 9) * 100) + "%";
    $("verdict").textContent = r.copy.title;
    $("verdict").className = "verdict " + r.basket;
    $("mandate-desc").textContent = r.copy.desc;
    $("gates").textContent = r.gates.length ? "Gates: " + r.gates.join(". ") + "." : "No hard gates applied.";
    $("eq-pct").textContent = r.alloc.equity.toFixed(0) + "%";
    $("debt-pct").textContent = r.alloc.debt.toFixed(0) + "%";
    $("gold-pct").textContent = r.alloc.gold.toFixed(0) + "%";
    $("eq-fill").style.width = r.alloc.equity + "%";
    $("debt-fill").style.width = r.alloc.debt + "%";
    $("gold-fill").style.width = r.alloc.gold + "%";
    $("cap-display").textContent = inr(answers.capital);
    $("prop-basket").textContent = "Sapt " + r.basket;
    $("prop-title").textContent = r.copy.title;
    $("prop-desc").textContent = r.copy.desc;
    $("prop-eq").textContent = r.alloc.equity.toFixed(0) + "%";
    $("prop-debt").textContent = r.alloc.debt.toFixed(0) + "%";
    $("prop-gold").textContent = r.alloc.gold.toFixed(0) + "%";
    $("prop-eq-fill").style.width = r.alloc.equity + "%";
    $("prop-debt-fill").style.width = r.alloc.debt + "%";
    $("prop-gold-fill").style.width = r.alloc.gold + "%";
    const box = $("factor-box");
    if (box) {
      const f = FACTORS[r.basket];
      box.innerHTML = Object.keys(f).map(function (k) {
        return "<div class='factor'><span>" + k + "</span><b class='num'>" + f[k] + "</b></div>";
      }).join("");
    }
    window._saptProposal = r;
  }

  function bindOpts() {
    document.querySelectorAll(".opts").forEach(function (group) {
      const key = group.getAttribute("data-key");
      group.querySelectorAll("button").forEach(function (btn) {
        btn.addEventListener("click", function () {
          group.querySelectorAll("button").forEach(function (b) { b.classList.remove("on"); });
          btn.classList.add("on");
          answers[key] = btn.getAttribute("data-val");
          renderScore();
        });
      });
    });
    const cap = $("cap-slider");
    if (cap) {
      cap.addEventListener("input", function () {
        answers.capital = Number(cap.value);
        renderScore();
      });
    }
  }

  function switchView(name) {
    document.querySelectorAll(".view").forEach(function (v) { v.classList.toggle("on", v.id === "view-" + name); });
    document.querySelectorAll(".modes button, .mobile-modes button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-view") === name);
    });
  }

  function toast(msg) {
    const el = $("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("on");
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.classList.remove("on"); }, 2800);
  }

  function exportIps() {
    const r = window._saptProposal;
    const name = ($("client-name") && $("client-name").value.trim()) || "Client";
    const broker = ($("client-broker") && $("client-broker").value) || "ZERODHA";
    const text = [
      "INVESTMENT POLICY STATEMENT",
      "Sapt Alpha by Crucible Technologies Pvt. Ltd.",
      "SEBI RA INH000012345 · Non-discretionary advice",
      "",
      "Client: " + name,
      "Capital: " + inr(answers.capital),
      "Broker / Demat: " + broker,
      "Assigned sleeve: " + r.basket,
      "Risk profile: " + r.assigned,
      "Capacity " + r.capacity.toFixed(1) + " (" + r.capBand + ") · Tolerance " + r.tolerance.toFixed(1) + " (" + r.tolBand + ")",
      "Allocation: equity " + r.alloc.equity + "% / debt " + r.alloc.debt + "% / gold " + r.alloc.gold + "%",
      r.gates.length ? "Gates: " + r.gates.join("; ") : "Gates: none",
      "",
      r.copy.title,
      r.copy.desc,
      "",
      "Orders execute only after client confirmation in the client's own Demat.",
      "Published model backtests are not indicative of future results.",
      "Scored under SEBI IA Regulations 16 and 17. Retain five years."
    ].join("\n");
    const blob = new Blob([text], { type: "text/plain" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "SaptAlpha_IPS_" + name.replace(/\s+/g, "_") + ".txt";
    a.click();
    URL.revokeObjectURL(a.href);
    toast("IPS downloaded.");
  }

  function sendMandate() {
    const r = window._saptProposal;
    const name = ($("client-name") && $("client-name").value.trim()) || "Client";
    const msg = "Sapt Alpha 1-tap mandate for " + name + ": sleeve " + r.basket +
      " (" + r.assigned.toLowerCase() + "). Equity " + r.alloc.equity + "% / debt " + r.alloc.debt +
      "% / gold " + r.alloc.gold + "%. Confirm in your own Demat. No pooled custody.";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(msg).then(function () {
        toast("Mandate text copied. Send it to the client.");
      }).catch(function () { toast(msg); });
    } else {
      toast("Mandate ready: " + msg);
    }
  }

  const CA_KEY = "sapt-ca-referrals";
  function loadCa() {
    try { return JSON.parse(localStorage.getItem(CA_KEY) || "null") || seedCa(); }
    catch (e) { return seedCa(); }
  }
  function seedCa() {
    const rows = [
      { firm: "Mehta & Co.", city: "Mumbai", clients: 6, split: 20, book: 1800000 },
      { firm: "Rao Desai Associates", city: "Bengaluru", clients: 4, split: 15, book: 920000 },
      { firm: "Iyer Wealth Desk", city: "Chennai", clients: 3, split: 18, book: 740000 }
    ];
    saveCa(rows);
    return rows;
  }
  function saveCa(rows) {
    try { localStorage.setItem(CA_KEY, JSON.stringify(rows)); } catch (e) {}
  }
  function renderCa() {
    const rows = loadCa();
    const body = $("ca-body");
    if (!body) return;
    if (!rows.length) {
      body.innerHTML = "<tr><td colspan='6' class='empty'>No empanelled firms yet.</td></tr>";
    } else {
      body.innerHTML = rows.map(function (r, i) {
        return "<tr><td>" + r.firm + "</td><td>" + r.city + "</td><td class='num'>" + r.clients +
          "</td><td class='num'>" + r.split + "%</td><td class='num'>" + inr(r.book) +
          "</td><td><button type='button' class='btn' data-del='" + i + "'>Remove</button></td></tr>";
      }).join("");
    }
    const clients = rows.reduce(function (s, r) { return s + r.clients; }, 0);
    const book = rows.reduce(function (s, r) { return s + r.book; }, 0);
    const split = rows.length ? Math.round(rows.reduce(function (s, r) { return s + r.split; }, 0) / rows.length) : 0;
    $("kpi-firms").textContent = String(rows.length);
    $("kpi-clients").textContent = String(clients);
    $("kpi-split").textContent = split + "%";
    $("kpi-book").textContent = inr(book);
    body.querySelectorAll("[data-del]").forEach(function (b) {
      b.addEventListener("click", function () {
        const next = loadCa();
        next.splice(Number(b.getAttribute("data-del")), 1);
        saveCa(next);
        renderCa();
        toast("Firm removed from this session book.");
      });
    });
  }
  function addCa(evt) {
    evt.preventDefault();
    const firm = $("ca-firm").value.trim();
    const city = $("ca-city").value.trim();
    const split = Number($("ca-split").value);
    if (firm.length < 2 || city.length < 2 || !(split > 0 && split <= 50)) {
      toast("Firm, city, and a split between 1 and 50 are required.");
      return;
    }
    const rows = loadCa();
    rows.push({ firm: firm, city: city, clients: 0, split: split, book: 0 });
    saveCa(rows);
    $("ca-firm").value = "";
    $("ca-city").value = "";
    renderCa();
    toast("Firm empanelled on this desk.");
  }

  document.querySelectorAll(".modes button, .mobile-modes button").forEach(function (b) {
    b.addEventListener("click", function () { switchView(b.getAttribute("data-view")); });
  });
  const openProp = $("btn-open-proposal");
  if (openProp) openProp.addEventListener("click", function () { switchView("proposal"); });
  const ips = $("btn-ips");
  const mandate = $("btn-mandate");
  const caForm = $("ca-form");
  if (ips) ips.addEventListener("click", exportIps);
  if (mandate) mandate.addEventListener("click", sendMandate);
  if (caForm) caForm.addEventListener("submit", addCa);

  bindOpts();
  renderScore();
  renderCa();
})();
