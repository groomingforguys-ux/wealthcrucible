#!/usr/bin/env python3
"""
Sikka Wealth — Post-Deploy Verification Script
==============================================
Zero-dependency smoke test for production deployment verification.

Usage:
    python scripts/verify_deploy.py --base-url http://localhost:8000

Exit codes:
    0 — All checks passed
    1 — One or more checks failed
    2 — Invalid arguments or connection error
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass
class CheckResult:
    name: str
    passed: bool
    status_code: int | None
    detail: str
    duration_ms: float


class APITester:
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.results: list[CheckResult] = []

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any] | None]:
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        data = json.dumps(body).encode("utf-8") if body else None

        req = urllib.request.Request(url, data=data, headers=headers, method=method)

        start = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                duration = (time.perf_counter() - start) * 1000
                status = resp.status
                resp_data = json.load(resp) if resp.status != 204 else {}
                return status, resp_data
        except urllib.error.HTTPError as e:
            duration = (time.perf_counter() - start) * 1000
            try:
                err_data = json.load(e)
            except Exception:
                err_data = {"error": e.reason}
            return e.code, err_data
        except urllib.error.URLError as e:
            duration = (time.perf_counter() - start) * 1000
            raise ConnectionError(f"Failed to connect to {url}: {e.reason}") from e
        except Exception as e:
            duration = (time.perf_counter() - start) * 1000
            raise RuntimeError(f"Request failed: {e}") from e

    def check_health(self) -> CheckResult:
        """GET /api/v1/health — returns 200 and baskets_ready: true"""
        name = "GET /api/v1/health"
        try:
            status, data = self._request("GET", "/api/v1/health")
            passed = status == 200 and data and data.get("baskets_ready") is True
            detail = f"status={status}, baskets_ready={data.get('baskets_ready') if data else 'N/A'}"
        except Exception as e:
            passed = False
            status = None
            detail = f"ERROR: {e}"
        return CheckResult(name, passed, status, detail, 0.0)

    def check_basket_performance(self, basket_id: str) -> CheckResult:
        """GET /api/v1/baskets/{id}/performance — returns 200 with non-empty equity_curve"""
        name = f"GET /api/v1/baskets/{basket_id}/performance"
        try:
            status, data = self._request("GET", f"/api/v1/baskets/{basket_id}/performance")
            equity_curve = data.get("equity_curve") if data else None
            has_curve = isinstance(equity_curve, list) and len(equity_curve) > 0
            passed = status == 200 and has_curve
            detail = f"status={status}, equity_curve_len={len(equity_curve) if has_curve else 0}"
        except Exception as e:
            passed = False
            status = None
            detail = f"ERROR: {e}"
        return CheckResult(name, passed, status, detail, 0.0)

    def check_portfolio_build(self) -> CheckResult:
        """POST /api/v1/portfolio/build — returns 200 with 9 sleeves"""
        name = "POST /api/v1/portfolio/build"
        payload = {
            "goal": "wealth_creation",
            "horizon_years": 10,
            "risk_appetite": "moderate",
            "lump_sum": 500000,
            "monthly_sip": 50000,
        }
        try:
            status, data = self._request("POST", "/api/v1/portfolio/build", payload)
            sleeves = data.get("sleeves") if data else None
            sleeve_count = len(sleeves) if isinstance(sleeves, list) else 0
            passed = status == 200 and sleeve_count == 9
            detail = f"status={status}, sleeves={sleeve_count}"
        except Exception as e:
            passed = False
            status = None
            detail = f"ERROR: {e}"
        return CheckResult(name, passed, status, detail, 0.0)

    def check_portfolio_rebalance(self) -> CheckResult:
        """POST /api/v1/portfolio/rebalance — returns 200 with needs_rebalance"""
        name = "POST /api/v1/portfolio/rebalance"
        payload = {
            "target_weights": {"FUND_A": 50.0, "FUND_B": 50.0},
            "current_holdings": [
                {"symbol": "FUND_A", "units": 1000, "avg_cost": 100.0, "current_price": 105.0},
                {"symbol": "FUND_B", "units": 1000, "avg_cost": 100.0, "current_price": 100.0},
            ],
            "drift_band_pct": 5.0,
            "incoming_sip": 50000.0,
        }
        try:
            status, data = self._request("POST", "/api/v1/portfolio/rebalance", payload)
            needs_rebalance = data.get("needs_rebalance") if data else None
            passed = status == 200 and isinstance(needs_rebalance, bool)
            detail = f"status={status}, needs_rebalance={needs_rebalance}"
        except Exception as e:
            passed = False
            status = None
            detail = f"ERROR: {e}"
        return CheckResult(name, passed, status, detail, 0.0)

    def check_refresh_status(self) -> CheckResult:
        """GET /api/v1/ops/refresh-status — returns 200 with status object"""
        name = "GET /api/v1/ops/refresh-status"
        try:
            status, data = self._request("GET", "/api/v1/ops/refresh-status")
            # Require HTTP 200 - endpoint must be registered and return valid status
            passed = status == 200 and data is not None
            detail = f"status={status}, data_present={data is not None}"
        except Exception as e:
            passed = False
            status = None
            detail = f"ERROR: {e}"
        return CheckResult(name, passed, status, detail, 0.0)

    def run_all(self) -> list[CheckResult]:
        checks = [
            ("health", self.check_health),
            ("basket_aggressive", lambda: self.check_basket_performance("aggressive")),
            ("basket_balanced", lambda: self.check_basket_performance("balanced")),
            ("basket_conservative", lambda: self.check_basket_performance("conservative")),
            ("portfolio_build", self.check_portfolio_build),
            ("portfolio_rebalance", self.check_portfolio_rebalance),
            ("refresh_status", self.check_refresh_status),
        ]

        for name, check_fn in checks:
            start = time.perf_counter()
            result = check_fn()
            result.duration_ms = (time.perf_counter() - start) * 1000
            self.results.append(result)

        return self.results


def print_results_table(results: list[CheckResult]) -> None:
    # Calculate column widths
    name_w = max(len("CHECK"), max(len(r.name) for r in results))
    status_w = len("STATUS")
    code_w = len("CODE")
    detail_w = min(80, max(len("DETAIL"), max(len(r.detail) for r in results)))
    time_w = len("TIME(ms)")

    # Header
    header = (
        f"{'CHECK'.ljust(name_w)}  "
        f"{'STATUS'.ljust(status_w)}  "
        f"{'CODE'.rjust(code_w)}  "
        f"{'TIME(ms)'.rjust(time_w)}  "
        f"{'DETAIL'}"
    )
    sep = "-" * len(header)

    print(header)
    print(sep)

    for r in results:
        status_str = "PASS" if r.passed else "FAIL"
        code_str = str(r.status_code) if r.status_code is not None else "N/A"
        time_str = f"{r.duration_ms:.1f}"
        detail = r.detail[:detail_w]

        print(
            f"{r.name.ljust(name_w)}  "
            f"{status_str.ljust(status_w)}  "
            f"{code_str.rjust(code_w)}  "
            f"{time_str.rjust(time_w)}  "
            f"{detail}"
        )

    print(sep)
    passed = sum(1 for r in results if r.passed)
    total = len(results)
    print(f"SUMMARY: {passed}/{total} checks passed")

    if passed == total:
        print("RESULT: ALL CHECKS PASSED")
    else:
        print("RESULT: SOME CHECKS FAILED")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sikka Wealth post-deploy verification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/verify_deploy.py --base-url http://127.0.0.1:8000
  python scripts/verify_deploy.py --base-url https://sikkawealth.com --timeout 30
        """,
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="Base URL of the API (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Request timeout in seconds (default: 10)",
    )

    args = parser.parse_args()

    print(f"Verifying deployment at: {args.base_url}")
    print()

    tester = APITester(args.base_url, timeout=args.timeout)

    try:
        results = tester.run_all()
    except ConnectionError as e:
        print(f"CONNECTION ERROR: {e}")
        return 2
    except Exception as e:
        print(f"UNEXPECTED ERROR: {e}")
        return 2

    print_results_table(results)

    all_passed = all(r.passed for r in results)
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())