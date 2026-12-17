"""Server-side IPS PDF generation and AWS SES delivery for SEBI IA Pre-Advice Gate."""

from __future__ import annotations

import hashlib
import logging
import os
from datetime import UTC, datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.three_baskets.compliance.db_models import ClientOnboardingGateORM
from src.three_baskets.compliance.service import get_or_seed_regulatory_config, record_ips_delivery
from src.three_baskets.personalization.db_models import ClientProfileORM

logger = logging.getLogger(__name__)


def _escape_pdf_text(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


def generate_ips_pdf_bytes(
    profile: ClientProfileORM,
    entity_name: str,
    sebi_reg_number: str,
    grievance_email: str,
) -> bytes:
    """Generate a clean, deterministic single-page PDF Investment Policy Statement (IPS)."""
    issued_iso = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        f"{entity_name} - Investment Policy Statement (IPS)",
        f"SEBI Registration: {sebi_reg_number}",
        f"Issued At: {issued_iso}",
        "",
        f"Client ID: {profile.id}",
        f"Client Name: {profile.full_name}",
        f"Regulatory Mode: {profile.regulatory_mode}",
        f"KYC Verified: {'YES' if profile.kyc_verified else 'PENDING'}",
        "",
        "Mandatory Fiduciary Disclosures (SEBI IA Regulations):",
        "1. Advice is provided on a fiduciary, fee-only basis aligned to your documented risk profile.",
        "2. Direct-plan Mutual Funds and Direct Demat Equity/ETF execution with zero trail commissions.",
        "3. Custody and execution remain strictly in your own Demat/MF folios (CDSL/NSDL/RTA).",
        "4. Investments in securities markets are subject to market risks; past performance is not indicative.",
        f"5. Grievance Redressal: {grievance_email} | SCORES 2.0: https://scores.sebi.gov.in/ | SMART ODR: https://smartodr.in/",
    ]

    stream_cmds = ["BT", "/F1 11 Tf", "50 760 Td", "16 TL"]
    for idx, line in enumerate(lines):
        esc = _escape_pdf_text(line)
        if idx == 0:
            stream_cmds.append(f"({esc}) Tj")
        else:
            stream_cmds.append(f"T* ({esc}) Tj")
    stream_cmds.append("ET")
    content_stream = "\n".join(stream_cmds).encode("latin-1")

    objects: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("ascii")
            + content_stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(buf)


def deliver_ips_pdf_via_ses(
    db: Session,
    profile: ClientProfileORM,
    recipient_email: str,
    ses_client: Any | None = None,
) -> tuple[ClientOnboardingGateORM, str, str | None]:
    """Generate client IPS PDF, email via AWS SES if configured, and record WORM receipt."""
    cfg = get_or_seed_regulatory_config(db)
    pdf_bytes = generate_ips_pdf_bytes(
        profile=profile,
        entity_name=cfg.entity_name,
        sebi_reg_number=cfg.sebi_reg_number,
        grievance_email=cfg.grievance_officer_email,
    )
    pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()

    sender = (
        os.getenv("SIKKA_SES_SENDER_EMAIL")
        or os.getenv("SES_SENDER_EMAIL")
        or ""
    ).strip()
    strict_ses = os.getenv("SIKKA_SES_STRICT", "false").strip().lower() in {"1", "true", "yes"}
    ses_message_id: str | None = None

    if sender:
        msg = MIMEMultipart()
        msg["Subject"] = f"{cfg.entity_name} — Your Investment Policy Statement (IPS) & Risk Profile"
        msg["From"] = sender
        msg["To"] = recipient_email

        body = (
            f"Dear {profile.full_name},\n\n"
            f"Attached is your Investment Policy Statement (IPS) and Risk Profile summary from {cfg.entity_name} "
            f"(SEBI Reg: {cfg.sebi_reg_number}).\n\n"
            f"Document SHA-256 Digest: {pdf_sha256}\n\n"
            f"For support or grievances, write to {cfg.grievance_officer_email}.\n"
        )
        msg.attach(MIMEText(body, "plain", "utf-8"))

        attachment = MIMEApplication(pdf_bytes, _subtype="pdf")
        attachment.add_header("Content-Disposition", "attachment", filename=f"Sikka_IPS_{profile.id}.pdf")
        msg.attach(attachment)

        try:
            if ses_client is None:
                import boto3

                ses_client = boto3.client("ses", region_name=os.getenv("AWS_REGION", "ap-south-1"))
            resp = ses_client.send_raw_email(
                Source=sender,
                Destinations=[recipient_email],
                RawMessage={"Data": msg.as_bytes()},
            )
            ses_message_id = resp.get("MessageId")
        except Exception as exc:
            if strict_ses:
                raise HTTPException(status_code=503, detail=f"AWS SES IPS delivery failed: {exc}") from exc
            logger.warning("AWS SES IPS email failed for %s (%s): %s", profile.id, recipient_email, exc)
    elif strict_ses:
        raise HTTPException(
            status_code=503,
            detail="SIKKA_SES_SENDER_EMAIL is required when SIKKA_SES_STRICT=true.",
        )

    gate = record_ips_delivery(
        db,
        client_id=profile.id,
        ips_pdf_sha256=pdf_sha256,
        recipient_email=recipient_email,
    )
    return gate, pdf_sha256, ses_message_id
