"""Generate Aladdin-grade stress testing reports for published models."""
import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.risk.aladdin_stress_tester import run_aladdin_stress_test

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

with open(DATA_DIR / "sample_portfolio_published.json", "r", encoding="utf-8") as f:
    sample_data = json.load(f)

stress_reports = {}

SECTOR_MAP = {
    "Information Technology": "IT",
    "FMCG": "FMCG",
    "Financials": "Financials",
    "Healthcare": "Healthcare",
    "Telecom": "Telecom",
    "Energy": "Energy",
    "Capital Goods": "Capital Goods",
    "Consumer Durables": "Consumer",
    "Cash & Liquid ETF": "Cash Buffer",
    "Automobile": "Automobile",
    "Consumer Services": "Consumer",
    "Consumer Discretionary": "Consumer",
    "Electronics": "Capital Goods",
    "Defense / Electronics": "Capital Goods",
    "Power / Green Energy": "Energy",
    "Power / Energy Transition": "Energy",
    "Aerospace & Defense": "Capital Goods",
    "Hospitality": "Consumer",
}

for basket_key, basket_val in sample_data["baskets"].items():
    clean_holdings = []
    for h in basket_val["holdings"]:
        mapped_sec = SECTOR_MAP.get(h["sector"], "General")
        clean_holdings.append({
            "ticker": h["ticker"],
            "weight": h["weight_pct"],
            "sector": mapped_sec,
        })
    report = run_aladdin_stress_test(clean_holdings, portfolio_name=basket_val["name"])
    stress_reports[basket_key] = report.model_dump()

output_path_data = DATA_DIR / "aladdin_stress_results.json"
output_path_static = STATIC_DIR / "aladdin_stress_results.json"

with open(output_path_data, "w", encoding="utf-8") as f:
    json.dump(stress_reports, f, indent=2)

with open(output_path_static, "w", encoding="utf-8") as f:
    json.dump(stress_reports, f, indent=2)

print("Successfully generated Aladdin stress testing results for SHIELD, CORE, EDGE!")
