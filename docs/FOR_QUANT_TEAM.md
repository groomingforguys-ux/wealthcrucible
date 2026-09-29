# Crucible Wealth — Quantitative Architecture & Research Handbook
**Confidential | Technical Specification for Quant Engineering & Factor Modeling**

This document details the mathematical framework, factor models, optimization mechanics, and backtesting architecture of Crucible Wealth.

---

## 1. The Core Invariant: Zero-Math for LLMs

In Crucible Wealth, **AI models are strictly forbidden from performing arithmetic**.
- LLMs never compute returns, volatilities, ratios, Z-scores, position sizes, or correlations.
- All mathematical operations execute deterministically in Python using **Polars LazyFrames**, **NumPy**, **SciPy**, and **cvxpy**.
- LLMs receive immutable numbers via Pydantic schemas and serve only as qualitative dialectical analysts and forensic extraction units.

---

## 2. Factor Engine Architecture

**File:** `src/quant/factor_calculator.py`  
Built using Polars expressions for high-performance vectorized execution.

### Computed Factors:
1. **Price Momentum (6M & 12M):**
   $$R_{126d} = \frac{P_t}{P_{t-126}} - 1, \quad R_{252d} = \frac{P_t}{P_{t-252}} - 1$$
   *(Calculated strictly on corporate action adjusted prices).*
2. **Rolling Volatility (30-day Annualized):**
   $$\sigma_{30d} = \text{std}\left(\ln \frac{P_t}{P_{t-1}}\right)_{30d} \times \sqrt{252}$$
3. **Trailing Z-Score Normalization (No Look-Ahead Bias):**
   $$Z_{i, t} = \frac{F_{i, t} - \mu_{F, [t-252, t]}}{\sigma_{F, [t-252, t]}}$$
   *(Mean and standard deviation are computed exclusively over the trailing 252-day window, preventing future information leakage in historical backtests).*
4. **Cross-Sectional Z-Score:**
   Evaluates relative ranking across the entire universe on date $t$.

---

## 3. Macro Regime Classifier

**File:** `src/quant/regime_classifier.py`  
Classifies the Indian market into 4 distinct regimes based on macro indicators:
- **India VIX** (Low $<14$, Normal $14-22$, High $>22$)
- **FII Net Daily Flow** (Positive vs Negative in Crores INR)
- **RBI Monetary Stance** (Repo rate trend)

| Regime | Macro Condition | Dominant Factor Weights | Equity Multiplier |
|---|---|---|---|
| `BULL_MOMENTUM` | Low VIX + Positive FII | 40% Momentum, 25% Quality | 100% Equity |
| `HIGH_VOLATILITY` | VIX > 22 | 40% Low-Vol, 30% Quality | 80% Equity (20% Cash Buffer) |
| `BEAR_RECESSION` | Negative FII + High Rates | 35% Quality, 35% Value | 70% Equity (30% Cash Buffer) |
| `SIDEWAYS_CONSOLIDATION` | Normal VIX + Low FII | 35% Value, 25% Low-Vol | 90% Equity (10% Cash Buffer) |

---

## 4. Convex Portfolio Optimization (`cvxpy`)

**File:** `src/portfolio/optimizer.py`  
The Judge's conviction scores ($0-100$) feed as an **alpha prior vector** $\boldsymbol{\alpha}$ into a constrained quadratic program:

$$\max_{\boldsymbol{w}} \quad \boldsymbol{\alpha}^T \boldsymbol{w} - \lambda \boldsymbol{w}^T \boldsymbol{\Sigma} \boldsymbol{w}$$

**Subject to hard institutional constraints:**
1. **Single-Stock Cap:** $w_i \le 0.10$ (Max 10%).
2. **Sector Concentration Cap:** $\sum_{i \in \text{Sector}} w_i \le 0.30$ (Max 30%).
3. **Turnover Cap:** $\|\boldsymbol{w} - \boldsymbol{w}_{\text{prev}}\|_1 \le 0.25$ (Max 25% turnover per rebalance).
4. **Regime Multiplier:** $\sum w_i \le \text{Regime Multiplier}$ (leaves cash buffer when VIX is high).
5. **Pairwise Correlation Filter:** Any pair with $|\rho_{ij}| \ge 0.80$ triggers dropping the lower-conviction stock.
6. **15% Hysteresis Swap Rule:** A challenger stock cannot replace an incumbent stock in the same sector unless:
   $$\text{Conviction}_{\text{challenger}} \ge \text{Conviction}_{\text{incumbent}} \times 1.15$$

---

## 5. Indian Execution Realism & Friction Engine

**File:** `src/quant/transaction_costs.py`  
Every backtest and portfolio rebalance models the full NSE/BSE fee schedule:
- **STT (Securities Transaction Tax):** 0.1% on buy + 0.1% on sell delivery.
- **NSE Charges:** 0.00297% of traded value.
- **SEBI Fee:** ₹10 per crore (0.0001%).
- **GST:** 18% on exchange charges and SEBI turnover fee.
- **Stamp Duty:** 0.015% on buy side (Maharashtra schedule).
- **DP Exit Fee:** ₹15.93 per scrip exit charged by CDSL/NSDL (incurred only on sells).
- **Market Impact Cost:** 5 bps Large-Cap, 20 bps Mid-Cap, 50 bps Small-Cap.
- **Integer Whole Shares Allocation:** Solves `math.floor(target_value / price)` with residual cash tracking for liquid ETF sweeps.

---

## 6. How to Add New Alpha Signals

To introduce a new quant factor (e.g. FCF Yield, Promoters Shareholding Delta, or Delivery Volume Surge):
1. Add factor configuration in `src/quant/factor_calculator.py` inside `FACTORS` dictionary.
2. Implement vectorized calculation function returning Polars DataFrame.
3. Wire the cross-sectional Z-score into `compute_composite_score()`.
4. Run backtest simulation via `src/backtest/engine.py` to evaluate information ratio and CAGR impact.
