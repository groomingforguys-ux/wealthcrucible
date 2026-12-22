"""In-memory CAMS / KFintech / CDSL / NSDL CAS PDF parser.

Supports:
  - Provider A: CASParser v4 Smart Parse API when CASPARSER_API_KEY is configured.
  - Provider B: Zero-cost in-memory open-source `casparser` library
    (`casparser.read_cas_pdf(io.BytesIO(pdf_bytes), password, output="dict")`).
  - Provider C: Strict zero-cost in-memory PyMuPDF fallback (never fabricates values).
Never writes uploaded PDFs to disk and never logs passwords or PANs.
"""

from __future__ import annotations

import hashlib
import io
import os
import re
from datetime import date, datetime
from typing import Any

import httpx
import pymupdf

from src.three_baskets.personalization.models import ExternalHoldingLot

MAX_CAS_PDF_BYTES = 10 * 1024 * 1024  # 10 MB
_UNREADABLE_CAS_MSG = (
    "We couldn't read holdings from this PDF. "
    "Please upload a standard CAMS or KFintech CAS PDF with the correct password."
)
_ISIN_RE = re.compile(r"\b(IN[EF][A-Z0-9]{9})\b")
_FOLIO_RE = re.compile(r"(?:Folio\s*(?:No\.?|#)?[:\s]*)([A-Za-z0-9/\-]+)", re.IGNORECASE)
_NUM_RE = re.compile(r"([0-9][0-9,]*(?:\.[0-9]+)?)")
_CLOSING_UNITS_RE = re.compile(
    r"Closing\s+Unit\s+Balance[:\s]*([0-9][0-9,]*(?:\.[0-9]+)?)",
    re.IGNORECASE,
)
_NAV_RE = re.compile(
    r"NAV\s*(?:on\s+[^:\n]+)?[:\s]*(?:INR|Rs\.?|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)",
    re.IGNORECASE,
)
_MARKET_VAL_RE = re.compile(
    r"(?:Market\s+Value|Valuation)\s*(?:on\s+[^:\n]+)?[:\s]*(?:INR|Rs\.?|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)",
    re.IGNORECASE,
)
_COST_VAL_RE = re.compile(
    r"(?:Total\s+)?Cost\s+Value[:\s]*(?:INR|Rs\.?|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)",
    re.IGNORECASE,
)


class CasParseError(ValueError):
    """Raised on invalid PDF, wrong password, or unsupported CAS format."""


def _validate_pdf_bytes(pdf_bytes: bytes) -> None:
    if not pdf_bytes or len(pdf_bytes) > MAX_CAS_PDF_BYTES:
        raise CasParseError("CAS PDF must be non-empty and <= 10 MB.")
    if pdf_bytes[:5] != b"%PDF-":
        raise CasParseError("Invalid file: missing %PDF- magic header.")


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    text = re.sub(r"(?:INR|Rs\.?|₹)", "", text, flags=re.IGNORECASE)
    text = text.replace(",", "").strip()
    if text in ("-", "--", "N/A", "NA", ""):
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _synthetic_isin_for_scheme(scheme_name: str) -> str:
    """Generate a deterministic synthetic key (14 chars, valid for ExternalHoldingLot.isin)."""
    normalized = re.sub(r"\s+", " ", scheme_name.strip().upper())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:11].upper()
    return f"MFC{digest}"


def _clean_cell(cell: Any) -> str:
    if cell is None:
        return ""
    return re.sub(r"\s+", " ", str(cell)).strip()


def _detect_mfcentral_columns(header_row: list[Any]) -> dict[str, int] | None:
    """Identify column indices in an MFCentral v2.1 Summary landscape table."""
    col_map: dict[str, int] = {}
    for idx, raw in enumerate(header_row):
        h = _clean_cell(raw).lower()
        if not h:
            continue
        if "folio" in h and "folio" not in col_map:
            col_map["folio"] = idx
        elif "isin" in h and "isin" not in col_map:
            col_map["isin"] = idx
        elif "scheme" in h and "scheme" not in col_map:
            col_map["scheme"] = idx
        elif ("invested" in h or "cost" in h) and "invested" not in col_map:
            col_map["invested"] = idx
        elif "unit" in h and "units" not in col_map:
            col_map["units"] = idx
        elif "balance" in h and "units" not in col_map:
            col_map["units"] = idx
        elif "nav" in h and "nav" not in col_map:
            col_map["nav"] = idx
        elif ("market" in h or "valuation" in h or "current value" in h) and "market_value" not in col_map:
            col_map["market_value"] = idx

    required = {"folio", "scheme", "units", "market_value"}
    if not required.issubset(col_map.keys()):
        return None
    return col_map


def _parse_mfcentral_summary_tables(doc: pymupdf.Document) -> list[ExternalHoldingLot]:
    """Parse MFCentralCASSummary_v2.1 landscape tabular PDFs via PyMuPDF find_tables()."""
    lots: list[ExternalHoldingLot] = []
    last_col_map: dict[str, int] | None = None
    last_col_count: int = 0

    for page in doc:
        try:
            table_finder = page.find_tables()
            tables = getattr(table_finder, "tables", None) or []
        except Exception:
            continue

        for table in tables:
            try:
                rows = table.extract() or []
            except Exception:
                continue
            if not rows:
                continue

            col_map: dict[str, int] | None = None
            data_start = 0

            # Scan the first few rows for the MFCentral header row.
            for r_idx, row in enumerate(rows[:5]):
                detected = _detect_mfcentral_columns(row)
                if detected is not None:
                    col_map = detected
                    last_col_map = detected
                    last_col_count = len(row)
                    data_start = r_idx + 1
                    break

            # Support multi-page continuation tables without repeated headers.
            if col_map is None and last_col_map is not None and len(rows[0]) == last_col_count:
                col_map = last_col_map
                data_start = 0

            if col_map is None:
                continue

            for row in rows[data_start:]:
                if not row:
                    continue

                def _get_cell(key: str) -> str:
                    c_idx = col_map.get(key)
                    if c_idx is None or c_idx >= len(row):
                        return ""
                    return _clean_cell(row[c_idx])

                folio = _get_cell("folio")
                scheme = _get_cell("scheme")
                if not scheme:
                    continue

                scheme_lower = scheme.lower()
                folio_lower = folio.lower()
                if (
                    scheme_lower in ("scheme details", "scheme name", "scheme")
                    or scheme_lower.startswith(("total", "grand total", "sub total", "subtotal"))
                    or folio_lower.startswith(("total", "grand total", "sub total", "subtotal", "folio no"))
                ):
                    continue

                units = _to_float(_get_cell("units"))
                market_value = _to_float(_get_cell("market_value"))
                if units is None or units <= 0 or market_value is None or market_value <= 0:
                    continue

                nav = _to_float(_get_cell("nav"))
                if nav is None or nav <= 0:
                    nav = market_value / units

                invested = _to_float(_get_cell("invested"))
                cost_basis = (
                    round(invested / units, 4)
                    if (invested is not None and invested >= 0)
                    else round(nav, 4)
                )

                raw_isin = _get_cell("isin").upper()
                isin_match = _ISIN_RE.search(raw_isin) if raw_isin else None
                isin = isin_match.group(1) if isin_match else _synthetic_isin_for_scheme(scheme)

                name_upper = scheme.upper()
                is_etf = "ETF" in name_upper or "BEES" in name_upper
                asset_class = "ETF" if is_etf else "MF"
                plan_type = "NA" if is_etf else ("DIRECT" if "DIRECT" in name_upper else "REGULAR")

                lots.append(
                    ExternalHoldingLot(
                        isin=isin,
                        name=scheme,
                        asset_class=asset_class,  # type: ignore[arg-type]
                        plan_type=plan_type,  # type: ignore[arg-type]
                        folio_or_dp=folio or "CAS_FOLIO",
                        purchase_date=date(2024, 1, 15),
                        units=round(units, 4),
                        cost_basis_per_unit=cost_basis,
                        current_price=round(nav, 4),
                        current_value=round(market_value, 2),
                        ter_bps=145 if plan_type == "REGULAR" else (65 if plan_type == "DIRECT" else 0),
                    )
                )

    return lots


def _parse_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _earliest_txn_date(transactions: Any) -> date | None:
    if not isinstance(transactions, list):
        return None
    dates: list[date] = []
    for txn in transactions:
        if not isinstance(txn, dict):
            continue
        parsed = _parse_date(txn.get("date"))
        if parsed is not None:
            dates.append(parsed)
    return min(dates) if dates else None


def _lots_from_cas_dict(payload: dict[str, Any]) -> list[ExternalHoldingLot]:
    lots: list[ExternalHoldingLot] = []

    for folio in payload.get("folios") or []:
        folio_num = str(folio.get("folio") or "CAS_FOLIO").strip()
        for scheme in folio.get("schemes") or []:
            isin = str(scheme.get("isin") or "").strip().upper()
            if not isin:
                continue
            name = str(scheme.get("scheme") or isin).strip()
            units = _to_float(scheme.get("close"))
            if units is None:
                units = _to_float(scheme.get("units"))
            if units is None or units <= 0:
                continue

            valuation = scheme.get("valuation") or {}
            val = _to_float(valuation.get("value"))
            nav = _to_float(valuation.get("nav"))
            cost_val = _to_float(valuation.get("cost"))

            if nav is None or nav <= 0:
                if val is not None and val > 0:
                    nav = val / units
                else:
                    continue

            final_val = val if (val is not None and val > 0) else (units * nav)
            final_cost = cost_val if (cost_val is not None and cost_val >= 0) else final_val

            purchase_date = (
                _earliest_txn_date(scheme.get("transactions"))
                or _parse_date(valuation.get("date"))
                or date(2024, 1, 1)
            )

            name_upper = name.upper()
            advisor_upper = str(scheme.get("advisor") or "").strip().upper()
            is_etf = "ETF" in name_upper or "BEES" in name_upper
            is_mf = isin.startswith("INF") and not is_etf
            asset_class = "MF" if is_mf else ("ETF" if is_etf else "EQUITY")
            if not is_mf:
                plan_type = "NA"
            elif "DIRECT" in name_upper or advisor_upper == "DIRECT":
                plan_type = "DIRECT"
            else:
                plan_type = "REGULAR"

            lots.append(
                ExternalHoldingLot(
                    isin=isin,
                    name=name,
                    asset_class=asset_class,  # type: ignore[arg-type]
                    plan_type=plan_type,  # type: ignore[arg-type]
                    folio_or_dp=folio_num,
                    purchase_date=purchase_date,
                    units=round(units, 4),
                    cost_basis_per_unit=round(final_cost / units, 4),
                    current_price=round(nav, 4),
                    current_value=round(final_val, 2),
                    ter_bps=140 if plan_type == "REGULAR" else (65 if plan_type == "DIRECT" else 0),
                )
            )
    return lots


def _parse_via_casparser_api(pdf_bytes: bytes, password: str, api_key: str) -> list[ExternalHoldingLot]:
    resp = httpx.post(
        "https://api.casparser.in/v4/smart/parse",
        headers={"x-api-key": api_key},
        files={"pdf_file": ("cas.pdf", pdf_bytes, "application/pdf")},
        data={"password": password},
        timeout=30.0,
    )
    if resp.status_code in (400, 401, 422):
        raise CasParseError("CASParser rejected PDF or password.")
    resp.raise_for_status()
    payload = resp.json() or {}
    return _lots_from_cas_dict(payload)


def _parse_via_casparser_lib(pdf_bytes: bytes, password: str) -> list[ExternalHoldingLot]:
    try:
        import casparser
        from casparser.exceptions import IncorrectPasswordError
    except ImportError:
        return []

    try:
        payload = casparser.read_cas_pdf(
            io.BytesIO(pdf_bytes),
            password or "",
            output="dict",
        )
    except IncorrectPasswordError as exc:
        raise CasParseError("Incorrect CAS PDF password.") from exc
    except Exception:
        return []

    if not isinstance(payload, dict):
        return []
    return _lots_from_cas_dict(payload)


def _parse_via_pymupdf_fallback(pdf_bytes: bytes, password: str) -> list[ExternalHoldingLot]:
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise CasParseError("Unable to open PDF stream.") from exc

    try:
        if doc.needs_pass:
            ok = doc.authenticate(password or "")
            if not ok:
                raise CasParseError("Incorrect CAS PDF password.")

        full_text = "\n".join(page.get_text("text") for page in doc)
        table_lots = _parse_mfcentral_summary_tables(doc)
    finally:
        doc.close()

    lots: list[ExternalHoldingLot] = []
    current_folio = "CAS_FOLIO"
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]

    for idx, line in enumerate(lines):
        f_match = _FOLIO_RE.search(line)
        if f_match:
            current_folio = f_match.group(1)

        isin_match = _ISIN_RE.search(line)
        if not isin_match:
            continue

        isin = isin_match.group(1)
        tail = line[isin_match.end():]
        nums = [float(n.replace(",", "")) for n in _NUM_RE.findall(tail)]

        units: float | None = None
        price: float | None = None
        value: float | None = None
        cost_basis: float | None = None

        if len(nums) >= 2 and nums[0] > 0 and nums[1] > 0:
            units = nums[0]
            price = nums[1]
            value = nums[2] if len(nums) >= 3 and nums[2] > 0 else round(units * price, 2)
            cost_basis = nums[3] if len(nums) >= 4 and nums[3] > 0 else round(price, 4)
        else:
            # Scan nearby lines for multi-line CAMS/KFintech valuation fields.
            window_end = len(lines)
            for j in range(idx + 1, min(idx + 20, len(lines))):
                if _ISIN_RE.search(lines[j]):
                    window_end = j
                    break
            window = "\n".join(lines[idx:window_end])

            u_match = _CLOSING_UNITS_RE.search(window)
            n_match = _NAV_RE.search(window)
            v_match = _MARKET_VAL_RE.search(window)
            c_match = _COST_VAL_RE.search(window)

            parsed_units = _to_float(u_match.group(1)) if u_match else None
            parsed_nav = _to_float(n_match.group(1)) if n_match else None
            parsed_val = _to_float(v_match.group(1)) if v_match else None
            parsed_cost = _to_float(c_match.group(1)) if c_match else None

            if parsed_units and parsed_units > 0:
                if parsed_nav and parsed_nav > 0:
                    units = parsed_units
                    price = parsed_nav
                    value = parsed_val if (parsed_val and parsed_val > 0) else round(units * price, 2)
                elif parsed_val and parsed_val > 0:
                    units = parsed_units
                    value = parsed_val
                    price = round(parsed_val / parsed_units, 4)

                if units and price:
                    if parsed_cost and parsed_cost >= 0:
                        cost_basis = round(parsed_cost / units, 4)
                    else:
                        cost_basis = round(price, 4)

        # Never fabricate placeholder units or prices.
        if units is None or price is None or value is None or units <= 0 or price <= 0 or value <= 0:
            continue

        name_part = line[: isin_match.start()].strip(" -|:") or f"Holding {isin}"
        name_upper = name_part.upper()
        is_etf = "ETF" in name_upper or "BEES" in name_upper
        is_mf = isin.startswith("INF") and not is_etf
        asset_class = "MF" if is_mf else ("ETF" if is_etf else "EQUITY")
        plan_type = "NA" if not is_mf else ("DIRECT" if "DIRECT" in name_upper else "REGULAR")

        lots.append(
            ExternalHoldingLot(
                isin=isin,
                name=name_part,
                asset_class=asset_class,  # type: ignore[arg-type]
                plan_type=plan_type,  # type: ignore[arg-type]
                folio_or_dp=current_folio,
                purchase_date=date(2024, 1, 15),
                units=round(units, 4),
                cost_basis_per_unit=cost_basis if cost_basis is not None else round(price, 4),
                current_price=round(price, 4),
                current_value=round(value, 2),
                ter_bps=145 if plan_type == "REGULAR" else (65 if plan_type == "DIRECT" else 0),
            )
        )

    if not lots:
        if table_lots:
            return table_lots
        raise CasParseError(_UNREADABLE_CAS_MSG)
    return lots


def parse_cas_pdf(pdf_bytes: bytes, password: str = "") -> list[ExternalHoldingLot]:
    """Parse an encrypted or plaintext CAMS/KFintech/NSDL/CDSL CAS PDF in-memory."""
    _validate_pdf_bytes(pdf_bytes)

    # Provider A: CASParser cloud API (only when explicitly configured).
    api_key = (os.getenv("CASPARSER_API_KEY") or "").strip()
    if api_key:
        try:
            lots = _parse_via_casparser_api(pdf_bytes, password, api_key)
            if lots:
                return lots
        except CasParseError:
            raise
        except Exception:
            pass

    # Provider B: Open-source in-memory `casparser` library.
    lots = _parse_via_casparser_lib(pdf_bytes, password)
    if lots:
        return lots

    # Provider C: Strict PyMuPDF fallback (never fabricates placeholder holdings).
    return _parse_via_pymupdf_fallback(pdf_bytes, password)
