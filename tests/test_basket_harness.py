"""Tests for published-basket PIT backtest harness."""

from datetime import date, timedelta

import pytest

from src.backtest.basket_harness import (
    _blend_indexed,
    _cash_indexed,
    _index_to_100,
    _slice_window,
    _window_payload,
    annotate_basket_benchmarks,
    build_close_matrix,
    densify_to_calendar,
    load_published_basket,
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


def test_fill_unlisted_weight_keeps_sleeve_invested():
    calendar = _calendar(30)
    live = _trending_series(calendar, 100.0, 0.004)
    late = {d: live[d] for d in calendar[18:]}
    cashy = simulate_static_weights(
        target_weights={"AMFI_1": 0.5, "AMFI_2": 0.5},
        price_map={"AMFI_1": live, "AMFI_2": late},
        calendar=calendar,
        rebalance_interval_days=5,
        mode="calendar",
        fill_unlisted_weight=False,
        initial_capital=1_000_000.0,
    )
    filled = simulate_static_weights(
        target_weights={"AMFI_1": 0.5, "AMFI_2": 0.5},
        price_map={"AMFI_1": live, "AMFI_2": late},
        calendar=calendar,
        rebalance_interval_days=5,
        mode="calendar",
        fill_unlisted_weight=True,
        initial_capital=1_000_000.0,
    )
    assert filled["daily_nav"][10] > cashy["daily_nav"][10]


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


def test_cash_and_policy_blend_start_at_100():
    cash = _cash_indexed(20)
    assert cash[0] == 100.0
    assert cash[-1] > 100.0
    n50 = [100.0 + i for i in range(20)]
    blended = _blend_indexed([(n50, 0.83), (cash, 0.17)])
    assert blended[0] == 100.0
    assert len(blended) == 20


def test_annotate_attaches_sleeve_specific_hurdles():
    hover = {
        "dates": [f"2024-01-{i:02d}" for i in range(1, 11)],
        "basket": [100.0 + i for i in range(10)],
        "nifty50": [100.0 + i * 0.4 for i in range(10)],
        "nifty500": [100.0 + i * 0.6 for i in range(10)],
        "buyhold": [100.0 + i * 0.5 for i in range(10)],
    }
    payload = annotate_basket_benchmarks({
        "basket": "SHIELD",
        "windows": {
            "1Y": {
                "hover": hover,
                "basket": {"cagr_pct": 8.0},
                "alpha_vs_nifty50_pct": 1.2,
                "alpha_vs_nifty500_pct": -2.0,
            }
        },
    })
    assert payload["primary_benchmark_key"] == "mf_peer"
    assert [row["label"] for row in payload["chart_benchmarks"]] == [
        "Liquid / G-Sec",
        "Popular MF average",
    ]
    win = payload["windows"]["1Y"]
    assert len(win["hover"]["liquid"]) == 10
    assert win["hover"]["liquid"][0] == 100.0
    assert "alpha_vs_mf_peer_pct" in win or "mf_peer" not in win["hover"]
    if win.get("alpha_vs_mf_peer_pct") is not None:
        assert win["alpha_vs_primary_pct"] == win["alpha_vs_mf_peer_pct"]

    core = annotate_basket_benchmarks({
        "basket": "CORE",
        "windows": {
            "1Y": {
                "hover": dict(hover),
                "basket": {"cagr_pct": 11.0},
                "alpha_vs_nifty50_pct": 2.0,
                "alpha_vs_nifty500_pct": 1.5,
            }
        },
    })
    labels = [row["label"] for row in core["chart_benchmarks"]]
    assert labels == ["Nifty 50 TRI", "Popular MF average"]
    assert core["primary_benchmark_key"] == "nifty50"
    assert core["windows"]["1Y"]["alpha_vs_primary_pct"] == 2.0

    edge = annotate_basket_benchmarks({
        "basket": "EDGE",
        "windows": {
            "1Y": {
                "hover": dict(hover),
                "basket": {"cagr_pct": 20.0},
                "alpha_vs_nifty50_pct": 12.0,
                "alpha_vs_nifty500_pct": 8.0,
            }
        },
    })
    assert [row["label"] for row in edge["chart_benchmarks"]] == [
        "Nifty 50 TRI",
        "Nifty 500",
    ]


def test_sub_annual_payload_uses_period_return():
    calendar = _calendar(80)
    nav = [10_000.0 * (1.002 ** i) for i in range(80)]
    three_m = _window_payload(calendar, nav, nav, nav, 0.0, 63, window_label="3M")
    assert three_m["return_kind"] == "period"
    assert three_m["headline_label"] == "3M return"
    assert three_m["headline_return_pct"] == three_m["total_return_pct"]
    one_y = _window_payload(calendar, nav, nav, nav, 0.0, 80, window_label="1Y")
    assert one_y["return_kind"] == "cagr"
    assert one_y["headline_label"] == "1Y CAGR"


def test_equal_weight_mf_peer_averages_live_names():
    from src.backtest.mf_peer import build_equal_weight_nav

    funds = {
        "a": {"2024-01-01": 100.0, "2024-01-02": 110.0, "2024-01-03": 121.0},
        "b": {"2024-01-02": 200.0, "2024-01-03": 220.0},
    }
    composite = build_equal_weight_nav(funds)
    assert composite["2024-01-01"] == 100.0
    assert abs(composite["2024-01-02"] - 110.0) < 1e-6
    assert abs(composite["2024-01-03"] - 121.0) < 1e-6


@pytest.mark.integration
def test_published_baskets_have_1y_3y_5y_windows():
    from src.backtest.basket_harness import run_basket_backtest

    payload = run_basket_backtest("CORE")
    assert payload["engine"].startswith("WealthCrucible")
    for window in ("3M", "6M", "9M", "1Y", "3Y", "5Y"):
        w = payload["windows"][window]
        assert w["trading_days"] > 10
        assert len(w["hover"]["dates"]) == len(w["hover"]["basket"])
        assert w["hover"]["basket"][0] == 100.0
        assert "cagr_pct" in w["basket"]
        assert "buyhold" in w["hover"]
        assert "rebalance_alpha_pct" in w
        assert "return_kind" in w
        if window in ("3M", "6M", "9M"):
            assert w["return_kind"] == "period"
        else:
            assert w["return_kind"] == "cagr"


def test_densify_carries_nav_onto_later_sessions():
    calendar = ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"]
    series = {"2024-01-02": (10.0, 10.0), "2024-01-04": (11.0, 11.0)}
    filled = densify_to_calendar(series, calendar)
    assert "2024-01-01" not in filled
    assert filled["2024-01-02"] == (10.0, 10.0)
    assert filled["2024-01-03"] == (10.0, 10.0)
    assert filled["2024-01-04"] == (11.0, 11.0)


def test_shield_published_book_is_direct_plan_funds():
    shield = load_published_basket("SHIELD")
    names = [row["name"] for row in shield["holdings"]]
    assert "Parag Parikh Flexi Cap Fund" in names
    assert "Abakkus Flexi Cap Fund" in names
    assert "Raajmarg InvIT" not in names
    assert "Tata Consultancy Services" not in names
    amfi = [row for row in shield["holdings"] if row.get("amfi_code")]
    assert len(amfi) == 13
    assert all(row.get("open_ended") for row in amfi)
    cash = next(row for row in shield["holdings"] if "Cash" in row["name"])
    assert cash["weight_pct"] == 12.0
    thin = {row["name"] for row in shield["holdings"] if row.get("liquidity") == "thin"}
    assert "Abakkus Flexi Cap Fund" in thin
    assert "Edelweiss Nifty REITs & Realty Index Fund" in thin
    assert "ICICI Prudential Nifty Private Bank Index Fund" in thin
    weights = sum(float(row["weight_pct"]) for row in shield["holdings"])
    assert abs(weights - 100.0) < 1e-9


def test_catalog_shield_uses_amfi_ids():
    from src.crucible.catalog import model_weights_and_sectors

    weights, sectors, names = model_weights_and_sectors("SHIELD")
    assert "AMFI_122639" in weights
    assert "TCS" not in weights
    assert names["AMFI_122639"].startswith("Parag Parikh")
    assert abs(sum(weights.values()) - 1.0) < 1e-9
