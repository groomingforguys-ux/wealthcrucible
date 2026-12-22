"""Unit tests for hardened CAS PDF parser and X-Ray Debt/Hybrid bucketing."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pymupdf
import pytest

from src.three_baskets.personalization.cas_pdf import CasParseError, parse_cas_pdf
from src.three_baskets.personalization.models import ExternalHoldingLot
from src.three_baskets.personalization.xray import run_portfolio_xray


def _build_pdf_bytes(lines: list[str]) -> bytes:
    """Create a tiny in-memory PDF containing the given text lines."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=10)
        y += 16
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _lot(isin: str, name: str, value: float = 100000.0, asset_class: str = "MF") -> ExternalHoldingLot:
    return ExternalHoldingLot(
        isin=isin,
        name=name,
        asset_class=asset_class,  # type: ignore[arg-type]
        plan_type="DIRECT",
        purchase_date=date(2024, 1, 1),
        units=1000.0,
        cost_basis_per_unit=90.0,
        current_price=value / 1000.0,
        current_value=value,
    )


def test_xray_debt_and_hybrid_bucketing() -> None:
    lots = [
        _lot("INF109K01Z48", "ICICI Prudential Banking & PSU Debt Fund - Direct Growth"),
        _lot("INF200K01R56", "SBI Corporate Bond Fund - Direct Growth"),
        _lot("INF179K01Y07", "HDFC Short Duration Fund - Direct Growth"),
        _lot("INF740K01P21", "Kotak Arbitrage Fund - Direct Growth"),
        _lot("INF846K01K32", "Axis Money Market Fund - Direct Growth"),
        _lot("INF090I01239", "Nippon India Overnight Fund - Direct Growth"),
        _lot("INF174K01LS2", "Kotak Floating Rate Floater Fund - Direct Growth"),
        _lot("INF209K01Y10", "Aditya Birla Treasury Advantage Fund - Direct Growth"),
        _lot("INF109K016C6", "ICICI Prudential Credit Risk Fund - Direct Growth"),
        _lot("INF179K01BE2", "HDFC Liquid Fund - Direct Growth"),
        _lot("INF200K01SE0", "SBI Magnum Gilt Fund - Direct Growth"),
        _lot("INF109K01XX1", "ICICI Prudential Savings Fund - Direct Growth"),
        _lot("INF109K01XY2", "ICICI Prudential Regular Income Fund - Direct Growth"),
        # Hybrid schemes (must land in HYBRID, not EQUITY or DEBT)
        _lot("INF179K01BB8", "HDFC Balanced Advantage Fund - Direct Growth"),
        _lot("INF109K016L7", "ICICI Prudential Multi Asset Fund - Direct Growth"),
        _lot("INF200K01QX3", "SBI Equity Savings Fund - Direct Growth"),
        _lot("INF846K01DP8", "Axis Conservative Hybrid Fund - Direct Growth"),
        _lot("INF760K01JC6", "Canara Robeco Dynamic Asset Allocation Fund - Direct Growth"),
        _lot("INF194K01Z28", "Bandhan Hybrid Equity Fund - Direct Growth"),
        # True equity
        _lot("INF879O01027", "Parag Parikh Flexi Cap Fund - Direct Growth"),
    ]
    res = run_portfolio_xray(lots)
    # 13 Debt (65%), 6 Hybrid (30%), 1 Equity (5%)
    assert res.asset_class_skew_pct["DEBT"] == pytest.approx(65.0, abs=0.01)
    assert res.asset_class_skew_pct["HYBRID"] == pytest.approx(30.0, abs=0.01)
    assert res.asset_class_skew_pct["EQUITY"] == pytest.approx(5.0, abs=0.01)
    assert res.asset_class_skew_pct["GOLD"] == 0.0
    assert res.asset_class_skew_pct["REIT_INVIT"] == 0.0


def test_cas_pdf_never_fabricates_10000_fallback_on_unparseable_isin() -> None:
    pdf_bytes = _build_pdf_bytes(
        [
            "Consolidated Account Statement",
            "Folio No: 12345678 / 90",
            "Parag Parikh Flexi Cap Fund - Direct Plan Growth ISIN: INF879O01027",
            "No valuation numbers present here at all",
        ]
    )
    with patch.dict("os.environ", {"CASPARSER_API_KEY": ""}, clear=False):
        with patch("casparser.read_cas_pdf", side_effect=ValueError("unrecognized layout")):
            with pytest.raises(CasParseError) as exc_info:
                parse_cas_pdf(pdf_bytes, password="")
    assert "couldn't read holdings" in str(exc_info.value).lower()


def test_cas_pdf_provider_b_casparser_lib_extracts_real_values_and_earliest_date() -> None:
    pdf_bytes = _build_pdf_bytes(["dummy valid pdf header"])
    fake_cas_dict = {
        "folios": [
            {
                "folio": "12345678/90",
                "schemes": [
                    {
                        "scheme": "Parag Parikh Flexi Cap Fund - Direct Plan Growth",
                        "advisor": "DIRECT",
                        "isin": "INF879O01027",
                        "close": Decimal("1234.567"),
                        "valuation": {
                            "date": "2026-12-01",
                            "nav": Decimal("85.4321"),
                            "cost": Decimal("75000.00"),
                            "value": Decimal("105471.65"),
                        },
                        "transactions": [
                            {"date": "2024-06-15", "amount": Decimal("50000")},
                            {"date": "2023-03-10", "amount": Decimal("25000")},
                        ],
                    },
                    {
                        "scheme": "ICICI Prudential Banking & PSU Debt Fund - Regular Growth",
                        "advisor": "ARN-12345",
                        "isin": "INF109K01Z48",
                        "close": Decimal("500.0"),
                        "valuation": {
                            "date": "2026-12-01",
                            "nav": Decimal("32.50"),
                            "cost": Decimal("14000.00"),
                            "value": Decimal("16250.00"),
                        },
                        "transactions": [
                            {"date": date(2025, 1, 20), "amount": Decimal("14000")},
                        ],
                    },
                ],
            }
        ]
    }
    with patch.dict("os.environ", {"CASPARSER_API_KEY": ""}, clear=False):
        with patch("casparser.read_cas_pdf", return_value=fake_cas_dict) as mock_read:
            lots = parse_cas_pdf(pdf_bytes, password="secret-password")

    assert mock_read.called
    assert len(lots) == 2

    ppfas = lots[0]
    assert ppfas.isin == "INF879O01027"
    assert ppfas.plan_type == "DIRECT"
    assert ppfas.folio_or_dp == "12345678/90"
    assert ppfas.units == pytest.approx(1234.567, abs=0.001)
    assert ppfas.current_price == pytest.approx(85.4321, abs=0.001)
    assert ppfas.current_value == pytest.approx(105471.65, abs=0.01)
    assert ppfas.cost_basis_per_unit == pytest.approx(75000.0 / 1234.567, abs=0.01)
    assert ppfas.purchase_date == date(2023, 3, 10)

    debt = lots[1]
    assert debt.isin == "INF109K01Z48"
    assert debt.plan_type == "REGULAR"
    assert debt.current_value == pytest.approx(16250.0, abs=0.01)
    assert debt.purchase_date == date(2025, 1, 20)


def test_cas_pdf_pymupdf_multiline_cams_extraction() -> None:
    pdf_bytes = _build_pdf_bytes(
        [
            "Folio No: 98765432 / 11",
            "HDFC Balanced Advantage Fund - Direct Plan Growth - ISIN: INF179K01BB8",
            "Closing Unit Balance: 250.500",
            "NAV on 01-Dec-2026: INR 520.40",
            "Total Cost Value: INR 100,000.00",
            "Market Value on 01-Dec-2026: INR 130,360.20",
        ]
    )
    with patch.dict("os.environ", {"CASPARSER_API_KEY": ""}, clear=False):
        with patch("casparser.read_cas_pdf", side_effect=ValueError("fallback test")):
            lots = parse_cas_pdf(pdf_bytes, password="")

    assert len(lots) == 1
    lot = lots[0]
    assert lot.isin == "INF179K01BB8"
    assert lot.folio_or_dp == "98765432"
    assert lot.units == pytest.approx(250.5, abs=0.001)
    assert lot.current_price == pytest.approx(520.4, abs=0.01)
    assert lot.current_value == pytest.approx(130360.20, abs=0.01)
    assert lot.cost_basis_per_unit == pytest.approx(100000.0 / 250.5, abs=0.01)


def _build_mfcentral_v21_pdf_bytes(rows: list[list[str]]) -> bytes:
    """Render a landscape bordered table matching MFCentralCASSummary_v2.1 layout."""
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)  # A4 landscape
    page.insert_text((36, 36), "MFCentral Consolidated Account Statement - Summary (v2.1)", fontsize=11)

    col_widths = [95, 255, 105, 95, 95, 120]
    x_positions = [36]
    for w in col_widths:
        x_positions.append(x_positions[-1] + w)
    row_height = 28
    y_top = 60

    for r_idx, row in enumerate(rows):
        y0 = y_top + r_idx * row_height
        y1 = y0 + row_height
        for c_idx, cell_text in enumerate(row):
            rect = pymupdf.Rect(x_positions[c_idx], y0, x_positions[c_idx + 1], y1)
            page.draw_rect(rect, color=(0.2, 0.2, 0.2), width=0.6)
            page.insert_text(
                (rect.x0 + 4, rect.y0 + 17),
                cell_text,
                fontsize=7.5,
            )

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_cas_pdf_mfcentral_v21_table_extraction_and_zero_balance_skip() -> None:
    rows = [
        [
            "Folio No.",
            "Scheme Details",
            "Invested Value (INR)",
            "Balance Units",
            "NAV",
            "Market Value (INR)",
        ],
        [
            "11111111/01",
            "HDFC Mid-Cap Opportunities Fund - Direct Plan - Growth",
            "100,000.00",
            "500.000",
            "220.50",
            "110,250.00",
        ],
        [
            "22222222/02",
            "HDFC Mid-Cap Opportunities Fund - Direct Plan - Growth",
            "50,000.00",
            "250.000",
            "220.50",
            "55,125.00",
        ],
        [
            "33333333/03",
            "Parag Parikh Flexi Cap Fund - Regular Plan - Growth",
            "200,000.00",
            "2000.000",
            "110.00",
            "220,000.00",
        ],
        [
            "44444444/04",
            "Axis Bluechip Fund - Direct Plan - Growth",
            "10,000.00",
            "0.000",
            "55.00",
            "0.00",
        ],
        [
            "55555555/05",
            "SBI Small Cap Fund - Direct Plan - Growth",
            "5,000.00",
            "10.000",
            "0.00",
            "0.00",
        ],
        [
            "Total",
            "Total",
            "365,000.00",
            "",
            "",
            "385,375.00",
        ],
    ]
    pdf_bytes = _build_mfcentral_v21_pdf_bytes(rows)

    with patch.dict("os.environ", {"CASPARSER_API_KEY": ""}, clear=False):
        with patch("casparser.read_cas_pdf", side_effect=ValueError("mfcentral v2.1 unsupported")):
            lots = parse_cas_pdf(pdf_bytes, password="")
            lots_repeat = parse_cas_pdf(pdf_bytes, password="")

    assert len(lots) == 3
    assert [l.isin for l in lots] == [l.isin for l in lots_repeat]  # deterministic synthetic keys

    hdfc_1, hdfc_2, ppfas = lots
    assert hdfc_1.isin.startswith("MFC")
    assert 6 <= len(hdfc_1.isin) <= 16
    assert hdfc_1.isin == hdfc_2.isin  # same normalized scheme name
    assert hdfc_1.folio_or_dp == "11111111/01"
    assert hdfc_2.folio_or_dp == "22222222/02"
    assert hdfc_1.plan_type == "DIRECT"
    assert hdfc_1.units == pytest.approx(500.0, abs=0.001)
    assert hdfc_1.current_price == pytest.approx(220.50, abs=0.01)
    assert hdfc_1.current_value == pytest.approx(110250.0, abs=0.01)
    assert hdfc_1.cost_basis_per_unit == pytest.approx(200.0, abs=0.01)

    assert ppfas.isin.startswith("MFC")
    assert ppfas.isin != hdfc_1.isin
    assert ppfas.plan_type == "REGULAR"
    assert ppfas.folio_or_dp == "33333333/03"
    assert ppfas.current_value == pytest.approx(220000.0, abs=0.01)

    # Duplicate-folio detection in X-Ray
    xray = run_portfolio_xray(lots)
    assert len(xray.duplicate_folio_alerts) == 1
    dup_msg = xray.duplicate_folio_alerts[0]
    assert "HDFC Mid-Cap Opportunities Fund - Direct Plan - Growth" in dup_msg
    assert "11111111/01" in dup_msg
    assert "22222222/02" in dup_msg
    assert dup_msg in xray.overlap_alerts


def test_xray_duplicate_folio_ignores_single_folio_and_distinct_schemes() -> None:
    lots = [
        ExternalHoldingLot(
            isin="INF179K01XQ0",
            name="HDFC Mid-Cap Opportunities Fund - Direct Plan - Growth",
            asset_class="MF",
            plan_type="DIRECT",
            folio_or_dp="11111111/01",
            purchase_date=date(2024, 1, 1),
            units=100.0,
            cost_basis_per_unit=150.0,
            current_price=200.0,
            current_value=20000.0,
        ),
        ExternalHoldingLot(
            isin="INF179K01XQ0",
            name="HDFC Mid-Cap Opportunities Fund - Direct Plan - Growth",
            asset_class="MF",
            plan_type="DIRECT",
            folio_or_dp="11111111/01",  # same folio
            purchase_date=date(2024, 6, 1),
            units=50.0,
            cost_basis_per_unit=180.0,
            current_price=200.0,
            current_value=10000.0,
        ),
        ExternalHoldingLot(
            isin="INF879O01027",
            name="Parag Parikh Flexi Cap Fund - Direct Plan - Growth",
            asset_class="MF",
            plan_type="DIRECT",
            folio_or_dp="22222222/02",
            purchase_date=date(2024, 2, 1),
            units=200.0,
            cost_basis_per_unit=70.0,
            current_price=85.0,
            current_value=17000.0,
        ),
    ]
    xray = run_portfolio_xray(lots)
    assert xray.duplicate_folio_alerts == []
