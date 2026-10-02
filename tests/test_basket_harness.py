"""Tests for published-basket PIT backtest harness."""

from datetime import date, timedelta

import pytest

from src.backtest.basket_harness import (
    _index_to_100,
    _slice_window,
    build_close_matrix,
    simulate_index_nav,
    simulate_static_weights,
    tilt_published_weights,
)


def _calendar(n: int = 80, start: date = date(2024, 1, 2)) -> list[str]:
    return [(start + timedelta(days=i)).isoformat() for i in range(n)]


def _trending_series(calendar: list[str], start_px: float, daily: float) -> dict[str, tuple[float, float]]:
    series = {}
    px = start_px
    for day in calendar:
        px *= 1.0 + daily
        series[day] = (round(px * 0.999, 2), round(px, 2))
    return series


def test_static_weight_simulation_grows_and_applies_friction():
    calendar = _calendar(60)
    prices = {
        "TCS": _trending_series(calendar, 3500.0, 0.002),
        "HDFCBANK": _trending_series(calendar, 700.0, 0.001),
    }
    result = simulate_static_weights(
        target_weights={"TCS": 0.6, "HDFCBANK": 0.4},
        price_map=prices,
        calendar=calendar,
        rebalance_interval_days=10,
        initial_capital=1_000_000.0,
    )
    assert len(result["daily_nav"]) == 60
    assert result["daily_nav"][-1] > result["daily_nav"][0]
    assert result["total_friction_inr"] > 0
    assert set(result["tickers_used"]) == {"TCS", "HDFCBANK"}
    assert result["metrics"].cagr_pct != 0.0


def test_unlisted_name_stays_in_cash_until_price_appears():
    calendar = _calendar(40)
    listed = _trending_series(calendar, 1000.0, 0.001)
    late = {d: listed[d] for d in calendar[20:]}
    result = simulate_static_weights(
        target_weights={"TCS": 0.5, "NEWIPO": 0.5},
        price_map={"TCS": listed, "NEWIPO": late},
        calendar=calendar,
        rebalance_interval_days=5,
        initial_capital=1_000_000.0,
    )
    assert "TCS" in result["tickers_used"]
    assert "NEWIPO" in result["tickers_used"]
    assert result["daily_nav"][-1] > 0


def test_window_slice_and_index():
    dates = [f"2024-01-{i:02d}" for i in range(1, 11)]
    nav = [100.0 + i for i in range(10)]
    d, n = _slice_window(dates, nav, 4)
    assert d[0] == "2024-01-07"
    assert n[0] == 106.0
    indexed = _index_to_100([100.0, 110.0, 125.0])
    assert indexed[0] == 100.0
    assert indexed[1] == 110.0


def test_index_nav_tracks_price():
    calendar = _calendar(10)
    series = _trending_series(calendar, 100.0, 0.01)
    nav = simulate_index_nav(series, calendar, initial_capital=10_000.0)
    assert nav[0] == 10000.0 or abs(nav[0] - 10_000.0) < 1
    assert nav[-1] > nav[0]


def test_engine_rebalance_records_events_and_buyhold_trades_less():
    calendar = _calendar(80)
    prices = {
        "TCS": _trending_series(calendar, 3500.0, 0.003),
        "HDFCBANK": _trending_series(calendar, 700.0, -0.001),
    }
    engine = simulate_static_weights(
        target_weights={"TCS": 0.5, "HDFCBANK": 0.5},
        price_map=prices,
        calendar=calendar,
        rebalance_interval_days=10,
        initial_capital=1_000_000.0,
        mode="engine",
        basket="EDGE",
    )
    held = simulate_static_weights(
        target_weights={"TCS": 0.5, "HDFCBANK": 0.5},
        price_map=prices,
        calendar=calendar,
        rebalance_interval_days=10,
        initial_capital=1_000_000.0,
        mode="buy_hold",
        basket="EDGE",
    )
    assert engine["rebalance_count"] > held["rebalance_count"]
    assert held["rebalance_count"] == 1
    assert engine["rebalance_events"][0]["n_orders"] > 0
    assert all("turnover_pct" in ev for ev in engine["rebalance_events"])


def test_factor_tilt_overweights_momentum_leader():
    calendar = _calendar(160)
    prices = {
        "TCS": _trending_series(calendar, 1000.0, 0.004),
        "ITC": _trending_series(calendar, 1000.0, -0.001),
    }
    matrix = build_close_matrix(prices, calendar)
    idx = 140
    close_map = {t: series[calendar[idx]][1] for t, series in prices.items()}
    tilted = tilt_published_weights(
        basket="EDGE",
        published={"TCS": 0.5, "ITC": 0.5},
        curr_weights={"TCS": 0.5, "ITC": 0.5},
        close_map=close_map,
        close_matrix=matrix,
        idx=idx,
        initial=True,
    )
    assert tilted["TCS"] > tilted["ITC"]
    assert abs(sum(tilted.values()) - 1.0) < 0.05


@pytest.mark.integration
def test_published_baskets_have_1y_3y_5y_windows():
    from src.backtest.basket_harness import run_basket_backtest

    payload = run_basket_backtest("CORE")
    assert payload["engine"].startswith("WealthCrucible")
    for window in ("1Y", "3Y", "5Y"):
        w = payload["windows"][window]
        assert w["trading_days"] > 10
        assert len(w["hover"]["dates"]) == len(w["hover"]["basket"])
        assert w["hover"]["basket"][0] == 100.0
        assert "cagr_pct" in w["basket"]
        assert "buyhold" in w["hover"]
        assert "rebalance_alpha_pct" in w
        assert w["rebalance_count"] >= 1
