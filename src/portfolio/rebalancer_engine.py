"""
Rebalancer Engine
=================
Smart cash-flow aware rebalancing for Sikka Wealth model baskets.

Implements drift detection, SIP-directed cash-flow rebalancing (minimize sells/tax impact),
and generates structured rebalance plans with BUY/SELL orders.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic Request / Response Models
# ──────────────────────────────────────────────────────────────────────────────

class HoldingInput(BaseModel):
    """Current holding snapshot for a single instrument."""
    symbol: str = Field(..., description="Instrument symbol (e.g., AMFI_152358, RELIANCE)")
    units: float = Field(..., ge=0, description="Current units/shares held")
    avg_cost: float = Field(..., ge=0, description="Average cost per unit (INR)")
    current_price: float = Field(..., gt=0, description="Current market price per unit (INR)")
    holding_days: int | None = Field(default=None, ge=0, description="Days held for FY 2026-27 LTCG cliff check")
    sleeve: str | None = Field(default=None, description="Optional canonical sleeve name")


class RebalanceRequest(BaseModel):
    """Request payload for rebalance computation."""
    target_weights: dict[str, float] = Field(
        ..., 
        description="Target weight per symbol as percentage of total portfolio (must sum to 100)"
    )
    current_holdings: list[HoldingInput] = Field(
        ..., 
        description="Current portfolio holdings with units, avg_cost, current_price"
    )
    drift_band_pct: float = Field(
        ..., 
        gt=0, 
        le=50,
        description="Drift band in percentage points (e.g., 5.0 = 5pp). Rebalance triggered if |current - target| > band"
    )
    incoming_sip: float = Field(
        default=0.0, 
        ge=0, 
        description="Incoming SIP/cash flow to deploy (INR). Directed to underweight positions first."
    )


class Order(BaseModel):
    """Single rebalance order."""
    symbol: str
    action: Literal["BUY", "SELL"]
    amount_inr: float = Field(..., description="Order value in INR")
    units: float = Field(..., description="Number of units/shares to transact")
    current_weight_pct: float = Field(..., description="Weight before rebalance")
    target_weight_pct: float = Field(..., description="Weight after rebalance")
    tax_lock_deferred: bool = Field(default=False, description="True if mechanical trim deferred inside STCG/slab window")
    days_to_ltcg: int | None = Field(default=None, description="Remaining days until LTCG threshold")


class RebalanceResponse(BaseModel):
    """Structured rebalance plan output."""
    needs_rebalance: bool
    orders: list[Order]
    post_rebalance_weights: dict[str, float]
    total_portfolio_value: float
    cash_deployed_inr: float
    cash_remaining_inr: float
    estimated_turnover_pct: float
    estimated_cost_bps: float
    drift_details: dict[str, dict[str, float]]  # symbol -> {current, target, drift, within_band}


# ──────────────────────────────────────────────────────────────────────────────
# Core Rebalancing Logic
# ──────────────────────────────────────────────────────────────────────────────

# Transaction cost constants (from baskets_config.py)
TRANSACTION_COST_BPS = 10.0   # 10 bps market impact/spread estimate
STATUTORY_BPS = 0.5           # 0.5 bps stamp duty on purchases
TOTAL_COST_BPS = TRANSACTION_COST_BPS + STATUTORY_BPS  # 10.5 bps on BUY, 10 bps on SELL


_TWENTY_FOUR_MONTH_TOKENS = (
    "diversifier",
    "real_assets",
    "mirae_asset_gold_silver_passive_fof",
    "edelweiss_nifty_reits_and_realty_index",
    "axis_income_plus_arbitrage_passive_fof",
    "gold",
    "silver",
    "reit",
    "fof",
)


def _ltcg_threshold_days(symbol: str, sleeve: str | None = None) -> int:
    """FY 2026-27 LTCG holding-period cliff: 730d (24m) for FoF/REIT-Index, 365d (12m) for equity/arbitrage."""
    key = f"{symbol} {sleeve or ''}".lower()
    if any(tok in key for tok in _TWENTY_FOUR_MONTH_TOKENS):
        return 730
    return 365


@dataclass
class Position:
    """Internal position representation."""
    symbol: str
    units: float
    avg_cost: float
    current_price: float
    holding_days: int | None = None
    sleeve: str | None = None
    
    @property
    def market_value(self) -> float:
        return self.units * self.current_price
    
    @property
    def unrealized_pnl(self) -> float:
        return (self.current_price - self.avg_cost) * self.units


def compute_current_weights(positions: list[Position]) -> dict[str, float]:
    """Compute current portfolio weights from positions."""
    total_value = sum(p.market_value for p in positions)
    if total_value == 0:
        return {p.symbol: 0.0 for p in positions}
    return {p.symbol: (p.market_value / total_value) * 100.0 for p in positions}


def compute_drift_details(
    current_weights: dict[str, float],
    target_weights: dict[str, float],
    drift_band_pct: float
) -> dict[str, dict[str, float]]:
    """Compute drift details for each symbol."""
    all_symbols = set(current_weights.keys()) | set(target_weights.keys())
    details = {}
    
    for symbol in all_symbols:
        current = current_weights.get(symbol, 0.0)
        target = target_weights.get(symbol, 0.0)
        drift = current - target
        within_band = abs(drift) <= drift_band_pct
        details[symbol] = {
            "current_weight_pct": round(current, 4),
            "target_weight_pct": round(target, 4),
            "drift_pct": round(drift, 4),
            "within_band": within_band,
        }
    return details


def needs_rebalance(drift_details: dict[str, dict[str, float]]) -> bool:
    """Check if any position exceeds its drift band."""
    return any(not d["within_band"] for d in drift_details.values())


def calculate_sip_allocation(
    target_weights: dict[str, float],
    current_weights: dict[str, float],
    incoming_sip: float,
    total_portfolio_value: float,
    current_prices: dict[str, float]
) -> tuple[dict[str, float], float]:
    """
    Allocate incoming SIP to underweight positions first, greedily up to their
    target rupee value (computed against post-SIP total).
    
    Returns:
        - sip_allocation: dict of symbol -> INR amount to buy
        - remaining_sip: INR not allocated
    """
    if incoming_sip <= 0:
        return {}, 0.0
    
    # Post-SIP total portfolio value
    post_sip_total = total_portfolio_value + incoming_sip
    
    # Calculate underweight amount for each position against POST-SIP total
    # Target rupee value = target_pct * post_sip_total / 100
    # Current rupee value = current_pct * total_portfolio_value / 100
    # Gap = target_rupee - current_rupee (only if positive)
    underweight = {}
    total_underweight = 0.0
    
    for symbol, target_pct in target_weights.items():
        current_pct = current_weights.get(symbol, 0.0)
        target_rupee = target_pct / 100.0 * post_sip_total
        current_rupee = current_pct / 100.0 * total_portfolio_value
        gap = target_rupee - current_rupee
        if gap > 0:
            underweight[symbol] = gap
            total_underweight += gap
    
    if total_underweight == 0:
        # Nothing underweight - SIP stays as cash
        return {}, incoming_sip
    
    # Greedy allocation: fill each underweight sleeve up to its target rupee value
    # Process in order of largest underweight first
    sip_allocation = {}
    remaining_sip = incoming_sip
    
    for symbol, needed_inr in sorted(underweight.items(), key=lambda x: -x[1]):
        if remaining_sip <= 0:
            break
        alloc = min(needed_inr, remaining_sip)
        alloc = round(alloc, 2)
        if alloc > 0:
            sip_allocation[symbol] = alloc
            remaining_sip -= alloc
    
    return sip_allocation, round(remaining_sip, 2)


def generate_rebalance_orders(
    target_weights: dict[str, float],
    positions: list[Position],
    drift_band_pct: float,
    incoming_sip: float = 0.0
) -> RebalanceResponse:
    """
    Main rebalancing engine.
    
    Algorithm:
    1. Compute current weights and drift
    2. If no drift exceeds band → return no-op
    3. Allocate incoming SIP to underweight positions first
    4. Recompute weights after SIP deployment
    5. If drift still exceeds band, generate SELL/BUY orders to close gaps
    6. Return structured plan
    """
    # Convert positions to dict for easy lookup
    pos_dict = {p.symbol: p for p in positions}
    current_prices = {p.symbol: p.current_price for p in positions}
    
    # Step 1: Current state
    total_value = sum(p.market_value for p in positions)
    current_weights = compute_current_weights(positions)
    drift_details = compute_drift_details(current_weights, target_weights, drift_band_pct)
    
    # Check if rebalance needed at all
    if not needs_rebalance(drift_details):
        return RebalanceResponse(
            needs_rebalance=False,
            orders=[],
            post_rebalance_weights=current_weights,
            total_portfolio_value=total_value,
            cash_deployed_inr=0.0,
            cash_remaining_inr=incoming_sip,
            estimated_turnover_pct=0.0,
            estimated_cost_bps=0.0,
            drift_details=drift_details,
        )
    
    # Step 2: Allocate incoming SIP to underweight positions
    sip_allocation, sip_remaining = calculate_sip_allocation(
        target_weights, current_weights, incoming_sip, total_value, current_prices
    )
    
    # Apply SIP allocation virtually to compute post-SIP weights
    post_sip_positions = []
    for p in positions:
        if p.symbol in sip_allocation:
            # Calculate additional units from SIP
            additional_units = sip_allocation[p.symbol] / p.current_price
            new_units = p.units + additional_units
            post_sip_positions.append(Position(
                symbol=p.symbol,
                units=new_units,
                avg_cost=p.avg_cost,  # Keep original avg_cost for P&L tracking
                current_price=p.current_price,
                holding_days=p.holding_days,
                sleeve=p.sleeve,
            ))
        else:
            post_sip_positions.append(p)
    
    # Recompute weights after SIP
    post_sip_value = sum(p.market_value for p in post_sip_positions)
    post_sip_weights = compute_current_weights(post_sip_positions)
    post_sip_drift = compute_drift_details(post_sip_weights, target_weights, drift_band_pct)
    
    # Step 3: Check if rebalance still needed after SIP
    if not needs_rebalance(post_sip_drift):
        # SIP alone fixed the drift
        return RebalanceResponse(
            needs_rebalance=True,  # SIP deployment is a rebalance action
            orders=[
                Order(
                    symbol=symbol,
                    action="BUY",
                    amount_inr=amount,
                    units=round(amount / current_prices[symbol], 4),
                    current_weight_pct=current_weights.get(symbol, 0.0),
                    target_weight_pct=post_sip_weights.get(symbol, 0.0),
                )
                for symbol, amount in sip_allocation.items()
            ],
            post_rebalance_weights=post_sip_weights,
            total_portfolio_value=post_sip_value,
            cash_deployed_inr=incoming_sip - sip_remaining,
            cash_remaining_inr=sip_remaining,
            estimated_turnover_pct=sum(sip_allocation.values()) / total_value * 100 if total_value > 0 else 0,
            estimated_cost_bps=TOTAL_COST_BPS,
            drift_details=post_sip_drift,
        )
    
    # Step 4: Generate SELL/BUY orders to close remaining drift
    # Consolidate orders so each symbol appears at most once
    
    # Track rebalance buys separately (additional to SIP)
    rebalance_buys = {}  # symbol -> amount_inr
    
    # Now compute required trades to reach target weights from post-SIP state
    # We need to SELL overweight positions and BUY underweight positions
    overweight = {}   # symbol -> excess INR
    underweight = {}  # symbol -> deficit INR
    
    for symbol, target_pct in target_weights.items():
        current_pct = post_sip_weights.get(symbol, 0.0)
        drift = current_pct - target_pct
        
        if drift > drift_band_pct:
            # Overweight - need to SELL
            excess_inr = (drift / 100.0) * post_sip_value
            overweight[symbol] = excess_inr
        elif drift < -drift_band_pct:
            # Underweight - need to BUY (additional, beyond SIP)
            deficit_inr = (-drift / 100.0) * post_sip_value
            underweight[symbol] = deficit_inr
    
    # Match sells to buys, respecting FY 2026-27 holding-period cliff
    deferred_sells: dict[str, int] = {}
    executable_overweight: dict[str, float] = {}
    for symbol, amount in overweight.items():
        pos = pos_dict.get(symbol)
        if pos and pos.holding_days is not None:
            ltcg_days = _ltcg_threshold_days(symbol, pos.sleeve)
            if pos.holding_days < ltcg_days:
                deferred_sells[symbol] = ltcg_days - pos.holding_days
                continue
        executable_overweight[symbol] = amount

    total_sell = sum(executable_overweight.values())
    total_buy = sum(underweight.values())
    
    # Scale buys to match executable sells (can't buy more than we sell)
    if total_sell > 0 and total_buy > 0:
        scale = min(1.0, total_sell / total_buy)
    elif total_sell == 0 and total_buy > 0:
        scale = 0.0
    else:
        scale = 1.0
    
    # Generate SELL orders (or tax-lock-deferred markers)
    orders = []
    for symbol, days_left in deferred_sells.items():
        orders.append(Order(
            symbol=symbol,
            action="SELL",
            amount_inr=0.0,
            units=0.0,
            current_weight_pct=post_sip_weights.get(symbol, 0.0),
            target_weight_pct=target_weights.get(symbol, 0.0),
            tax_lock_deferred=True,
            days_to_ltcg=days_left,
        ))

    for symbol, amount in executable_overweight.items():
        price = current_prices[symbol]
        units = round(amount / price, 4)
        orders.append(Order(
            symbol=symbol,
            action="SELL",
            amount_inr=round(amount, 2),
            units=units,
            current_weight_pct=post_sip_weights.get(symbol, 0.0),
            target_weight_pct=target_weights.get(symbol, 0.0),
        ))
    
    # Generate rebalance BUY orders (scaled)
    for symbol, amount in underweight.items():
        scaled_amount = round(amount * scale, 2)
        if scaled_amount > 0:
            rebalance_buys[symbol] = scaled_amount
    
    # Combine SIP allocation with rebalance buys for consolidated output
    combined_buys = {}
    for symbol, amount in sip_allocation.items():
        combined_buys[symbol] = amount
    for symbol, amount in rebalance_buys.items():
        combined_buys[symbol] = combined_buys.get(symbol, 0.0) + amount
    
    # Emit consolidated BUY orders
    for symbol, amount in combined_buys.items():
        if amount > 0:
            price = current_prices[symbol]
            units = round(amount / price, 4)
            orders.append(Order(
                symbol=symbol,
                action="BUY",
                amount_inr=round(amount, 2),
                units=units,
                current_weight_pct=current_weights.get(symbol, 0.0),
                target_weight_pct=target_weights.get(symbol, 0.0),
            ))
    
    # Step 5: Compute final post-rebalance weights
    # Apply only rebalance orders virtually (SIP already in post_sip_positions)
    final_positions = []
    for p in post_sip_positions:
        symbol = p.symbol
        # Find matching rebalance orders (not consolidated)
        sell_order = next((o for o in orders if o.symbol == symbol and o.action == "SELL"), None)
        # Rebalance buy is the additional buy beyond SIP
        rebalance_buy_amount = rebalance_buys.get(symbol, 0.0)
        
        new_units = p.units
        if sell_order:
            new_units -= sell_order.units
        if rebalance_buy_amount > 0:
            new_units += round(rebalance_buy_amount / p.current_price, 4)
        
        final_positions.append(Position(
            symbol=symbol,
            units=max(0, new_units),  # Prevent negative units
            avg_cost=p.avg_cost,
            current_price=p.current_price
        ))
    
    final_value = sum(p.market_value for p in final_positions)
    final_weights = compute_current_weights(final_positions)
    final_drift = compute_drift_details(final_weights, target_weights, drift_band_pct)
    
    # Compute turnover and costs
    total_traded = sum(o.amount_inr for o in orders)
    turnover_pct = (total_traded / total_value * 100) if total_value > 0 else 0
    
    # Cost estimation: SELL at 10bps, BUY at 10.5bps
    sell_value = sum(o.amount_inr for o in orders if o.action == "SELL")
    buy_value = sum(o.amount_inr for o in orders if o.action == "BUY")
    total_cost_inr = (sell_value * TRANSACTION_COST_BPS + buy_value * TOTAL_COST_BPS) / 10000
    cost_bps = (total_cost_inr / total_traded * 10000) if total_traded > 0 else 0
    
    return RebalanceResponse(
        needs_rebalance=True,
        orders=orders,
        post_rebalance_weights=final_weights,
        total_portfolio_value=final_value,
        cash_deployed_inr=incoming_sip - sip_remaining,
        cash_remaining_inr=sip_remaining,
        estimated_turnover_pct=round(turnover_pct, 2),
        estimated_cost_bps=round(cost_bps, 1),
        drift_details=final_drift,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Public API Function
# ──────────────────────────────────────────────────────────────────────────────

def compute_rebalance(request: RebalanceRequest) -> RebalanceResponse:
    """
    Main entry point for rebalance computation.
    
    Args:
        request: RebalanceRequest with target_weights, current_holdings, drift_band_pct, incoming_sip
        
    Returns:
        RebalanceResponse with needs_rebalance, orders, post_rebalance_weights, and diagnostics
    """
    # Validate target weights sum to 100%
    total_target = sum(request.target_weights.values())
    if abs(total_target - 100.0) > 1e-6:
        raise ValueError(f"target_weights must sum to 100%, got {total_target:.2f}%")
    
    # Convert holdings to Position objects
    positions = [
        Position(
            symbol=h.symbol,
            units=h.units,
            avg_cost=h.avg_cost,
            current_price=h.current_price,
            holding_days=h.holding_days,
            sleeve=h.sleeve,
        )
        for h in request.current_holdings
    ]
    
    return generate_rebalance_orders(
        target_weights=request.target_weights,
        positions=positions,
        drift_band_pct=request.drift_band_pct,
        incoming_sip=request.incoming_sip,
    )


# ──────────────────────────────────────────────────────────────────────────────
# FastAPI Router
# ──────────────────────────────────────────────────────────────────────────────

def create_rebalancer_router():
    """Create FastAPI router with POST /api/v1/portfolio/rebalance endpoint."""
    from fastapi import APIRouter, HTTPException
    
    router = APIRouter(prefix="/api/v1", tags=["portfolio-rebalancer"])
    
    @router.post("/portfolio/rebalance", response_model=RebalanceResponse)
    def rebalance_endpoint(request: RebalanceRequest) -> RebalanceResponse:
        """
        Compute smart cash-flow aware rebalance plan.
        
        Input:
        {
            "target_weights": {"AMFI_152358": 15.0, "AMFI_151895": 12.5, ...},
            "current_holdings": [
                {"symbol": "AMFI_152358", "units": 1000, "avg_cost": 120.5, "current_price": 135.2},
                ...
            ],
            "drift_band_pct": 5.0,
            "incoming_sip": 50000
        }
        
        Output:
        - needs_rebalance: bool
        - orders: [{symbol, action, amount_inr, units, current_weight_pct, target_weight_pct}]
        - post_rebalance_weights: {symbol: weight_pct}
        - total_portfolio_value, cash_deployed_inr, cash_remaining_inr
        - estimated_turnover_pct, estimated_cost_bps
        - drift_details: per-symbol drift analysis
        """
        try:
            return compute_rebalance(request)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Rebalance computation failed: {exc}") from exc
    
    return router


# ──────────────────────────────────────────────────────────────────────────────
# CLI / Direct Module Test
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json
    
    print("=== Rebalancer Engine Test Suite ===\n")
    
    # Test Case 1: Within-band no-op
    print("--- Test 1: Within-band no-op ---")
    req1 = RebalanceRequest(
        target_weights={"FUND_A": 50.0, "FUND_B": 50.0},
        current_holdings=[
            HoldingInput(symbol="FUND_A", units=1000, avg_cost=100, current_price=105),
            HoldingInput(symbol="FUND_B", units=1000, avg_cost=100, current_price=100),
        ],
        drift_band_pct=5.0,
        incoming_sip=0.0,
    )
    resp1 = compute_rebalance(req1)
    print(f"needs_rebalance: {resp1.needs_rebalance}")
    print(f"orders: {len(resp1.orders)}")
    print(f"post_weights: {resp1.post_rebalance_weights}")
    assert not resp1.needs_rebalance, "Should not need rebalance within band"
    assert len(resp1.orders) == 0, "Should have no orders"
    print("PASS: Within-band correctly returns no-op\n")
    
    # Test Case 2: Out-of-band with SIP - specific case: 80k FUND_A, 100k FUND_B, 60/40 target, 50k SIP, 3% band
    # Expected: deploy all 50k SIP, emit 1 BUY FUND_A (58k) and 1 SELL FUND_B (8k), land at 60.0% / 40.0%
    print("--- Test 2: Out-of-band with SIP (specific case) ---")
    req2 = RebalanceRequest(
        target_weights={"FUND_A": 60.0, "FUND_B": 40.0},
        current_holdings=[
            HoldingInput(symbol="FUND_A", units=800, avg_cost=100, current_price=100),   # 80k value
            HoldingInput(symbol="FUND_B", units=1000, avg_cost=100, current_price=100),  # 100k value
        ],
        drift_band_pct=3.0,
        incoming_sip=50000.0,  # ₹50k SIP
    )
    resp2 = compute_rebalance(req2)
    print(f"needs_rebalance: {resp2.needs_rebalance}")
    print(f"orders: {len(resp2.orders)}")
    for o in resp2.orders:
        print(f"  {o.action} {o.symbol}: INR {o.amount_inr:,.2f} ({o.units:.4f} units)")
    print(f"post_weights: {resp2.post_rebalance_weights}")
    print(f"cash_deployed: INR {resp2.cash_deployed_inr:,.2f}")
    print(f"cash_remaining: INR {resp2.cash_remaining_inr:,.2f}")
    print(f"turnover: {resp2.estimated_turnover_pct:.2f}%")
    print(f"cost_bps: {resp2.estimated_cost_bps:.1f}")
    
    assert resp2.needs_rebalance, "Should need rebalance"
    assert len(resp2.orders) == 2, f"Should have exactly 2 orders (1 BUY, 1 SELL), got {len(resp2.orders)}"
    assert resp2.cash_deployed_inr == 50000.0, f"Should deploy all 50k SIP, got {resp2.cash_deployed_inr}"
    assert resp2.cash_remaining_inr == 0.0, f"Should have 0 cash remaining, got {resp2.cash_remaining_inr}"
    
    # Check consolidated orders: 1 BUY FUND_A (~58k), 1 SELL FUND_B (~8k)
    buy_order = next((o for o in resp2.orders if o.action == "BUY"), None)
    sell_order = next((o for o in resp2.orders if o.action == "SELL"), None)
    assert buy_order is not None and buy_order.symbol == "FUND_A", "Should have BUY FUND_A"
    assert sell_order is not None and sell_order.symbol == "FUND_B", "Should have SELL FUND_B"
    
    # Verify post-rebalance weights hit exactly 60/40
    assert abs(resp2.post_rebalance_weights["FUND_A"] - 60.0) < 0.01, f"FUND_A should be 60%, got {resp2.post_rebalance_weights['FUND_A']}"
    assert abs(resp2.post_rebalance_weights["FUND_B"] - 40.0) < 0.01, f"FUND_B should be 40%, got {resp2.post_rebalance_weights['FUND_B']}"
    
    # Verify amounts: BUY FUND_A ~58k, SELL FUND_B ~8k
    assert abs(buy_order.amount_inr - 58000.0) < 100, f"BUY FUND_A should be ~58k, got {buy_order.amount_inr}"
    assert abs(sell_order.amount_inr - 8000.0) < 100, f"SELL FUND_B should be ~8k, got {sell_order.amount_inr}"
    
    print("PASS: Specific SIP case deploys all cash, consolidates orders, hits exact targets\n")
    
    # Test Case 3: Out-of-band without SIP (pure rebalance)
    print("--- Test 3: Out-of-band without SIP ---")
    req3 = RebalanceRequest(
        target_weights={"FUND_A": 50.0, "FUND_B": 50.0},
        current_holdings=[
            HoldingInput(symbol="FUND_A", units=600, avg_cost=100, current_price=100),   # 60k = 37.5%
            HoldingInput(symbol="FUND_B", units=1000, avg_cost=100, current_price=100),  # 100k = 62.5%
        ],
        drift_band_pct=5.0,
        incoming_sip=0.0,
    )
    resp3 = compute_rebalance(req3)
    print(f"needs_rebalance: {resp3.needs_rebalance}")
    print(f"orders: {len(resp3.orders)}")
    for o in resp3.orders:
        print(f"  {o.action} {o.symbol}: INR {o.amount_inr:,.2f} ({o.units:.4f} units)")
    print(f"post_weights: {resp3.post_rebalance_weights}")
    assert resp3.needs_rebalance
    assert len(resp3.orders) == 2, "Should have 1 SELL and 1 BUY"
    sell_order = next(o for o in resp3.orders if o.action == "SELL")
    buy_order = next(o for o in resp3.orders if o.action == "BUY")
    assert sell_order.symbol == "FUND_B", "Should sell overweight FUND_B"
    assert buy_order.symbol == "FUND_A", "Should buy underweight FUND_A"
    print("PASS: Out-of-band without SIP generates SELL/BUY pair\n")
    
    print("=== All Tests Passed ===")