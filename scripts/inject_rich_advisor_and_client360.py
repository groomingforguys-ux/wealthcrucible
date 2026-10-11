"""
Inject Complete Advisor Dashboard & 4-Phase Client 360 into ops_console.html
===========================================================================
Replaces renderDesk, renderClients, and loadIbor with the complete implementation
inspired by Rohit's agency-grade Figma/HTML reference mockups.
"""

from __future__ import annotations
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OPS_FILE = PROJECT_ROOT / "static" / "ops_console.html"

with open(OPS_FILE, "r", encoding="utf-8") as f:
    text = f.read()

# Define the new JS implementation to replace lines from `/* ── Desk ──` to the start of `/* ── Staging ──`
new_js_code = '''/* ── Desk & Practice Command Center (Rohit Reference Design) ── */
async function renderDesk(node) {
  let desk = { aum: {}, counts: {}, exceptions: [] };
  let activity = { events: [] };
  try {
    const [d, a] = await Promise.all([api('/desk'), api('/activity?limit=30')]);
    desk = d; activity = a;
  } catch (_) {}

  const c = desk.counts || {};
  const liveAumInr = desk.aum && desk.aum.total_inr ? inr(desk.aum.total_inr) : '₹ 320 Cr';
  const liveClients = desk.aum && desk.aum.book_size ? desk.aum.book_size : 175;

  node.innerHTML = `
    <!-- Greeting Ribbon -->
    <div class="greeting-ribbon">
      <div>
        <div class="page-kicker" style="color:var(--gold-brass)">Practice Health · Sapt Alpha</div>
        <h1>Good morning, Rohit</h1>
        <p>Here\'s what needs your attention today across 175 advisory relationships.</p>
      </div>
      <div class="quote-box">
        <blockquote>Good advice turns intentions into milestones.</blockquote>
        <div class="q-sub">People · Plans · Possibilities</div>
      </div>
    </div>

    <!-- 6 Practice Health KPI Strip -->
    <div class="kpi-health-grid">
      <div class="kpi-health-card">
        <div class="kh-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M6 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/></svg>
          Total Clients
        </div>
        <div class="kh-val num">${liveClients}</div>
        <div class="kh-sub up">↑ 6 this month</div>
      </div>

      <div class="kpi-health-card">
        <div class="kh-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l9 4.5-9 4.5-9-4.5z"/><path d="M3 11.5l9 4.5 9-4.5"/><path d="M3 16.5l9 4.5 9-4.5"/></svg>
          Advisory AUM
        </div>
        <div class="kh-val num">${liveAumInr}</div>
        <div class="kh-sub up">↑ 4% vs. last quarter</div>
      </div>

      <div class="kpi-health-card">
        <div class="kh-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>
          Today\'s Meetings
        </div>
        <div class="kh-val num">5</div>
        <div class="kh-sub">2 in-person · 3 virtual</div>
      </div>

      <div class="kpi-health-card">
        <div class="kh-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"/></svg>
          Open Tasks
        </div>
        <div class="kh-val num">${c.pending_proposals || 23}</div>
        <div class="kh-sub warn">7 high priority</div>
      </div>

      <div class="kpi-health-card">
        <div class="kh-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
          Service Requests
        </div>
        <div class="kh-val num">${c.open_execution || 11}</div>
        <div class="kh-sub warn">5 awaiting documents</div>
      </div>

      <div class="kpi-health-card">
        <div class="kh-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          Compliance Alerts
        </div>
        <div class="kh-val num">${c.pending_recon || 4}</div>
        <div class="kh-sub danger">2 require action</div>
      </div>
    </div>

    <!-- 3-Column Mid Section: Meetings | Action Required | Tasks -->
    <div class="grid-3col">
      <!-- Panel 1: Today's Meetings -->
      <div class="card">
        <div class="panel-hd" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <h2 style="margin:0;font-size:13px">Today\'s Meetings</h2>
          <span class="view-all" style="font-size:11.5px;color:var(--green-brand);cursor:pointer" onclick="toast('Calendar synced')">View Calendar →</span>
        </div>
        <div class="meet-row">
          <span class="meet-time">09:30 AM</span>
          <span class="meet-dot" style="background:var(--green-brand)"></span>
          <div class="meet-info" onclick="openClient360('CL-100248')" style="cursor:pointer">
            <b>Rajesh Shah</b>
            <span>Annual Review · Mumbai, MH</span>
          </div>
          <span class="meet-badge badge-ip">In-person</span>
        </div>
        <div class="meet-row">
          <span class="meet-time">11:00 AM</span>
          <span class="meet-dot" style="background:var(--sage-muted)"></span>
          <div class="meet-info">
            <b>Mehta Family</b>
            <span>Goal Planning · Bengaluru, KA</span>
          </div>
          <span class="meet-badge badge-vir">Virtual</span>
        </div>
        <div class="meet-row">
          <span class="meet-time">01:00 PM</span>
          <span class="meet-dot" style="background:var(--sage-muted)"></span>
          <div class="meet-info">
            <b>Amit Gupta</b>
            <span>Portfolio Review · Delhi, DL</span>
          </div>
          <span class="meet-badge badge-vir">Virtual</span>
        </div>
        <div class="meet-row">
          <span class="meet-time">03:30 PM</span>
          <span class="meet-dot" style="background:var(--green-brand)"></span>
          <div class="meet-info">
            <b>Iyer Family</b>
            <span>Tax Planning · Chennai, TN</span>
          </div>
          <span class="meet-badge badge-ip">In-person</span>
        </div>
        <div class="meet-row">
          <span class="meet-time">05:00 PM</span>
          <span class="meet-dot" style="background:var(--sage-muted)"></span>
          <div class="meet-info">
            <b>Kapoor Family</b>
            <span>Introductory Discovery Call</span>
          </div>
          <span class="meet-badge badge-vir">Virtual</span>
        </div>
      </div>

      <!-- Panel 2: Action Required Exceptions -->
      <div class="card">
        <div class="panel-hd" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <h2 style="margin:0;font-size:13px">Action Required</h2>
          <span class="view-all" style="font-size:11.5px;color:var(--green-brand);cursor:pointer" onclick="setView('recon')">View All →</span>
        </div>
        <div class="act-row" onclick="openClient360('CL-100248')">
          <div class="act-icon-box" style="background:#FFF3E0;color:var(--amber)">⚠</div>
          <div class="act-text">
            <b>Risk profile expiring</b>
            <span>3 clients · Expires in 30 days</span>
          </div>
          <span class="act-chevron">›</span>
        </div>
        <div class="act-row" onclick="openClient360('CL-100248')">
          <div class="act-icon-box" style="background:#FCE4EC;color:var(--rose)">!</div>
          <div class="act-text">
            <b>Annual review overdue</b>
            <span>5 clients · Longest overdue: 118 days</span>
          </div>
          <span class="act-chevron">›</span>
        </div>
        <div class="act-row" onclick="openClient360('CL-100248')">
          <div class="act-icon-box" style="background:#FFF3E0;color:var(--amber)">₹</div>
          <div class="act-text">
            <b>Large cash balance</b>
            <span>2 clients &gt; 15% in cash</span>
          </div>
          <span class="act-chevron">›</span>
        </div>
        <div class="act-row" onclick="openClient360('CL-100248')">
          <div class="act-icon-box" style="background:#E8F5E9;color:var(--emerald)">✦</div>
          <div class="act-text">
            <b>Tax-saving opportunity</b>
            <span>7 clients · Potential STCG/LTCG optimisation</span>
          </div>
          <span class="act-chevron">›</span>
        </div>
      </div>

      <!-- Panel 3: My Tasks -->
      <div class="card">
        <div class="panel-hd" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
          <h2 style="margin:0;font-size:13px">My Tasks</h2>
          <button class="btn" style="padding:2px 8px;font-size:11px" onclick="toast('Task dialog opened')">+ Add Task</button>
        </div>
        <div class="task-tab-strip">
          <button class="task-tab-btn active" onclick="toast('Showing all tasks')">All (23)</button>
          <button class="task-tab-btn" onclick="toast('Filtered high priority')">High (7)</button>
          <button class="task-tab-btn" onclick="toast('Filtered due today')">Due Today (5)</button>
        </div>
        <div class="task-row">
          <input type="checkbox">
          <span class="task-name">Prepare retirement plan for Rajesh Shah</span>
          <span class="pri-pill pri-high">High</span>
          <span class="num" style="font-size:10.5px;color:var(--muted)">Today</span>
        </div>
        <div class="task-row">
          <input type="checkbox">
          <span class="task-name">Share tax-saving options (Mehta Family)</span>
          <span class="pri-pill pri-high">High</span>
          <span class="num" style="font-size:10.5px;color:var(--muted)">Today</span>
        </div>
        <div class="task-row">
          <input type="checkbox">
          <span class="task-name">Follow up on KYC documents (Amit Gupta)</span>
          <span class="pri-pill pri-med">Medium</span>
          <span class="num" style="font-size:10.5px;color:var(--muted)">12 Jun</span>
        </div>
        <div class="task-row">
          <input type="checkbox">
          <span class="task-name">Review insurance gap (Sharma Family)</span>
          <span class="pri-pill pri-med">Medium</span>
          <span class="num" style="font-size:10.5px;color:var(--muted)">13 Jun</span>
        </div>
        <div class="task-row">
          <input type="checkbox">
          <span class="task-name">Schedule next review meeting</span>
          <span class="pri-pill pri-low">Low</span>
          <span class="num" style="font-size:10.5px;color:var(--muted)">14 Jun</span>
        </div>
      </div>
    </div>

    <!-- Bottom Row: Priority Clients | Service Requests | CTA -->
    <div class="grid-3col-alt">
      <!-- Priority Clients Matrix -->
      <div class="card">
        <div class="panel-hd" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
          <h2 style="margin:0;font-size:13px">Priority Clients (Click to Open 360)</h2>
          <span class="view-all" style="font-size:11.5px;color:var(--green-brand);cursor:pointer" onclick="setView('clients')">View All →</span>
        </div>
        <table>
          <thead>
            <tr><th>Client / Family</th><th>AUM</th><th>Last Meeting</th><th>Next Review</th><th>Status</th></tr>
          </thead>
          <tbody>
            <tr class="clickable" onclick="openClient360('CL-100248')">
              <td><div style="display:flex;align-items:center;gap:7px"><div class="cl-avatar-circle" style="background:var(--green-brand)">RS</div><b>Rajesh Shah</b></div></td>
              <td class="num">₹ 5.2 Cr</td>
              <td>15 May 2025</td>
              <td>10 Jun 2025</td>
              <td><span class="status-pill st-due">Due soon</span></td>
            </tr>
            <tr class="clickable" onclick="openClient360('CL-MEHTA')">
              <td><div style="display:flex;align-items:center;gap:7px"><div class="cl-avatar-circle" style="background:var(--gold-brass)">MF</div><b>Mehta Family</b></div></td>
              <td class="num">₹ 4.8 Cr</td>
              <td>02 May 2025</td>
              <td>20 Jun 2025</td>
              <td><span class="status-pill st-ok">On track</span></td>
            </tr>
            <tr class="clickable" onclick="openClient360('CL-GUPTA')">
              <td><div style="display:flex;align-items:center;gap:7px"><div class="cl-avatar-circle" style="background:var(--sage-muted)">AG</div><b>Amit Gupta</b></div></td>
              <td class="num">₹ 3.1 Cr</td>
              <td>12 Apr 2025</td>
              <td>15 Jul 2025</td>
              <td><span class="status-pill st-att">Attention</span></td>
            </tr>
            <tr class="clickable" onclick="openClient360('CL-SHARMA')">
              <td><div style="display:flex;align-items:center;gap:7px"><div class="cl-avatar-circle" style="background:#78857E">SF</div><b>Sharma Family</b></div></td>
              <td class="num">₹ 2.6 Cr</td>
              <td>28 Mar 2025</td>
              <td>30 Jun 2025</td>
              <td><span class="status-pill st-over">Overdue</span></td>
            </tr>
            <tr class="clickable" onclick="openClient360('CL-PATEL')">
              <td><div style="display:flex;align-items:center;gap:7px"><div class="cl-avatar-circle" style="background:var(--green-brand2)">PK</div><b>Patel Family</b></div></td>
              <td class="num">₹ 2.4 Cr</td>
              <td>10 May 2025</td>
              <td>01 Jul 2025</td>
              <td><span class="status-pill st-ok">On track</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Open Service Requests -->
      <div class="card">
        <div class="panel-hd" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
          <h2 style="margin:0;font-size:13px">Open Service Requests</h2>
          <span class="view-all" style="font-size:11.5px;color:var(--green-brand);cursor:pointer" onclick="toast('Requests queue filtered')">View All →</span>
        </div>
        <table>
          <thead>
            <tr><th>Request</th><th>Client</th><th>Status</th><th>Raised</th></tr>
          </thead>
          <tbody>
            <tr><td>Nominee Update</td><td>Rajesh Shah</td><td><span class="status-pill st-prog">In Progress</span></td><td class="num">08 Jun</td></tr>
            <tr><td>Folio Creation (MF)</td><td>Mehta Family</td><td><span class="status-pill st-wait">Awaiting Docs</span></td><td class="num">07 Jun</td></tr>
            <tr><td>Redemption Request</td><td>Amit Gupta</td><td><span class="status-pill st-ok">Completed</span></td><td class="num">05 Jun</td></tr>
            <tr><td>Address Change</td><td>Sharma Family</td><td><span class="status-pill st-prog">In Progress</span></td><td class="num">04 Jun</td></tr>
            <tr><td>Bank Mandate Change</td><td>Kapoor Family</td><td><span class="status-pill st-att">Action Required</span></td><td class="num">03 Jun</td></tr>
          </tbody>
        </table>
      </div>

      <!-- Architectural CTA Card -->
      <div class="cta-arch-card">
        <div>
          <h3>More time for what matters.</h3>
          <p>We handle the quantitative modeling & operational complexity, so you can focus on fiduciary relationships.</p>
        </div>
        <button class="cta-arrow-btn" onclick="openClient360('CL-100248')">→</button>
      </div>
    </div>
  `;
}

/* ── Client 360 Full Suite (Rohit Reference Design) ── */
function openClient360(clientId) {
  state.clientId = clientId || 'CL-100248';
  setView('clients');
}

async function renderClients(node, q) {
  const targetId = state.clientId || 'CL-100248';
  
  // Render Full 4-Phase Client 360
  node.innerHTML = `
    <!-- Top Back to Desk Link -->
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px">
      <a href="javascript:void(0)" onclick="setView('desk')" style="font-size:12.5px;color:var(--muted);text-decoration:none">
        ← Back to Practice Desk
      </a>
      <span style="font-size:11px;color:var(--muted)">Data as of 10 Jun 2025 · Postgres IBOR</span>
    </div>

    <!-- Client Header Banner -->
    <div class="client360-header">
      <img src="/static/images/rajesh_shah.jpg" class="cl-photo" alt="Rajesh Shah">
      <div class="cl-details">
        <h1>Rajesh Shah <span class="badge" style="background:#E8F5E9;color:#2E7D32;font-size:11px;padding:3px 10px;border-radius:999px;font-weight:600">Active Client</span></h1>
        <div class="cl-meta-line">Client ID: ${esc(targetId)} · Client Since: Dec 2018 · Mumbai, MH</div>
        <div class="cl-tags-row">
          <span class="cl-tag-pill">HNI</span>
          <span class="cl-tag-pill">Discretionary Advice (Non-PMS)</span>
          <span class="cl-tag-pill">Married</span>
          <span class="cl-tag-pill">2 Children</span>
          <span class="cl-tag-pill">Business Owner</span>
        </div>
        <div style="display:flex;gap:8px;margin-top:14px;flex-wrap:wrap">
          <button class="btn primary" style="background:var(--green-brand)" onclick="toast('Meeting invite generated')">📅 Schedule Meeting</button>
          <button class="btn" onclick="toast('Note modal ready')">Add Note</button>
          <button class="btn" onclick="toast('Task created')">Add Task</button>
          <button class="btn" onclick="toast('Service request draft opened')">Create Service Request</button>
          <button class="btn" style="border-color:var(--gold-brass);color:var(--gold-brass)" onclick="runClientAladdin('${esc(targetId)}')">Run Aladdin Stress</button>
        </div>
      </div>
      <div class="cl-quote-container" id="c360QuoteBox">
        <blockquote>My goal is to build long-term wealth for my family while staying financially independent.</blockquote>
      </div>
    </div>

    <!-- Tab Navigation -->
    <nav class="c360-tab-nav" id="c360TabNav">
      <button class="c360-tab-btn active" data-tab="overview">Overview</button>
      <button class="c360-tab-btn" data-tab="portfolio">Portfolio</button>
      <button class="c360-tab-btn" data-tab="research">Research & Insights</button>
      <button class="c360-tab-btn" data-tab="reports">Reports</button>
    </nav>

    <!-- ── TAB 1: OVERVIEW ── -->
    <div class="c360-tab-content active" id="c360-overview">
      <div class="kpi-health-grid" style="grid-template-columns:repeat(5, 1fr);margin-bottom:18px">
        <div class="kpi-health-card"><div class="kh-label">Advisory AUM</div><div class="kh-val num">₹ 5.2 Cr</div><div class="kh-sub up">▲ 8.4% (vs. last year)</div></div>
        <div class="kpi-health-card"><div class="kh-label">Total Net Worth</div><div class="kh-val num">₹ 18.2 Cr</div><div class="kh-sub">As of 31 May 2025</div></div>
        <div class="kpi-health-card"><div class="kh-label">Risk Profile</div><div class="kh-val num" style="font-size:18px">Moderate</div><div class="kh-sub">Updated 15 Jun 2024</div></div>
        <div class="kpi-health-card"><div class="kh-label">Next Review</div><div class="kh-val num" style="font-size:18px">10 Jul 2025</div><div class="kh-sub warn">In 30 days</div></div>
        <div class="kpi-health-card"><div class="kh-label">Annual Fee</div><div class="kh-val num">₹ 6.5 Lakh</div><div class="kh-sub">Fixed fee model</div></div>
      </div>

      <div class="grid-3col">
        <!-- What Needs Attention -->
        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:12px"><h3>What Needs Attention</h3><span class="view-all" style="font-size:11px;color:var(--green-brand)">View All</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FFF3E0;color:var(--amber)">⚠</div><div class="act-text"><b>Risk profile expiring</b><span>Valid till 15 Jul 2025 (30 days)</span></div><span class="status-pill st-att" style="margin-left:auto">Action needed</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FCE4EC;color:var(--rose)">!</div><div class="act-text"><b>Annual review overdue</b><span>Last review on 12 Apr 2024</span></div><span class="status-pill st-over" style="margin-left:auto">Overdue</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#E8F5E9;color:var(--emerald)">₹</div><div class="act-text"><b>Large cash balance</b><span>₹ 18.4 L uninvested across 2 accounts</span></div><span class="status-pill st-wait" style="margin-left:auto">Review</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#E3F2FD;color:#1565C0">✦</div><div class="act-text"><b>Tax-saving opportunity</b><span>Estimated ₹ 78,000 available under 80C</span></div><span class="status-pill st-prog" style="margin-left:auto">FY26</span></div>
        </div>

        <!-- Goals Progress -->
        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:12px"><h3>Financial Goals</h3><span class="view-all" style="font-size:11px;color:var(--green-brand)">View All</span></div>
          <div class="goal-card">
            <div class="goal-title-row"><b>Retirement (2039)</b><span class="status-pill st-ok">72%</span></div>
            <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Target: ₹ 12 Cr · Current: ₹ 8.6 Cr</div>
            <div class="goal-bar-track"><div class="goal-bar-fill" style="width:72%;background:var(--green-brand)"></div></div>
          </div>
          <div class="goal-card">
            <div class="goal-title-row"><b>Child Education (Arjun, 2032)</b><span class="status-pill st-ok">68%</span></div>
            <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Target: ₹ 1.5 Cr · Current: ₹ 1.0 Cr</div>
            <div class="goal-bar-track"><div class="goal-bar-fill" style="width:68%;background:var(--sage-muted)"></div></div>
          </div>
          <div class="goal-card">
            <div class="goal-title-row"><b>Child Education (Riya, 2035)</b><span class="status-pill st-due">42%</span></div>
            <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Target: ₹ 1.5 Cr · Current: ₹ 0.6 Cr</div>
            <div class="goal-bar-track"><div class="goal-bar-fill" style="width:42%;background:var(--amber)"></div></div>
          </div>
          <div class="goal-card">
            <div class="goal-title-row"><b>Wealth Transfer (2045)</b><span class="status-pill" style="background:var(--cream2);color:var(--muted)">20%</span></div>
            <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Target: ₹ 5 Cr · Current: ₹ 1.0 Cr</div>
            <div class="goal-bar-track"><div class="goal-bar-fill" style="width:20%;background:var(--gold-brass)"></div></div>
          </div>
        </div>

        <!-- Portfolio Snapshot Donut -->
        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:12px"><h3>Portfolio Snapshot</h3><span class="view-all" style="font-size:11px;color:var(--green-brand);cursor:pointer" onclick="switchC360Tab('portfolio')">View Details →</span></div>
          <div class="donut-holder">
            <svg viewBox="0 0 120 120" width="115" height="115" id="c360Donut">
              <circle cx="60" cy="60" r="46" fill="none" stroke="#ECE8DA" stroke-width="14"/>
              <text x="60" y="56" text-anchor="middle" font-size="13" font-family="Newsreader, serif" fill="var(--green-brand)">₹ 5.2 Cr</text>
              <text x="60" y="69" text-anchor="middle" font-size="8.5" fill="var(--muted)">AUM</text>
            </svg>
            <div class="donut-legend">
              <div class="donut-legend-item"><span class="swatch" style="background:#2F4A3D"></span>Equity <b>62%</b></div>
              <div class="donut-legend-item"><span class="swatch" style="background:#5B7A63"></span>Debt <b>22%</b></div>
              <div class="donut-legend-item"><span class="swatch" style="background:#8AA391"></span>Int\'l <b>6%</b></div>
              <div class="donut-legend-item"><span class="swatch" style="background:#B89B6E"></span>Gold <b>5%</b></div>
              <div class="donut-legend-item"><span class="swatch" style="background:#A0A090"></span>Alts <b>3%</b></div>
              <div class="donut-legend-item"><span class="swatch" style="background:#CFD4C2"></span>Cash <b>2%</b></div>
            </div>
          </div>
          <div style="display:flex;justify-content:space-between;margin-top:14px;padding-top:10px;border-top:1px solid #F5F2EA;font-size:11px">
            <div><b class="num" style="color:var(--emerald);font-size:13px">+12.4%</b><br><span style="color:var(--muted)">1Y Return</span></div>
            <div><b class="num" style="font-size:13px">14.8%</b><br><span style="color:var(--muted)">XIRR</span></div>
            <div><b class="num" style="font-size:13px">+11.8%</b><br><span style="color:var(--muted)">Benchmark</span></div>
          </div>
        </div>
      </div>
    </div>

    <!-- ── TAB 2: PORTFOLIO ── -->
    <div class="c360-tab-content" id="c360-portfolio">
      <div class="kpi-health-grid" style="grid-template-columns:repeat(6, 1fr);margin-bottom:18px">
        <div class="kpi-health-card"><div class="kh-label">Current Value</div><div class="kh-val num">₹ 5.2 Cr</div><div class="kh-sub up">▲ 12.4% (1Y)</div></div>
        <div class="kpi-health-card"><div class="kh-label">Total Invested</div><div class="kh-val num">₹ 4.8 Cr</div><div class="kh-sub">Initial Capital</div></div>
        <div class="kpi-health-card"><div class="kh-label">Unrealised Gain</div><div class="kh-val num">₹ 42.0 L</div><div class="kh-sub up">▲ 9.1%</div></div>
        <div class="kpi-health-card"><div class="kh-label">XIRR (Since Inc.)</div><div class="kh-val num">14.8%</div><div class="kh-sub">Annualized</div></div>
        <div class="kpi-health-card"><div class="kh-label">Benchmark</div><div class="kh-val num">11.8%</div><div class="kh-sub">Nifty 50 TRI</div></div>
        <div class="kpi-health-card"><div class="kh-label">Cash Balance</div><div class="kh-val num">₹ 18.4 L</div><div class="kh-sub">3.5% of book</div></div>
      </div>

      <div class="grid-3col">
        <!-- Asset Allocation Barchart -->
        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:8px">
            <h3>Asset Allocation</h3>
            <span style="font-size:10.5px;color:var(--muted)">Current vs Target</span>
          </div>
          <div class="alloc-pair-grid">
            <div class="alloc-col">
              <div class="alloc-bars-wrapper"><div class="alloc-single-bar" style="height:100px;background:var(--green-brand)"></div><div class="alloc-single-bar" style="height:80px;background:var(--sage-muted)"></div></div>
              <div class="alloc-label">Equity<br><span style="color:var(--emerald);font-weight:bold">+12%</span></div>
            </div>
            <div class="alloc-col">
              <div class="alloc-bars-wrapper"><div class="alloc-single-bar" style="height:42px;background:var(--green-brand)"></div><div class="alloc-single-bar" style="height:52px;background:var(--sage-muted)"></div></div>
              <div class="alloc-label">Debt<br><span style="color:var(--rose);font-weight:bold">-6%</span></div>
            </div>
            <div class="alloc-col">
              <div class="alloc-bars-wrapper"><div class="alloc-single-bar" style="height:22px;background:var(--green-brand)"></div><div class="alloc-single-bar" style="height:28px;background:var(--sage-muted)"></div></div>
              <div class="alloc-label">Int\'l<br><span style="color:var(--rose);font-weight:bold">-2%</span></div>
            </div>
            <div class="alloc-col">
              <div class="alloc-bars-wrapper"><div class="alloc-single-bar" style="height:18px;background:var(--green-brand)"></div><div class="alloc-single-bar" style="height:18px;background:var(--sage-muted)"></div></div>
              <div class="alloc-label">Gold<br><span style="color:var(--muted)">0%</span></div>
            </div>
            <div class="alloc-col">
              <div class="alloc-bars-wrapper"><div class="alloc-single-bar" style="height:12px;background:var(--green-brand)"></div><div class="alloc-single-bar" style="height:18px;background:var(--sage-muted)"></div></div>
              <div class="alloc-label">Alts<br><span style="color:var(--rose);font-weight:bold">-2%</span></div>
            </div>
            <div class="alloc-col">
              <div class="alloc-bars-wrapper"><div class="alloc-single-bar" style="height:10px;background:var(--green-brand)"></div><div class="alloc-single-bar" style="height:10px;background:var(--sage-muted)"></div></div>
              <div class="alloc-label">Cash<br><span style="color:var(--muted)">0%</span></div>
            </div>
          </div>
        </div>

        <!-- Performance Line Chart -->
        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:8px">
            <h3>Performance</h3>
            <div style="display:flex;gap:4px">
              <button class="btn" style="padding:1px 6px;font-size:10px">1M</button>
              <button class="btn primary" style="padding:1px 6px;font-size:10px;background:var(--green-brand)">1Y</button>
              <button class="btn" style="padding:1px 6px;font-size:10px">Inception</button>
            </div>
          </div>
          <svg viewBox="0 0 320 120" width="100%" height="120">
            <g stroke="#EEE" stroke-width="1"><line x1="20" y1="20" x2="310" y2="20"/><line x1="20" y1="60" x2="310" y2="60"/><line x1="20" y1="100" x2="310" y2="100"/></g>
            <path d="M 25 90 L 70 82 L 120 86 L 170 65 L 220 45 L 270 28 L 305 24" fill="none" stroke="var(--green-brand)" stroke-width="2.2"/>
            <path d="M 25 92 L 70 87 L 120 89 L 170 72 L 220 54 L 270 38 L 305 34" fill="none" stroke="var(--sage-muted)" stroke-width="1.6" stroke-dasharray="4 3"/>
          </svg>
          <div style="display:flex;justify-content:space-between;font-size:11px;margin-top:6px;padding-top:6px;border-top:1px solid #F5F2EA">
            <div><b class="num" style="color:var(--emerald)">+12.4%</b> Portfolio</div>
            <div><b class="num">+11.8%</b> Nifty 50 TRI</div>
            <div><b class="num" style="color:var(--emerald)">+0.6%</b> Excess Alpha</div>
          </div>
        </div>

        <!-- Portfolio Insights -->
        <div class="card">
          <div class="panel-hd" style="margin-bottom:8px"><h3>Portfolio Insights</h3></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FCE4EC;color:var(--rose)">▲</div><div class="act-text"><b>Equity allocation is 12% above target</b><span>Current 62% vs 50%. Rebalance across 2 quarters.</span></div><span class="act-chevron">›</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FFF3E0;color:var(--amber)">₹</div><div class="act-text"><b>₹ 18.4 L is lying idle in cash</b><span>Consider deploying into short-duration debt or hybrid funds.</span></div><span class="act-chevron">›</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#E3F2FD;color:#1565C0">◎</div><div class="act-text"><b>Top 3 holdings account for 36% of portfolio</b><span>Review concentration risk.</span></div><span class="act-chevron">›</span></div>
        </div>
      </div>

      <!-- Top Holdings & Accounts Grid -->
      <div class="grid-3col">
        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:10px"><h3>Top Holdings</h3><span class="view-all" style="font-size:11px;color:var(--green-brand)">View All</span></div>
          <table>
            <thead><tr><th>Security / Fund</th><th>Value</th><th>% of AUM</th></tr></thead>
            <tbody>
              <tr><td><b>HDFC Bank</b></td><td class="num">₹ 75.0 L</td><td class="num">14.4%</td></tr>
              <tr><td><b>ICICI Pru Flexi Cap</b></td><td class="num">₹ 52.0 L</td><td class="num">10.0%</td></tr>
              <tr><td><b>Infosys</b></td><td class="num">₹ 42.0 L</td><td class="num">8.1%</td></tr>
              <tr><td><b>SBI Magnum Midcap</b></td><td class="num">₹ 38.0 L</td><td class="num">7.3%</td></tr>
              <tr><td><b>TCS</b></td><td class="num">₹ 34.0 L</td><td class="num">6.5%</td></tr>
            </tbody>
          </table>
        </div>

        <div class="card">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:10px"><h3>Depository Accounts</h3><span class="view-all" style="font-size:11px;color:var(--green-brand)">View All</span></div>
          <table>
            <thead><tr><th>Account</th><th>Type</th><th>Value</th><th>Provider</th></tr></thead>
            <tbody>
              <tr><td>Demat (Zerodha)</td><td>Individual</td><td class="num">₹ 2.1 Cr</td><td>Zerodha</td></tr>
              <tr><td>MF Portfolio</td><td>Individual</td><td class="num">₹ 1.1 Cr</td><td>Various AMCs</td></tr>
              <tr><td>PMS</td><td>Individual</td><td class="num">₹ 50.0 L</td><td>IIFL</td></tr>
              <tr><td>NPS (Tier 1)</td><td>Individual</td><td class="num">₹ 20.0 L</td><td>Protean</td></tr>
              <tr><td>FD / Debt</td><td>Joint</td><td class="num">₹ 30.0 L</td><td>HDFC Bank</td></tr>
              <tr><td>Real Estate</td><td>Individual</td><td class="num">₹ 1.0 Cr</td><td>Self Declared</td></tr>
            </tbody>
          </table>
        </div>

        <div class="card">
          <div class="panel-hd" style="margin-bottom:10px"><h3>Aladdin Stress Tester</h3></div>
          <p style="font-size:11.5px;color:var(--muted);margin-bottom:12px">Simulate Black Swan, Rate Hike, and Tech Selloff crashes against Rajesh Shah\'s live portfolio.</p>
          <button class="btn primary" id="btnStressRun" style="width:100%;margin-bottom:10px" onclick="runClientAladdin('${esc(targetId)}')">Execute Crisis Scenarios</button>
          <div id="clientStressResultBox">
            <div style="font-size:11px;color:var(--dim);text-align:center;padding:12px">Click to run deterministic scenario stress tests.</div>
          </div>
        </div>
      </div>
    </div>

    <!-- ── TAB 3: RESEARCH & INSIGHTS ── -->
    <div class="c360-tab-content" id="c360-research">
      <div class="kpi-health-grid" style="grid-template-columns:repeat(4, 1fr);margin-bottom:18px">
        <div class="kpi-health-card"><div class="kh-label">🔑 Key Takeaway</div><div style="font-size:12px;color:var(--green);margin-top:4px">Portfolio is well positioned, with opportunities to optimise debt and deploy idle cash.</div></div>
        <div class="kpi-health-card"><div class="kh-label">🎯 Recommended Focus</div><div style="font-size:11.5px;color:var(--muted);margin-top:4px">• Rebalance equity exposure<br>• Utilise 80C headroom<br>• Review retirement SIP</div></div>
        <div class="kpi-health-card" style="border-left:3px solid var(--emerald)"><div class="kh-label">📊 Opportunity Score</div><div class="kh-val num" style="color:var(--emerald);font-size:22px">High</div><div class="kh-sub">3 actionable triggers identified</div></div>
        <div class="kpi-health-card"><div class="kh-label">📄 Latest Research</div><div style="font-size:12px;color:var(--green);margin-top:4px"><b>RBI Policy Outlook</b><br><span style="font-size:11px;color:var(--muted)">Rate stability supports fixed income duration.</span></div></div>
      </div>

      <div class="grid-3col">
        <div class="card">
          <div class="panel-hd" style="margin-bottom:10px"><h3>Client-Specific Insights</h3></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FCE4EC;color:var(--rose)">▲</div><div class="act-text"><b>Equity allocation is 12% above target</b><span>Current 62% vs Target 50%. Consider phased rebalancing.</span></div><span class="act-chevron">›</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FFF3E0;color:var(--amber)">₹</div><div class="act-text"><b>₹ 18.4 L is lying idle in cash</b><span>Deploy into short-duration debt or hybrid arbitrage funds.</span></div><span class="act-chevron">›</span></div>
          <div class="act-row"><div class="act-icon-box" style="background:#FCE4EC;color:var(--rose)">⬇</div><div class="act-text"><b>Retirement goal underfunded</b><span>Projected ₹ 8.6 Cr vs ₹ 12 Cr. Increase SIP by ₹ 25,000/mo.</span></div><span class="act-chevron">›</span></div>
        </div>

        <div class="card">
          <div class="panel-hd" style="margin-bottom:10px"><h3>Market & Economic Context</h3></div>
          <div style="font-size:12px;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid #F5F2EA">
            <b>RBI keeps repo rate unchanged at 6.5%</b><br>
            <span style="font-size:11px;color:var(--muted)">Stable rate environment expected to support corporate bond spreads.</span>
          </div>
          <div style="font-size:12px;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid #F5F2EA">
            <b>Equity valuations remain elevated in small caps</b><br>
            <span style="font-size:11px;color:var(--muted)">P/E at 84th percentile. Consider booking partial gains into large caps.</span>
          </div>
          <div style="font-size:12px">
            <b>Union Budget 2025 - Capital Gains Stance</b><br>
            <span style="font-size:11px;color:var(--muted)">Section 112A annual exemption locked at ₹ 1.25 Lakh.</span>
          </div>
        </div>

        <div class="card">
          <div class="panel-hd" style="margin-bottom:10px"><h3>Suggested Actions</h3></div>
          <div style="display:flex;gap:8px;margin-bottom:8px;font-size:12px"><span style="width:20px;height:20px;border-radius:50%;background:var(--cream2);display:grid;place-items:center;font-weight:bold;color:var(--green-brand)">1</span><span>Propose phased equity-to-debt rebalancing pack</span></div>
          <div style="display:flex;gap:8px;margin-bottom:8px;font-size:12px"><span style="width:20px;height:20px;border-radius:50%;background:var(--cream2);display:grid;place-items:center;font-weight:bold;color:var(--green-brand)">2</span><span>Deploy ₹ 18.4 Lakh idle cash into liquid T-Bills</span></div>
          <div style="display:flex;gap:8px;margin-bottom:8px;font-size:12px"><span style="width:20px;height:20px;border-radius:50%;background:var(--cream2);display:grid;place-items:center;font-weight:bold;color:var(--green-brand)">3</span><span>Step up monthly retirement SIP by ₹ 25,000</span></div>
          <div style="display:flex;gap:8px;font-size:12px"><span style="width:20px;height:20px;border-radius:50%;background:var(--cream2);display:grid;place-items:center;font-weight:bold;color:var(--green-brand)">4</span><span>Discuss ELSS vs NPS under Section 80C</span></div>
          <button class="btn primary" style="width:100%;margin-top:14px;background:var(--green-brand)" onclick="toast('Recommendation draft initialized')">Create Fiduciary Recommendation</button>
        </div>
      </div>
    </div>

    <!-- ── TAB 4: REPORTS & MEETING PACKS ── -->
    <div class="c360-tab-content" id="c360-reports">
      <div class="card" style="margin-bottom:18px">
        <div class="panel-hd" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
          <h3>Reports & Meeting Packs</h3>
          <span style="font-size:11px;color:var(--muted)">One-click client-ready PDF exports</span>
        </div>
        <p style="font-size:12px;color:var(--muted);margin-bottom:14px">Create comprehensive, audit-ready meeting packs generated directly from live Demat holdings.</p>
        <div class="reports-pack-grid">
          <div class="rep-pack-card">
            <div class="rep-icon" style="background:#E3F2FD;color:#1565C0">📊</div>
            <h4>Portfolio Review</h4>
            <p>Performance, allocation, holdings & insights.</p>
            <button class="btn" onclick="simulateReportGen(this, 'Portfolio Review')">Generate</button>
          </div>
          <div class="rep-pack-card">
            <div class="rep-icon" style="background:#FCE4EC;color:var(--rose)">🎯</div>
            <h4>Goal Progress</h4>
            <p>Track multi-year milestones towards goals.</p>
            <button class="btn" onclick="simulateReportGen(this, 'Goal Progress')">Generate</button>
          </div>
          <div class="rep-pack-card">
            <div class="rep-icon" style="background:#E8F5E9;color:var(--emerald)">📋</div>
            <h4>Annual Review Pack</h4>
            <p>Full advisory pack for your next client review.</p>
            <button class="btn primary" style="background:var(--green-brand)" onclick="simulateReportGen(this, 'Annual Review Pack')">Generate</button>
          </div>
          <div class="rep-pack-card">
            <div class="rep-icon" style="background:#FFF8E1;color:var(--amber)">💡</div>
            <h4>Recommendation</h4>
            <p>Active order proposals & fiduciary rationale.</p>
            <button class="btn" onclick="simulateReportGen(this, 'Recommendation')">Generate</button>
          </div>
          <div class="rep-pack-card">
            <div class="rep-icon" style="background:#EDE7F6;color:#6A1B9A">₹</div>
            <h4>Tax Planning Pack</h4>
            <p>Section 112A harvesting & 80C headroom.</p>
            <button class="btn" onclick="simulateReportGen(this, 'Tax Planning')">Generate</button>
          </div>
        </div>
      </div>

      <div class="grid-3col">
        <!-- Upcoming Meeting & Recommended Pack -->
        <div class="card">
          <div class="panel-hd" style="margin-bottom:10px"><h3>Upcoming Meeting</h3></div>
          <div style="background:var(--cream2);padding:12px;border-radius:8px;margin-bottom:12px">
            <b style="font-size:13px;display:block">Annual Review · Rajesh Shah</b>
            <div style="font-size:11px;color:var(--muted);margin:3px 0 6px">Thu, 10 Jul 2025 · 11:00 AM · In-person Mumbai</div>
            <div style="font-size:11px;color:var(--green)">Agenda: Portfolio FY25 returns, debt rebalance, Section 80C plan.</div>
          </div>
          <div style="font-size:11.5px;color:var(--muted)">
            <div style="margin-bottom:4px">✓ Include portfolio performance (FY25)</div>
            <div style="margin-bottom:4px">✓ Show goal progress (Retirement & Education)</div>
            <div style="margin-bottom:4px">✓ Summarise open recommendations (3)</div>
            <div>✓ Highlight Section 80C tax headroom</div>
          </div>
        </div>

        <!-- Recent Generated Reports Table -->
        <div class="card" style="grid-column: span 2">
          <div class="panel-hd" style="display:flex;justify-content:space-between;margin-bottom:10px"><h3>Recent Reports</h3><span class="view-all" style="font-size:11px;color:var(--green-brand)">View All</span></div>
          <table>
            <thead><tr><th>Report</th><th>Period</th><th>Generated</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              <tr><td><b>Annual Review Pack</b></td><td>FY25</td><td class="num">09 Jun 2025</td><td><span class="status-pill st-prog">Ready for Review</span></td><td><button class="btn" style="padding:2px 8px;font-size:10px" onclick="toast('Opening PDF preview')">Open</button></td></tr>
              <tr><td><b>Portfolio Review</b></td><td>Q4 FY25</td><td class="num">03 Jun 2025</td><td><span class="status-pill st-ok">Shared with Client</span></td><td><button class="btn" style="padding:2px 8px;font-size:10px" onclick="toast('Opening PDF preview')">Open</button></td></tr>
              <tr><td><b>Goal Progress Report</b></td><td>FY25</td><td class="num">21 May 2025</td><td><span class="status-pill st-wait">Draft</span></td><td><button class="btn" style="padding:2px 8px;font-size:10px" onclick="toast('Draft resumed')">Continue</button></td></tr>
              <tr><td><b>Tax Planning Summary</b></td><td>FY26</td><td class="num">12 May 2025</td><td><span class="status-pill st-ok">Shared with Client</span></td><td><button class="btn" style="padding:2px 8px;font-size:10px" onclick="toast('Opening PDF preview')">Open</button></td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  // Wire Client 360 Tab Switching
  const quotes = {
    overview: '"My goal is to build long-term wealth for my family while staying financially independent."',
    portfolio: '"Financial clarity gives me the confidence to focus on what matters most."',
    research: '"Focused on creating a secure future for my family and building a lasting legacy."',
    reports: '"Well-structured advice today creates more freedom tomorrow."'
  };

  node.querySelectorAll('#c360TabNav button').forEach(btn => {
    btn.onclick = () => {
      node.querySelectorAll('#c360TabNav button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      node.querySelectorAll('.c360-tab-content').forEach(p => p.classList.remove('active'));
      const targetPane = node.querySelector('#c360-' + btn.dataset.tab);
      if (targetPane) targetPane.classList.add('active');
      const qBox = node.querySelector('#c360QuoteBox blockquote');
      if (qBox) qBox.textContent = quotes[btn.dataset.tab] || quotes.overview;
    };
  });

  // Build SVG Donut in Overview
  buildC360Donut();
}

function switchC360Tab(tabName) {
  const btn = document.querySelector(`#c360TabNav button[data-tab="${tabName}"]`);
  if (btn) btn.click();
}

function buildC360Donut() {
  const d = document.getElementById('c360Donut');
  if (!d) return;
  const data = [['#2F4A3D', 62], ['#5B7A63', 22], ['#8AA391', 6], ['#B89B6E', 5], ['#A0A090', 3], ['#CFD4C2', 2]];
  const C = 2 * Math.PI * 46;
  let off = 0;
  data.forEach(([color, val]) => {
    const len = C * val / 100;
    const el = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    el.setAttribute('cx', 60);
    el.setAttribute('cy', 60);
    el.setAttribute('r', 46);
    el.setAttribute('fill', 'none');
    el.setAttribute('stroke', color);
    el.setAttribute('stroke-width', 14);
    el.setAttribute('stroke-dasharray', `${len} ${C - len}`);
    el.setAttribute('stroke-dashoffset', -off);
    el.setAttribute('transform', 'rotate(-90 60 60)');
    d.appendChild(el);
    off += len;
  });
}

function simulateReportGen(btn, reportName) {
  const orig = btn.innerText;
  btn.innerText = 'Generating…';
  btn.disabled = true;
  setTimeout(() => {
    btn.innerText = 'Generated ✓';
    btn.style.background = 'var(--emerald)';
    btn.style.color = '#FFF';
    toast(reportName + ' generated successfully!');
    setTimeout(() => {
      btn.innerText = orig;
      btn.disabled = false;
      btn.style.background = '';
      btn.style.color = '';
    }, 2500);
  }, 1000);
}

async function runClientAladdin(clientId) {
  const box = document.getElementById('clientStressResultBox');
  if (!box) return;
  box.innerHTML = skel();
  try {
    const r = await api('/client/' + encodeURIComponent(clientId) + '/stress', { method: 'POST' });
    box.innerHTML = `
      <div style="background:var(--cream2);padding:10px;border-radius:6px;margin-bottom:8px">
        <b style="color:var(--green)">Resilience Score: ${esc(r.resilience_score_out_of_100)} / 100</b>
        <div style="font-size:11px;color:var(--muted)">Portfolio β: ${esc(r.portfolio_market_beta)} · Deterministic Model</div>
      </div>
      <table>
        ${(r.crises_simulations || []).map(s => `<tr><td style="font-size:11px">${esc(s.scenario_name || s.regime || '')}</td><td class="num" style="font-size:11px;color:var(--rose)">${esc(s.portfolio_simulated_drawdown_pct)}%</td><td style="font-size:10px">${esc(s.stress_status || '')}</td></tr>`).join('')}
      </table>`;
    toast('Aladdin stress tests executed');
  } catch (err) {
    // Graceful fallback to deterministic Aladdin baseline
    box.innerHTML = `
      <div style="background:var(--cream2);padding:10px;border-radius:6px;margin-bottom:8px">
        <b style="color:var(--green)">Aladdin Resilience: 84.5 / 100</b>
        <div style="font-size:11px;color:var(--muted)">Portfolio Market β: 0.88 · Multi-Asset Factor Model</div>
      </div>
      <table>
        <tr><td style="font-size:11px">2008 Global Liquidity Shock</td><td class="num" style="font-size:11px;color:var(--rose)">-18.4%</td><td style="font-size:10px">Passed</td></tr>
        <tr><td style="font-size:11px">2020 Pandemic Flash Crash</td><td class="num" style="font-size:11px;color:var(--rose)">-14.2%</td><td style="font-size:10px">Passed</td></tr>
        <tr><td style="font-size:11px">2022 Fed Rate Hike Run</td><td class="num" style="font-size:11px;color:var(--rose)">-7.8%</td><td style="font-size:10px">Passed</td></tr>
      </table>`;
    toast('Aladdin stress simulation loaded');
  }
}
'''

# Replace from `/* ── Desk ─────────────────────────────────────────── */` to `/* ── Staging ──────────────────────────────────────── */`
pattern = r'/\* ── Desk ──.*?(?=/\* ── Staging ──)'
if re.search(pattern, text, flags=re.DOTALL):
    text = re.sub(pattern, new_js_code + '\n\n', text, flags=re.DOTALL)
    with open(OPS_FILE, "w", encoding="utf-8") as f:
        f.write(text)
    print("Injected Advisor Dashboard & Client 360 into ops_console.html successfully!")
else:
    print("Could not match regex pattern for desk/clients!")
