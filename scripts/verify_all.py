"""Verify TCS analysis output and all module imports."""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

with open("data/tcs_analysis.json", "r") as f:
    data = json.load(f)

print("=== TCS ANALYSIS SUMMARY ===")
print("Decision:", data["final_decision"])
print("Triage: pass=", data["passes_triage"])
print("Bull confidence:", data["bull_case"]["confidence"])
print("Bear confidence:", data["bear_case"]["confidence"])
print("Forensic severity:", data["forensic_result"]["risk_severity"])
print("Judge conviction:", data["conviction"]["conviction"], "/100")
print("Target basket:", data["conviction"]["target_basket"])
print("Position size:", data["conviction"]["position_size_suggestion_pct"], "%")
print("Quotes verified:", data["all_verified"])

# Verify all modules import cleanly
from src.pipeline import run_rebalance_pipeline
from src.portfolio.optimizer import PortfolioOptimizer
from src.db.models import Base, Stock, PriceHistory, AgentOutput, DecisionLog
from src.ingestion.corporate_actions import CorporateAction, adjust_prices
print("\n=== ALL MODULES COMPILE OK ===")
