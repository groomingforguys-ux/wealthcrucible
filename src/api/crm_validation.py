"""Validation and normalization for prospect contact details."""

from __future__ import annotations

import re

_EMAIL_PATTERN = re.compile(
    r"^(?!\.)(?!.*\.\.)[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}(?<!\.)@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$"
)
_INDIAN_MOBILE_PATTERN = re.compile(r"(?:\+?91)?[6-9][0-9]{9}$")


def normalize_crm_email(email: str | None) -> str | None:
    if email is None or email == "":
        return None
    if not isinstance(email, str):
        raise ValueError("Enter a valid email address, for example name@gmail.com.")
    normalized = email.strip().lower()
    if len(normalized) > 254 or not _EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Enter a valid email address, for example name@gmail.com.")
    return normalized


def normalize_indian_mobile(phone: str | None) -> str | None:
    if phone is None or phone == "":
        return None
    if not isinstance(phone, str):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    if not phone.strip():
        return None
    compact = re.sub(r"[\s().-]", "", phone.strip())
    if not _INDIAN_MOBILE_PATTERN.fullmatch(compact):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    digits = re.sub(r"\D", "", compact)
    return digits[-10:]
