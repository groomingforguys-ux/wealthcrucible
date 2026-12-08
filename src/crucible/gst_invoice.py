"""Indian GST Tax Invoice Generator (SAC 997159 — Investment Advisory Services).

Ported & adapted from quant-algo-saas/src/lib/billing-invoice-generator.ts.
Supports intra-state (CGST 9% + SGST 9%) and inter-state (IGST 18%) splits,
15-char GSTIN validation, Indian currency in words, and print-ready HTML rendering.
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from typing import Any

from src.config import get_settings

GST_STATE_CODES: dict[str, str] = {
    "JAMMU_AND_KASHMIR": "01",
    "HIMACHAL_PRADESH": "02",
    "PUNJAB": "03",
    "CHANDIGARH": "04",
    "UTTARAKHAND": "05",
    "HARYANA": "06",
    "DELHI": "07",
    "RAJASTHAN": "08",
    "UTTAR_PRADESH": "09",
    "BIHAR": "10",
    "SIKKIM": "11",
    "ARUNACHAL_PRADESH": "12",
    "NAGALAND": "13",
    "MANIPUR": "14",
    "MIZORAM": "15",
    "TRIPURA": "16",
    "MEGHALAYA": "17",
    "ASSAM": "18",
    "WEST_BENGAL": "19",
    "JHARKHAND": "20",
    "ODISHA": "21",
    "CHHATTISGARH": "22",
    "MADHYA_PRADESH": "23",
    "GUJARAT": "24",
    "DAMAN_AND_DIU": "25",
    "DADRA_AND_NAGAR_HAVELI": "26",
    "MAHARASHTRA": "27",
    "ANDHRA_PRADESH_OLD": "28",
    "KARNATAKA": "29",
    "GOA": "30",
    "LAKSHADWEEP": "31",
    "KERALA": "32",
    "TAMIL_NADU": "33",
    "PUDUCHERRY": "34",
    "ANDAMAN_AND_NICOBAR_ISLANDS": "35",
    "TELANGANA": "36",
    "ANDHRA_PRADESH": "37",
    "LADAKH": "38",
}

_STATE_CODE_TO_NAME = {v: k.replace("_", " ").title() for k, v in GST_STATE_CODES.items()}
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")

_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def validate_gstin(gstin: str | None) -> bool:
    return bool(gstin and _GSTIN_RE.match(gstin.strip().upper()))


def resolve_state_code(state_or_gstin: str | None, default_code: str = "07") -> str:
    if not state_or_gstin:
        return default_code
    clean = state_or_gstin.strip().upper()
    if validate_gstin(clean):
        return clean[:2]
    key = clean.replace(" ", "_").replace("-", "_")
    if key in GST_STATE_CODES:
        return GST_STATE_CODES[key]
    for k, code in GST_STATE_CODES.items():
        if k in key or key in k:
            return code
    return default_code


def _two_digits_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    return (_TENS[n // 10] + (" " + _ONES[n % 10] if n % 10 else "")).strip()


def _integer_to_indian_words(num: int) -> str:
    if num == 0:
        return "Zero"
    parts: list[str] = []
    crores = num // 10_000_000
    num %= 10_000_000
    lakhs = num // 100_000
    num %= 100_000
    thousands = num // 1_000
    num %= 1_000
    hundreds = num // 100
    rem = num % 100

    if crores:
        parts.append(f"{_integer_to_indian_words(crores)} Crore")
    if lakhs:
        parts.append(f"{_two_digits_words(lakhs)} Lakh")
    if thousands:
        parts.append(f"{_two_digits_words(thousands)} Thousand")
    if hundreds:
        parts.append(f"{_ONES[hundreds]} Hundred")
    if rem:
        if parts:
            parts.append("and")
        parts.append(_two_digits_words(rem))
    return " ".join(p for p in parts if p).strip()


def inr_to_words(amount: float) -> str:
    rupees = int(amount)
    paise = round((amount - rupees) * 100)
    words = f"Indian Rupees {_integer_to_indian_words(rupees)}"
    if paise > 0:
        words += f" and {_two_digits_words(paise)} Paise"
    return words + " Only"


def build_gst_invoice_payload(
    *,
    invoice_number: str,
    client_id: str,
    customer_name: str,
    customer_state: str | None,
    customer_gstin: str | None,
    plan_type: str,
    billing_cycle: str,
    base_inr: float,
    gst_inr: float,
    total_inr: float,
    payment_order_id: str,
    gateway_payment_id: str | None,
    issued_at: datetime,
    sac_code: str = "997159",
) -> dict[str, Any]:
    settings = get_settings()
    supplier_code = settings.gst_supplier_state_code or "07"
    place_code = resolve_state_code(customer_gstin or customer_state, default_code=supplier_code)
    is_inter_state = place_code != supplier_code

    if is_inter_state:
        cgst_inr, sgst_inr, igst_inr = 0.0, 0.0, round(gst_inr, 2)
    else:
        cgst_inr = round(gst_inr / 2.0, 2)
        sgst_inr = round(gst_inr - cgst_inr, 2)
        igst_inr = 0.0

    fy = (
        f"FY{issued_at.year}-{str(issued_at.year + 1)[-2:]}"
        if issued_at.month >= 4
        else f"FY{issued_at.year - 1}-{str(issued_at.year)[-2:]}"
    )
    return {
        "invoice_number": invoice_number,
        "financial_year": fy,
        "invoice_date": issued_at.strftime("%d-%b-%Y"),
        "sac_code": sac_code,
        "place_of_supply": f"{_STATE_CODE_TO_NAME.get(place_code, customer_state or 'India')} ({place_code})",
        "is_inter_state": is_inter_state,
        "supplier": {
            "legal_name": settings.gst_supplier_legal_name,
            "trade_name": settings.gst_supplier_trade_name,
            "gstin": settings.gst_supplier_gstin or "PENDING_GSTIN",
            "pan": settings.gst_supplier_pan or "PENDING_PAN",
            "state": settings.gst_supplier_state,
            "state_code": supplier_code,
            "address": settings.gst_supplier_address,
            "support_email": settings.gst_support_email,
        },
        "customer": {
            "client_id": client_id,
            "name": customer_name or client_id,
            "gstin": customer_gstin or "Unregistered (B2C)",
            "state": customer_state or settings.gst_supplier_state,
        },
        "line_item": {
            "description": f"SikkaWealth {plan_type} Advisory Subscription ({billing_cycle})",
            "sac_code": sac_code,
            "base_inr": round(base_inr, 2),
            "cgst_inr": cgst_inr,
            "sgst_inr": sgst_inr,
            "igst_inr": igst_inr,
            "total_inr": round(total_inr, 2),
        },
        "totals": {
            "base_inr": round(base_inr, 2),
            "cgst_inr": cgst_inr,
            "sgst_inr": sgst_inr,
            "igst_inr": igst_inr,
            "total_tax_inr": round(gst_inr, 2),
            "grand_total_inr": round(total_inr, 2),
            "amount_in_words": inr_to_words(total_inr),
        },
        "payment": {
            "order_id": payment_order_id,
            "gateway_payment_id": gateway_payment_id or "",
        },
    }


def render_gst_invoice_html(inv: dict[str, Any]) -> str:
    esc = html.escape
    sup = inv["supplier"]
    cust = inv["customer"]
    item = inv["line_item"]
    tot = inv["totals"]
    tax_rows = (
        f"<tr><td colspan='2'>IGST (18%)</td><td style='text-align:right'>₹{tot['igst_inr']:,.2f}</td></tr>"
        if inv["is_inter_state"]
        else (
            f"<tr><td colspan='2'>CGST (9%)</td><td style='text-align:right'>₹{tot['cgst_inr']:,.2f}</td></tr>"
            f"<tr><td colspan='2'>SGST (9%)</td><td style='text-align:right'>₹{tot['sgst_inr']:,.2f}</td></tr>"
        )
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Tax Invoice {esc(inv['invoice_number'])}</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; color: #16230F; background: #F7F7F2; margin: 0; padding: 32px; }}
  .sheet {{ max-width: 760px; margin: 0 auto; background: #fff; border: 1px solid #d5dcd0; border-radius: 12px; padding: 32px; }}
  .hdr {{ display: flex; justify-content: space-between; border-bottom: 2px solid #192811; padding-bottom: 16px; }}
  h1 {{ margin: 0; font-size: 22px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 24px; font-size: 14px; }}
  th, td {{ padding: 10px 8px; border-bottom: 1px solid #e6ece2; text-align: left; }}
  th {{ background: #F5FCEB; font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; }}
  .tot {{ font-weight: 700; font-size: 16px; background: #F5FCEB; }}
  .muted {{ color: #5B6B54; font-size: 12px; }}
</style>
</head>
<body>
<div class="sheet">
  <div class="hdr">
    <div>
      <h1>{esc(sup['trade_name'])}</h1>
      <div class="muted">{esc(sup['legal_name'])}</div>
      <div class="muted">GSTIN: {esc(sup['gstin'])} · {esc(sup['address'])}</div>
    </div>
    <div style="text-align:right">
      <strong>TAX INVOICE</strong>
      <div>No: {esc(inv['invoice_number'])}</div>
      <div class="muted">Date: {esc(inv['invoice_date'])}</div>
    </div>
  </div>
  <div style="display:flex; justify-content:space-between; margin-top:20px; font-size:13px;">
    <div>
      <div class="muted">Billed To</div>
      <strong>{esc(cust['name'])}</strong> ({esc(cust['client_id'])})<br />
      GSTIN: {esc(cust['gstin'])} · State: {esc(cust['state'])}
    </div>
    <div style="text-align:right">
      <div class="muted">Place of Supply</div>
      <strong>{esc(inv['place_of_supply'])}</strong><br />
      <span class="muted">Reverse Charge: No</span>
    </div>
  </div>
  <table>
    <thead><tr><th>Description</th><th>SAC</th><th style="text-align:right">Amount (INR)</th></tr></thead>
    <tbody>
      <tr><td>{esc(item['description'])}</td><td>{esc(item['sac_code'])}</td><td style="text-align:right">₹{tot['base_inr']:,.2f}</td></tr>
      {tax_rows}
      <tr class="tot"><td colspan="2">Grand Total</td><td style="text-align:right">₹{tot['grand_total_inr']:,.2f}</td></tr>
    </tbody>
  </table>
  <p style="margin-top:16px; font-size:13px;"><strong>Amount in Words:</strong> {esc(tot['amount_in_words'])}</p>
  <p class="muted" style="margin-top:24px;">Order Ref: {esc(inv['payment']['order_id'])} · Payment Ref: {esc(inv['payment']['gateway_payment_id'])} · Support: {esc(sup['support_email'])}</p>
</div>
</body>
</html>"""
