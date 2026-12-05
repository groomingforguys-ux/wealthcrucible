# Ops Terminal — Audit & Rebuild Plan

**Date:** 2026-11-29
**Scope:** `static/ops_console.html` (2,362 lines) + `src/api/ops_routes.py` (1,841 lines) + `src/db/models.py`
**Goal:** One ops terminal that actually serves **Sales, RIAs/Advisors, Tech, and Support** for WealthCrucible — a SEBI-registered RA model-basket direct-indexing platform with direct Demat custody — with **zero fabricated data**.

---

## 0. What the platform actually is (the ground truth the terminal must reflect)

From `README.md` + `docs/` + `src/db/models.py` + `src/workers/`:

- **Model:** SEBI Registered Research Analyst (RA), non-discretionary, model baskets (SHIELD / CORE / EDGE mapped from AKSH / SAMANVAY / TEJAS) delivered as **1-tap rebalance deep-links** into the client's **own broker Demat** (Zerodha / Dhan / Angel One). No pooling, no discretion.
- **Client lifecycle state machine** (`client_accounts.pipeline_phase`): `ANONYMOUS → AUTHENTICATED → KYC_VERIFIED → DEMAT_INGESTED → AGREEMENT_SIGNED → MANDATE_ASSIGNED → PORTFOLIO_SYNTHESIZED → EXECUTED → ACTIVE`, plus `SUSPENDED`.
- **Real tables that exist today:** `client_accounts`, `suitability_assessments` (incl. `review_due_on` — SEBI annual risk re-take!), `client_tax_lots` (FIFO, §112A ₹1.25L cap tracked on the account), `advisory_proposals`, `household_factbases`, `financial_plans`, `client_audit_log`, `idempotency_log`, `broker_gateway_sessions`, `broker_fill_logs`, `webhook_events`, `ibor_holdings`, `aa_recurring_consents`, `reconciliation_events`, `rebalance_deep_links`, `ops_staff`, `ops_audit_log`, `crm_leads`, `user_activity_events`, plus quant tables (`stocks`, `price_history`, `factor_scores`, `agent_outputs`, `basket_holdings`, `decision_log`).
- **Real Celery queues** (`src/workers/`): `ACCOUNT`, `KYC` (CKYC verify, manual-review flags, SUSPENDED on failure), `AA` (consent polling, CAS fallback, nightly recon), `EXECUTION` (broker basket, partial fills), `SETTLEMENT` (T+1, corporate actions), `ALERT` (rebalance alerts, execution confirmations, consent reminders), `COMPLIANCE` (seal events, master chain digest, IAASB export), `SCHEDULER` (daily drift scan, corporate-action scan, deep-link expiry).
- **Honestly-not-wired today** (admitted in `/health/system.not_wired`): JWT on ops GETs, SSE, Celery lag probe, TrueData live prices, **live Account Aggregator** (deterministic mock), WhatsApp/Gupshup dispatch.

---

## 1. Section-by-section audit of the current ops console

10 nav views in `ops_console.html`. Verdict per view: **KEEP** (real backend), **KEEP-WITH-FIXES**, or **REBUILD** (mostly fabricated).

### 1.1 Desk (`renderDesk`, lines 691–995) — REBUILD
Concept is right (exception-first morning desk), but ~90% is fabricated HTML:
- **Fabricated:** "Good morning / 175 advisory relationships" greeting; KPI fallbacks `₹ 320 Cr`, `175`, `23`, `11`, `4`, plus fake trend lines "↑ 6 this month", "↑ 4% vs. last quarter", "7 high priority", "5 awaiting documents", "2 require action"; all 5 "Today's Meetings" (Rajesh Shah 09:30 AM, Mehta Family…); all 4 "Action Required" rows (hardcoded counts 3/5/2/7 clients); all 5 "My Tasks" + tab counts (All (23) / High (7) / Due Today (5)); the entire "Priority Clients" table (Rajesh Shah ₹5.2 Cr, CL-MEHTA…); the entire "Open Service Requests" table; "View Calendar →" is `toast('Calendar synced')`.
- **Real:** only `desk.aum` and `desk.counts` from `GET /ops/api/v1/desk` (which is genuinely good — drift breaches, recon breaks, stuck onboarding phases, staging queue, open deep-links, AA consents expiring) and `GET /activity`.
- **Verdict:** Keep the `/desk` endpoint and the exception-first layout. Replace every hardcoded panel with data from new tables/endpoints (tasks, meetings, service requests) and computed exceptions. Never show fallback numbers — show `—` / empty states.

### 1.2 CRM (`renderCRM`, lines 1994–2287) — KEEP-WITH-FIXES (this is the Sales module)
- **Real & good:** full CRUD over `crm_leads` — list/filter/search/stage tabs, lead detail, call-log logging (`POST /crm/leads/{id}/call-log`), stage changes, add-prospect modal, `GET /crm/stats`.
- **Fabricated / to fix:**
  - `_INITIAL_CRM_SEEDS` in `ops_routes.py` (Rohan Mehta, Ananya Iyer, Vikramaditya Singhania…) auto-inserted into Postgres whenever the table is empty — demo data silently becoming "production" data. Move behind an env flag (`OPS_SEED_DEMO=1`, default off) and only in dev.
  - `charter_slots_target: 50` hardcoded in `/crm/stats`; copy "February 2027 RIA launch" hardcoded in the UI — make these config-driven.
  - WhatsApp deep-link message is a hardcoded template; fine as a template, but label it.
  - `assigned_to` is free text ("Senior Advisor") — should be `ops_staff.staff_id`.
- **Add for Sales:** assignment to real staff, next-action due dates, lead source analytics, conversion by source, duplicate-email guard, export.

### 1.3 Activity / Telemetry (`renderActivity`, lines 2291–2362) — KEEP-WITH-FIXES
- **Real table:** `user_activity_events` stream, funnel, radar.
- **Fabricated:** `_INITIAL_TELEMETRY_SEEDS` (6 fake sessions with fake IPs/cities) auto-seeded; funnel uses `max(142, count)`, `max(86, …)`, `max(54,…)`, `max(31,…)` — hardcoded floors that fake a healthy funnel forever; `active_now_estimate = max(3, …)` fabricates "3 active users" minimum.
- **Fix:** remove seeds & floors (show honest zeros with provenance), keep the stream/funnel/radar, add event-type filter, and add a "synthetic vs real" label if demo seeding is ever enabled.

### 1.4 Clients ("Client 360", `renderClients`, lines 1003–1465) — REBUILD (worst offender)
- The `Clients` nav **never calls `GET /clients`** — the whole view is one hardcoded "Rajesh Shah · CL-100248" page: fake header (Mumbai, Dec 2018, HNI tags), fake KPIs (₹5.2 Cr AUM, ₹18.2 Cr net worth, ₹6.5 L fee, Moderate profile), fake goals (Retirement 72%…), hardcoded donut data `[[62],[22],[6],[5],[3],[2]]`, fake allocation bars, fake performance SVG path, fake top holdings, fake depository accounts, fake research insights ("RBI keeps repo 6.5%…"), fake reports table, fake upcoming meeting. All action buttons are `toast(...)` stubs; `simulateReportGen()` fakes PDF generation with a `setTimeout`; the Aladdin catch-block shows a **hardcoded fallback** "84.5/100, −18.4%…" when the real API fails.
- **What exists to build the real one:** `GET /clients` (book + phases), `GET /client/{id}/portfolio` (IBOR valuation, drift, P&L, open lots, last fill), `POST /client/{id}/refresh-ibor`, `suitability_assessments` (risk profile + `review_due_on`), `financial_plans`, `household_factbases`, `advisory_proposals`, `rebalance_deep_links`, `reconciliation_events`, `POST /client/{id}/stress` (real Aladdin run against IBOR weights).
- **Verdict:** Rebuild as (a) a real **client book list** (search/phase filter from `/clients`) and (b) a real **Client 360** composed from the endpoints above: holdings & weights from IBOR, drift vs mandate, tax lots & §112A remaining, open proposals, deep-link states, recon breaks, suitability + review-due, plan. Goals/net-worth/fees/reports only if backed by new tables (`ops_client_goals`, `ops_generated_reports`) — otherwise cut.

### 1.5 Staging (`renderStaging`, lines 1469–1512) — KEEP (core RIA duty)
Real: `GET /staging/pending`, `POST /staging/approve-batch` with PRINCIPAL_OFFICER check + immutable `ops_audit_log` (SEBI Reg 22A/24 sign-off). 
**Improve:** show proposal detail before sign-off (orders, drift, tax impact from `advisory_proposals.payload`), per-row approve/reject, reject reason logged, gateway/dispatch_via as real selectable params.

### 1.6 Execution (`renderExecution`, lines 1515–1546) — KEEP-WITH-FIXES
Real: `GET /execution/tracker` over `rebalance_deep_links` state machine (DISPATCHED→OPENED→EXECUTED→SETTLED) + conversion. 
**Improve:** time-in-state aging (drop-off diagnosis), expiry countdown, **re-dispatch / revoke** actions, join `webhook_events` per link, filter by batch.

### 1.7 Recon (`renderRecon`, lines 1549–1596) — KEEP-WITH-FIXES
Real: `reconciliation_events` + resolve (INCORPORATED/ISOLATED) + audit logging; summary incl. AA consents expiring. The UI honestly says AA fetch is a deterministic mock — keep that honesty.
**Add:** AA consent management (list consents, expiry, trigger re-consent / `trigger_cas_fallback`), per-client recon history, severity on delta.

### 1.8 Tax (`renderTax`, lines 1599–1642) — KEEP-WITH-FIXES
Real: `GET /tax/book` — open FIFO lots + §112A ₹1.25L used/remaining per client. 
**Add:** harvest opportunity per lot (unrealized gain vs current price → LTCG harvestable within remaining cap), STCG lots, FY rollover warning when `ltcg_exemption_fy` changes.

### 1.9 Engine (`renderEngine`, lines 1645–1932) — REBUILD THE HONESTY, KEEP THE COCKPIT
- **Real:** regime factor weights (`REGIME_FACTOR_WEIGHTS`), Aladdin crisis library (`/engine/stress`), TCS committee trace on disk (`data/tcs_analysis.json`), per-client stress (`POST /client/{id}/stress` against real IBOR), `/engine/brief` live/not-live lists (refreshingly honest).
- **Fabricated:** for any non-TCS ticker, `_build_committee_trace()` returns a **deterministic template** ("Deterministic Factor Engine + Committee Template") with invented bull/bear "verified quotes", confidences, forensic "Clean/Pristine" results — displayed as a live "5-Agent Deliberation … COMMITTEE APPROVED". The UI also hardcodes fallback values (85%, 92, 7.5%, ROCE 25%, P/E 24x, rank #1) and hardcodes the 6-ticker universe in both HTML and Python; `_FUNDAMENTAL_CATALOG` is a hardcoded fundamentals table; the "Sikka Wealth Cushion absorbs 45–55%" line is marketing copy in an ops tool.
- **Fix:** label every trace `STORED_TRACE` (from `agent_outputs`/`decision_log`/disk) vs `SYNTHETIC_TEMPLATE` (never call it a live deliberation); drive the universe from `factor_scores`/config, not a hardcoded list; remove invented quotes; keep stress tester and regime tilts (they're real math).

### 1.10 Control (`renderControl`, lines 1935–1989) — KEEP-WITH-FIXES (this is the Tech module, currently thin)
Real & honest: `/health/system` (Postgres counts, Redis, price source, market session), `/audit/log` (SHA-256 ops trail), `/staff` (NISM XA/XB certs), `not_wired` list.
**Missing for Tech:** Celery queue depth/lag per queue (ACCOUNT/KYC/AA/EXECUTION/SETTLEMENT/ALERT/COMPLIANCE/SCHEDULER) — currently "not probed"; failed tasks & retries; `webhook_events` dead-letter + replay; scheduler job last-run status; price-feed staleness (parquet age); IBOR materialization status; deep-link expiry runs. Add staff CRUD (create/deactivate, role assignment) and per-role RBAC.

---

## 2. Fabricated / hardcoded inventory (kill list)

**Frontend (`ops_console.html`):**
1. Desk: all meetings, tasks, priority-client rows, service-request rows, KPI fallback numbers (`₹ 320 Cr`, `175`, `|| 23`, `|| 11`, `|| 4`), trend strings, tab counts — lines 700–993.
2. Client 360: entire Rajesh Shah page incl. donut `data` array (line 1398), KPI rows, goals, holdings, reports, meeting, insights — lines 1003–1364; `CL-100248` default id (lines 999, 1004).
3. `simulateReportGen()` fake report generation (1418–1434); all `toast('…')`-only buttons (calendar, add task, schedule meeting, add note, view-all…).
4. Aladdin hardcoded fallback "84.5/100" in the `catch` of `runClientAladdin` (1452–1463).
5. Engine: hardcoded ticker chips `['TCS','HDFCBANK','ICICIBANK','RELIANCE','LT','ITC']` (1684), fallback quant values (1690–1692, 1726, 1740, 1754, 1759–1760), static forensic "Clean/Pristine/LOW" and verifier "Validated/Polars 100%" cards (1716–1718, 1773–1774), "45–55% cushion" copy (1853).
6. Brand inconsistency: title says "Sikka Wealth", CSS vars reference `--green-brand`, `--gold-brass`, `--forest` etc. that don't exist in `:root` (only `--green`, `--gold` do) — dead design tokens.

**Backend (`ops_routes.py`):**
7. `_INITIAL_CRM_SEEDS` auto-seeding `crm_leads` (1324–1448); `_INITIAL_TELEMETRY_SEEDS` auto-seeding `user_activity_events` (1643–1698) with fake IPs/geo.
8. Funnel hardcoded floors `max(142, …)`, `max(86, …)`, `max(54, …)`, `max(31, …)` and `active_now_estimate = max(3, …)` (1762–1766, 1750).
9. `charter_slots_target: 50` hardcoded (1634); `TICKER_SECTOR` and `_CORE_TICKER_SECTORS` / `_FUNDAMENTAL_CATALOG` hardcoded maps (67–84, 1053–1070); hardcoded 6-ticker universe (1224); `_build_committee_trace` synthetic committee template (1073–1179).
10. Auth: Google Workspace OIDC and active `ops_staff` allowlist now protect the console and all ops API routes; role gates remain server-side. See [OPS_TERMINAL_AUTH_SETUP.md](OPS_TERMINAL_AUTH_SETUP.md) for deployment and provisioning.

---

## 3. Target design: one ops terminal, four desks

Keep the shell (rail nav, cream/linen/midnight-navy branding per AGENTS.md, Newsreader + Sora, tabular-nums). Re-map nav to role-based modules, with RBAC from `ops_staff.role`:

| Nav | Primary role | Contents (all real data) |
|---|---|---|
| **Desk** | All | Real exception queue from `/desk` (drift, recon, stuck onboarding, staging, stale links, consent expiry, suitability review due) + my tasks + today's meetings + open service requests (new tables) |
| **Sales** (CRM) | SALES, PRINCIPAL_OFFICER | Leads pipeline (fixed seeds off), call logs, assignment to `ops_staff`, funnel + radar telemetry, charter slot counter (config), WhatsApp/email templates |
| **Clients** | RIA, SUPPORT | Real book (`/clients` + phase filter) → real Client 360: IBOR holdings/weights/drift, tax lots + §112A remaining, proposals, deep-links, recon breaks, suitability + review_due_on, plan/factbase, stress test (real), notes & tasks per client |
| **Staging** | PRINCIPAL_OFFICER | Pending proposals with full order/tax/drift detail, batch approve (Reg 22A audit), reject with reason |
| **Execution** | RIA, TECH | Deep-link funnel, aging per state, webhooks per link, re-dispatch/revoke, partial fills from `broker_fill_logs` |
| **Recon** | TECH, SUPPORT | Pending breaks + resolve + audit, AA consents (expiry, re-consent, CAS fallback), per-client history |
| **Tax** | RIA | Lot vault + §112A book + harvest opportunities + FY rollover |
| **Engine** | QUANT/TECH | Regime tilts, crisis library, per-client stress, committee traces labeled STORED vs SYNTHETIC, factor blotter from `factor_scores` |
| **Control** | TECH, COMPLIANCE_AUDITOR | Health, **Celery queue depth/lag per queue**, webhook dead-letters + replay, scheduler jobs, price staleness, ops audit trail (SHA-256), staff/RBAC management, not-wired list |
| **Support** (new) | OPS_SUPPORT | Service-request queue (KYC manual reviews from `flag_manual_review`, SUSPENDED accounts, settlement breaks, consent reminders, nominee/address/mandate changes) with SLA + resolve + audit |

### 3.1 New tables needed (`src/db/models.py` + alembic migration)
- `ops_tasks` — task_id, title, client_id?, lead_id?, assigned_staff_id (FK ops_staff), priority, due_date, status (OPEN/DONE), source (DESK/CLIENT/CRM/RECON…), created_by, timestamps.
- `ops_meetings` — meeting_id, client_id/lead_id, title, starts_at, mode (IN_PERSON/VIRTUAL), location/link, agenda, created_by.
- `ops_service_requests` — request_id, client_id, type (KYC_DOCS, NOMINEE_UPDATE, ADDRESS_CHANGE, BANK_MANDATE, FOLIO_CREATE, REDEMPTION, RECON_BREAK, OTHER), status, priority, sla_due, assigned_staff_id, resolution_notes, linked event id (recon/kyc/webhook), timestamps.
- `ops_client_notes` — note_id, client_id, staff_id, body, timestamps (replaces toast "Add Note").
- `ops_generated_reports` — report_id, client_id, kind (PORTFOLIO_REVIEW/GOAL_PROGRESS/ANNUAL_REVIEW/RECOMMENDATION/TAX_PACK), storage path, hash, generated_by, shared_with_client, timestamps.
- `ops_client_goals` — only if goals must be first-class (else read from `financial_plans.payload`).
- `ops_queue_snapshots` (optional cache) — or read Celery inspect live; snapshot for history.

### 3.2 New endpoints (all under `/ops/api/v1`, all audited to `ops_audit_log`)
- `GET/POST /tasks`, `PATCH /tasks/{id}` (done/reassign), `GET /tasks?mine=1`
- `GET/POST /meetings`, `PATCH /meetings/{id}`
- `GET/POST /service-requests`, `PATCH /service-requests/{id}` (assign/resolve), `GET /service-requests?open=1`
- `GET/POST /clients/{id}/notes`
- `GET /clients/{id}/360` — single composed payload (account, portfolio snapshot, lots, proposals, links, recon, suitability, plan, stress-capable) to avoid N round-trips
- `GET /compliance/alerts` — suitability `review_due_on` overdue, AA consents expiring ≤30d, KYC manual-review flags, SUSPENDED accounts, stale deep-links, pending recon > X days
- `GET /queues` — Celery inspect: per-queue active/reserved/lag + failed task list (via result backend / `celery inspect stats` + a `task_failures` table if needed)
- `GET /webhooks?status=FAILED`, `POST /webhooks/{id}/replay`
- `GET /scheduler/jobs` — last run/result of drift scan, corp-action scan, link expiry, nightly recon
- `GET /feeds/prices` — parquet last-timestamp per ticker → staleness flags
- `POST /reports/generate` → writes `ops_generated_reports` + hash (real PDF later; for now honest status PENDING/RENDERED)
- Auth: Google Workspace OIDC with revocable server sessions, active-staff allowlist, same-origin checks, and existing role gates; log `CLIENT_DATA_VIEWED` on 360 access (SEBI Reg 24). All ops API routes require a session in every environment.

### 3.3 Frontend rules (enforced)
- Every number comes from an API; show `—` and honest empty states, never fallback constants.
- Every button performs a real API call or navigates; no `toast()`-only actions.
- Every computed metric carries a `provenance` string (the `/desk`, `/tax/book`, `/engine/brief` pattern already does this — extend it everywhere).
- Synthetic/demo data is labeled `DEMO` and only exists with `OPS_SEED_DEMO=1` in non-prod.
- Engine traces labeled `STORED_TRACE` vs `SYNTHETIC`.
- Keep AGENTS.md brand: cream/linen canvas, midnight navy rail, gold accents, Newsreader display + Sora UI, `tabular-nums`, `scale(0.98)` press feedback. Fix the dead CSS vars (`--green-brand` etc.) → map to `--green`/`--gold`.

---

## 4. Build phases

**P0 — Stop the bleeding (1–2 days)**
1. Remove/neuter seeds: `OPS_SEED_DEMO` flag, default off; delete floors `max(142,…)` & `max(3,…)` in funnel/telemetry.
2. Delete all hardcoded Desk panels and the fake Client 360; replace with skeletons wired to real endpoints (`/desk`, `/clients`, `/client/{id}/portfolio`).
3. Remove JS fallback constants, fake donut, `simulateReportGen`, Aladdin catch-fallback; delete `toast()`-only buttons.
4. Done: require Google Workspace OIDC sessions and role checks on ops routes; audit `CLIENT_DATA_VIEWED`.
5. Fix dead CSS vars; unify "Sikka Wealth" → WealthCrucible naming or make it config.

**P1 — Real Desk & work management (3–5 days)**
6. Migrations + models: `ops_tasks`, `ops_meetings`, `ops_service_requests`, `ops_client_notes`.
7. Endpoints for the above + wire Desk view: exceptions (from `/desk`), my tasks CRUD, today's meetings, open SRs.
8. Support view: open SR queue seeded from real signals (KYC flags, SUSPENDED, recon PENDING, consent expiring), assign/resolve + audit.

**P2 — Real Client 360 & Sales (3–5 days)**
9. `GET /clients/{id}/360` composed endpoint; rebuild Clients view as book list + real 360 (holdings/drift from IBOR, lots/§112A, proposals, links, recon, suitability review-due, plan).
10. CRM fixes: assignment to `ops_staff`, next-action due dates, config-driven charter target, no auto-seeds; funnel/radar honest.

**P3 — Tech/Control depth (3–4 days)**
11. `/queues` via Celery inspect + failed-task tracking; `/webhooks` dead-letter + replay; `/scheduler/jobs`; price-staleness; IBOR refresh status; deep-link expiry.
12. Control view: queues grid, webhook DLQ, scheduler, feeds, audit log, staff CRUD + RBAC matrix.

**P4 — RIA workflow polish (2–3 days)**
13. Staging: proposal detail (orders/tax/drift) before sign-off, reject-with-reason, per-row approve.
14. Execution: aging, re-dispatch/revoke, webhook join, partial-fill view.
15. Tax: harvest opportunities within remaining §112A cap; FY rollover.
16. Engine: STORED vs SYNTHETIC labels, dynamic universe from `factor_scores`, remove invented quotes; committee trace only from `agent_outputs`/`decision_log`/disk.
17. Compliance alerts endpoint + desk surfacing (review_due_on, consents, KYC flags, SUSPENDED).

**P5 — Reports & polish (2–3 days)**
18. `ops_generated_reports` + real report rendering (or honest PENDING status), shared-with-client tracking, hash in audit log.
19. Meetings ↔ reports agenda link; notes per client; full audit coverage; SSE/WebSocket live refresh (replaces polling) once auth is in.

---

## 5. Definition of done

- Searching the console for `CL-100248`, `Rajesh Shah`, `₹ 5.2 Cr`, `simulateReportGen`, `max(142`, `_INITIAL_*_SEEDS` (unflagged) returns nothing in shipped code paths.
- Every KPI/table in all 10 views traces to a named endpoint + provenance string; empty states are honest.
- Sales can run the whole lead→discovery→charter loop; PO can sign off batches with audit; support can work the SR queue; tech can see queue health, DLQ, scheduler, feeds — without any mocked numbers.
- RBAC enforced by `ops_staff.role`; every mutating action and every client-360 view lands in `ops_audit_log` with SHA-256 hash.
