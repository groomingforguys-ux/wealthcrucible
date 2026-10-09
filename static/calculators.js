(function () {
  const LTCG_EXEMPT = 125000;
  const LTCG_RATE = 0.125;
  const HARVEST = Math.round(LTCG_EXEMPT * LTCG_RATE);

  function inr(n) {
    const abs = Math.abs(Math.round(n));
    const s = "₹" + abs.toLocaleString("en-IN");
    return n < 0 ? "–" + s : s;
  }
  function inrCr(n) {
    const abs = Math.abs(n);
    if (abs >= 1e7) return (n < 0 ? "–" : "") + "₹" + (abs / 1e7).toFixed(2) + " Cr";
    if (abs >= 1e5) return (n < 0 ? "–" : "") + "₹" + (abs / 1e5).toFixed(2) + " L";
    return inr(n);
  }
  function advisoryFee(capital) {
    if (capital <= 500000) return 7999;
    if (capital <= 1000000) return 12499;
    if (capital <= 2500000) return 18999;
    if (capital <= 5000000) return 24999;
    return 34999;
  }
  function fv(principal, rate, years) {
    return principal * Math.pow(1 + rate, years);
  }
  function annuityFv(pmt, rate, years) {
    if (rate === 0) return pmt * years;
    return pmt * (Math.pow(1 + rate, years) - 1) / rate;
  }

  const state = {
    capital: 1500000,
    years: 15,
    gross: 0.12,
    ter: 0.0175,
    exclusions: [],
    harvestYears: 15,
    harvestRate: 0.12
  };

  const $ = function (id) { return document.getElementById(id); };

  function setText(id, v) {
    const el = $(id);
    if (el) el.textContent = v;
  }

  function renderIndex() {
    const fee = advisoryFee(state.capital);
    const rMf = Math.max(0, state.gross - state.ter);
    const rDi = Math.max(0, state.gross - fee / state.capital);
    const mfEnd = fv(state.capital, rMf, state.years);
    const diEnd = fv(state.capital, rDi, state.years) + annuityFv(HARVEST, rDi, state.years);
    const extra = diEnd - mfEnd;
    const terDrag = state.capital * state.ter;
    const years = [1, 5, 10, 15, 20].filter(function (y) { return y <= Math.max(state.years, 20); });

    setText("di-cap-val", inr(state.capital));
    setText("di-years-val", state.years + " yrs");
    setText("di-gross-val", (state.gross * 100).toFixed(1) + "%");
    setText("di-ter-val", (state.ter * 100).toFixed(2) + "%");
    setText("di-answer", inrCr(extra));
    setText("di-line",
      "On " + inr(state.capital) + " over " + state.years + " years, dropping " +
      (state.ter * 100).toFixed(2) + "% TER and harvesting Section 112A each year leaves " +
      inrCr(extra) + " more. This is compounding arithmetic, not a forecast.")
    );
    setText("di-mf-end", inrCr(mfEnd));
    setText("di-di-end", inrCr(diEnd));
    setText("di-fee", inr(fee));
    setText("di-ter-yr", inr(terDrag));
    setText("di-harvest-yr", inr(HARVEST));

    const tbody = $("di-sheet-body");
    if (tbody) {
      tbody.innerHTML = years.map(function (y) {
        const m = fv(state.capital, rMf, y);
        const d = fv(state.capital, rDi, y) + annuityFv(HARVEST, rDi, y);
        return "<tr><td>" + y + "Y</td><td class='num'>" + inr(m) + "</td><td class='num'>" + inr(d) + "</td><td class='num up'>" + inr(d - m) + "</td></tr>";
      }).join("");
    }

    const note = $("di-ex-note");
    if (note) {
      note.textContent = state.exclusions.length
        ? "Direct indexing drops " + state.exclusions.join(", ") + " and redistributes the weight. A pooled fund cannot."
        : "Tick a name to exclude. Direct indexing can drop a stock; a mutual fund cannot.";
    }

    drawChart("di-chart", state.years, function (y) { return fv(state.capital, rMf, y); }, function (y) {
      return fv(state.capital, rDi, y) + annuityFv(HARVEST, rDi, y);
    });
  }

  function renderHarvest() {
    const r = state.harvestRate;
    const n = state.harvestYears;
    const wasted = HARVEST * n;
    const compounded = annuityFv(HARVEST, r, n);
    setText("tx-years-val", n + " yrs");
    setText("tx-rate-val", (r * 100).toFixed(1) + "%");
    setText("tx-answer", inrCr(compounded));
    setText("tx-line",
      "₹1,25,000 × 12.5% = ₹15,625 of LTCG tax not paid, every year the exemption is used. Reinvested at " +
      (r * 100).toFixed(1) + "% for " + n + " years, that stream becomes " + inrCr(compounded) + "."
    );
    setText("tx-annual", inr(HARVEST));
    setText("tx-wasted", inr(wasted));
    setText("tx-kept", inrCr(compounded));
    setText("tx-formula", "₹1,25,000 × 12.5% = ₹15,625   ·   FV = 15,625 × ((1 + r)^n − 1) / r");

    const bars = $("tx-bars");
    if (bars) {
      const count = 10;
      bars.innerHTML = Array.from({ length: count }, function (_, i) {
        const year = Math.round(((i + 1) / count) * n);
        const on = year <= n;
        const h = 18 + Math.round((annuityFv(HARVEST, r, Math.max(1, year)) / compounded) * 100);
        return "<span class='" + (on ? "on" : "") + "' style='height:" + h + "%' title='Year " + year + "'></span>";
      }).join("");
    }
  }

  function drawChart(id, years, mfFn, diFn) {
    const svg = $(id);
    if (!svg) return;
    const w = 640, h = 220, pad = { l: 44, r: 12, t: 12, b: 28 };
    const pts = years;
    const xs = [];
    const mf = [];
    const di = [];
    for (let y = 0; y <= pts; y++) {
      xs.push(y);
      mf.push(mfFn(y));
      di.push(diFn(y));
    }
    const max = Math.max(di[di.length - 1], mf[mf.length - 1], 1);
    function x(i) { return pad.l + (i / pts) * (w - pad.l - pad.r); }
    function y(v) { return pad.t + (1 - v / max) * (h - pad.t - pad.b); }
    function path(arr) {
      return arr.map(function (v, i) { return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1); }).join(" ");
    }
    const area = path(di) + " L" + x(pts).toFixed(1) + " " + y(0).toFixed(1) + " L" + x(0).toFixed(1) + " " + y(0).toFixed(1) + " Z";
    const ticks = [0, Math.round(pts / 2), pts];
    svg.setAttribute("viewBox", "0 0 " + w + " " + h);
    svg.innerHTML =
      "<rect width='" + w + "' height='" + h + "' fill='transparent'/>" +
      "<path d='" + area + "' fill='rgba(16,138,86,0.10)'/>" +
      "<path d='" + path(mf) + "' fill='none' stroke='#8A3A32' stroke-width='2' stroke-dasharray='4 4' stroke-linecap='round'/>" +
      "<path d='" + path(di) + "' fill='none' stroke='#108A56' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'/>" +
      ticks.map(function (t) {
        return "<text x='" + x(t).toFixed(1) + "' y='" + (h - 8) + "' text-anchor='middle' fill='#78857E' font-size='11' font-family='Sora,sans-serif'>" + t + "Y</text>";
      }).join("") +
      "<text x='8' y='" + (y(max) + 4) + "' fill='#78857E' font-size='10' font-family='JetBrains Mono,monospace'>" + inrCr(max) + "</text>";
  }

  function bindRange(id, key, render, scale) {
    const el = $(id);
    if (!el) return;
    el.addEventListener("input", function () {
      state[key] = scale ? scale(Number(el.value)) : Number(el.value);
      render();
    });
  }

  function switchStudio(key) {
    document.querySelectorAll(".studio").forEach(function (s) { s.classList.toggle("on", s.id === "studio-" + key); });
    document.querySelectorAll(".studio-switch button").forEach(function (b) {
      const on = b.getAttribute("data-studio") === key;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
  }

  function openReserve() {
    const d = $("reserve-drawer");
    if (!d) return;
    d.classList.add("on");
    d.setAttribute("aria-hidden", "false");
    const first = d.querySelector("input");
    if (first) first.focus();
  }
  function closeReserve() {
    const d = $("reserve-drawer");
    if (!d) return;
    d.classList.remove("on");
    d.setAttribute("aria-hidden", "true");
  }

  function submitReserve(evt) {
    evt.preventDefault();
    const name = $("rsv-name");
    const email = $("rsv-email");
    const mobile = $("rsv-mobile");
    const band = $("rsv-band");
    let ok = true;
    function check(el, pred) {
      const wrap = el.closest(".field");
      const good = pred(el.value.trim());
      wrap.classList.toggle("bad", !good);
      if (!good) ok = false;
    }
    check(name, function (v) { return v.length >= 2; });
    check(email, function (v) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); });
    check(mobile, function (v) { return /^\d{10}$/.test(v.replace(/\s/g, "")); });
    if (!ok) return;
    try {
      localStorage.setItem("sapt-priority-access", JSON.stringify({
        name: name.value.trim(),
        email: email.value.trim(),
        mobile: mobile.value.trim(),
        band: band.value,
        at: new Date().toISOString()
      }));
    } catch (e) {}
    $("rsv-form-wrap").classList.add("hide");
    $("rsv-ok").classList.add("on");
  }

  document.querySelectorAll(".studio-switch button").forEach(function (b) {
    b.addEventListener("click", function () { switchStudio(b.getAttribute("data-studio")); });
  });

  bindRange("di-cap", "capital", renderIndex);
  bindRange("di-years", "years", renderIndex);
  bindRange("di-gross", "gross", renderIndex, function (v) { return v / 100; });
  bindRange("di-ter", "ter", renderIndex, function (v) { return v / 100; });
  bindRange("tx-years", "harvestYears", renderHarvest);
  bindRange("tx-rate", "harvestRate", renderHarvest, function (v) { return v / 100; });

  document.querySelectorAll("[data-cap]").forEach(function (b) {
    b.addEventListener("click", function () {
      state.capital = Number(b.getAttribute("data-cap"));
      $("di-cap").value = state.capital;
      document.querySelectorAll("[data-cap]").forEach(function (x) { x.classList.toggle("active", x === b); });
      renderIndex();
    });
  });

  document.querySelectorAll(".ex-chip").forEach(function (b) {
    b.addEventListener("click", function () {
      const tag = b.getAttribute("data-ex");
      b.classList.toggle("on");
      if (b.classList.contains("on")) {
        if (state.exclusions.indexOf(tag) < 0) state.exclusions.push(tag);
      } else {
        state.exclusions = state.exclusions.filter(function (t) { return t !== tag; });
      }
      renderIndex();
    });
  });

  document.querySelectorAll("[data-open-reserve]").forEach(function (b) {
    b.addEventListener("click", openReserve);
  });
  const scrim = document.querySelector(".drawer-scrim");
  const closeBtn = document.querySelector(".drawer-close");
  if (scrim) scrim.addEventListener("click", closeReserve);
  if (closeBtn) closeBtn.addEventListener("click", closeReserve);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeReserve();
  });
  const form = $("rsv-form");
  if (form) form.addEventListener("submit", submitReserve);

  renderIndex();
  renderHarvest();
  window.saptCalcs = { switchStudio: switchStudio, openReserve: openReserve, HARVEST: HARVEST };
})();
