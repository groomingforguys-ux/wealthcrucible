"""Production Communications Dispatch: SMS OTP, AWS SES Email, and WhatsApp.

Never swallows production failures silently when sending OTPs: if `app_env == "production"`
and no SMS provider is configured, `dispatch_sms_otp` raises RuntimeError so unverified
logins cannot proceed.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from src.config import get_settings

logger = logging.getLogger(__name__)


class NotificationNotConfiguredError(RuntimeError):
    """Raised when a required production notification channel is unconfigured."""


def dispatch_sms_otp(phone: str, otp: str) -> dict[str, Any]:
    """Send 6-digit login OTP via MSG91, Kaleyra, or AWS SNS."""
    settings = get_settings()
    provider = settings.sms_provider

    if provider == "none":
        if settings.app_env == "production":
            raise NotificationNotConfiguredError(
                "SMS_PROVIDER is not configured in production (supported: msg91, kaleyra, sns)."
            )
        logger.info("[SMS-DEV] Simulated OTP %s to %s", otp, phone)
        return {"provider": "dev_console", "status": "DEV_SIMULATED"}

    if provider == "msg91":
        if not settings.sms_api_key or not settings.sms_template_id:
            raise NotificationNotConfiguredError("MSG91 requires SMS_API_KEY and SMS_TEMPLATE_ID.")
        mobile = phone.lstrip("+")
        resp = httpx.post(
            "https://control.msg91.com/api/v5/otp",
            headers={"authkey": settings.sms_api_key, "Content-Type": "application/json"},
            json={
                "template_id": settings.sms_template_id,
                "mobile": mobile,
                "otp": otp,
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        return {"provider": "msg91", "status": "SENT", "raw": resp.json()}

    if provider == "kaleyra":
        if not settings.sms_api_key:
            raise NotificationNotConfiguredError("Kaleyra requires SMS_API_KEY.")
        resp = httpx.post(
            "https://api.kaleyra.io/v1/HXIN/messages",
            headers={"api-key": settings.sms_api_key},
            data={
                "to": phone,
                "type": "OTP",
                "sender": settings.sms_sender_id,
                "body": f"Your SikkaWealth verification code is {otp}. Valid for 5 minutes.",
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        return {"provider": "kaleyra", "status": "SENT"}

    if provider == "sns":
        import boto3

        client = boto3.client("sns", region_name=settings.aws_region)
        res = client.publish(
            PhoneNumber=phone,
            Message=f"Your SikkaWealth verification code is {otp}. Valid for 5 minutes.",
            MessageAttributes={
                "AWS.SNS.SMS.SMSType": {"DataType": "String", "StringValue": "Transactional"},
                "AWS.SNS.SMS.SenderID": {"DataType": "String", "StringValue": settings.sms_sender_id},
            },
        )
        return {"provider": "sns", "status": "SENT", "message_id": res.get("MessageId")}

    raise NotificationNotConfiguredError(f"Unsupported SMS provider: {provider}")


def send_email_ses(*, to_email: str, subject: str, html_body: str, text_body: str = "") -> dict[str, Any]:
    """Send transactional email (CRM invites, GST invoices, onboarding) via AWS SES."""
    settings = get_settings()
    if settings.app_env != "production" and not settings.ses_sender_email:
        return {"status": "DEV_SKIPPED"}
    try:
        import boto3

        ses = boto3.client("ses", region_name=settings.aws_region)
        res = ses.send_email(
            Source=settings.ses_sender_email,
            Destination={"ToAddresses": [to_email]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {
                    "Html": {"Data": html_body, "Charset": "UTF-8"},
                    **({"Text": {"Data": text_body, "Charset": "UTF-8"}} if text_body else {}),
                },
            },
        )
        return {"status": "SENT", "message_id": res.get("MessageId")}
    except Exception as exc:
        logger.warning("[SES] Email dispatch failed for %s: %s", to_email, exc)
        return {"status": "FAILED", "error": str(exc)}
