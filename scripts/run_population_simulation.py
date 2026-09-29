"""
Run Full 500-Client Population Simulation
==========================================
Benchmarks tracking error, cash drag, friction costs, tax alpha, and latency
across 500 synthetic client accounts.
"""

import json
import time
from src.personalization.simulator import SyntheticClientSimulator

MODEL_WEIGHTS = {
    "TCS": 0.08, "INFY": 0.07, "RELIANCE": 0.09, "HDFCBANK": 0.09,
    "ICICIBANK": 0.08, "BHARTIARTL": 0.06, "ITC": 0.06, "LT": 0.07,
    "HINDUNILVR": 0.05, "KOTAKBANK": 0.05, "AXISBANK": 0.05, "SBIN": 0.05,
    "BAJFINANCE": 0.05, "MARUTI": 0.04, "TITAN": 0.04, "SUNPHARMA": 0.04,
    "TATAMOTORS": 0.03,
}

PRICES = {
    "TCS": 3520.0, "INFY": 1840.0, "RELIANCE": 2850.0, "HDFCBANK": 1640.0,
    "ICICIBANK": 1220.0, "BHARTIARTL": 1540.0, "ITC": 465.0, "LT": 3680.0,
    "HINDUNILVR": 2420.0, "KOTAKBANK": 1780.0, "AXISBANK": 1180.0, "SBIN": 820.0,
    "BAJFINANCE": 7100.0, "MARUTI": 12400.0, "TITAN": 3450.0, "SUNPHARMA": 1720.0,
    "TATAMOTORS": 980.0,
}

SECTOR_MAP = {
    "TCS": "IT", "INFY": "IT",
    "RELIANCE": "Energy",
    "HDFCBANK": "Financials", "ICICIBANK": "Financials", "KOTAKBANK": "Financials",
    "AXISBANK": "Financials", "SBIN": "Financials", "BAJFINANCE": "Financials",
    "BHARTIARTL": "Telecom",
    "ITC": "FMCG", "HINDUNILVR": "FMCG",
    "LT": "Capital Goods",
    "MARUTI": "Automobile", "TATAMOTORS": "Automobile",
    "TITAN": "Consumer Durables",
    "SUNPHARMA": "Healthcare",
}


def main():
    print("=" * 70)
    print("RUNNING 500-CLIENT PERSONALIZATION OVERLAY SIMULATION")
    print("=" * 70)

    sim = SyntheticClientSimulator(random_seed=42)
    print("Generating 500 synthetic accounts across 4 wealth cohorts...")
    clients = sim.generate_population(total_clients=500)

    print("Executing Relax -> Round -> Repair optimization for all accounts...")
    t0 = time.time()
    report = sim.run_simulation(
        clients=clients,
        model_weights=MODEL_WEIGHTS,
        prices=PRICES,
        sector_map=SECTOR_MAP,
    )
    t_total = time.time() - t0

    print(f"\n[DONE] Simulated {report.total_clients_tested} accounts in {t_total:.2f} seconds.")
    print(f"Overall Average Latency per Client: {report.overall_avg_solve_time_ms:.2f} ms")
    print(f"Empirical Account Size Floor: INR {report.account_size_floor_inr:,.0f}\n")

    print(f"{'Band':<12} {'Capital':<14} {'Count':<8} {'Tracking Err':<14} {'Cash Drag':<12} {'Friction':<12} {'Tax Alpha':<14} {'Solve Time'}")
    print("-" * 100)
    for c in report.cohort_results:
        print(f"{c.capital_band:<12} Rs {c.target_capital_inr:<11,.0f} {c.num_clients:<8} {c.avg_tracking_error_pct:.2f}%{'':<8} {c.avg_cash_drag_pct:.2f}%{'':<6} Rs {c.avg_friction_inr:<9,.0f} Rs {c.total_tax_alpha_inr:<11,.0f} {c.avg_solve_time_ms:.2f} ms")

    # Save output report to data/simulation_results.json
    with open("data/simulation_results.json", "w") as f:
        json.dump(report.model_dump(), f, indent=2)
    print("\nResults saved to data/simulation_results.json")


if __name__ == "__main__":
    main()
