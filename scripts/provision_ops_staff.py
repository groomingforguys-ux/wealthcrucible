"""Manage the Google Workspace allowlist for the Ops Terminal."""

from __future__ import annotations

import argparse
import sys
import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy import func

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.api.crm_validation import normalize_crm_email
from src.api.ops_auth import CANONICAL_OPS_ROLES
from src.config import get_settings
from src.db.models import OpsAuthSession, OpsStaff
from src.db.session import session_scope


def _normalized_email(email: str) -> str:
    normalized = normalize_crm_email(email)
    if normalized is None:
        raise ValueError("A valid company email address is required.")
    domain = get_settings().ops_allowed_email_domain.strip().lower().lstrip("@")
    if normalized.rpartition("@")[2] != domain:
        raise ValueError(f"Email must belong to @{domain}.")
    return normalized


def _find_staff(email: str) -> OpsStaff | None:
    with session_scope() as session:
        staff = session.query(OpsStaff).filter(func.lower(OpsStaff.email) == email).one_or_none()
        if staff is not None:
            session.expunge(staff)
        return staff


def add_staff(email: str, name: str, role: str) -> str:
    email = _normalized_email(email)
    role = role.strip().upper()
    if role not in CANONICAL_OPS_ROLES:
        raise ValueError(f"Role must be one of: {', '.join(sorted(CANONICAL_OPS_ROLES))}.")
    if not name.strip():
        raise ValueError("Name is required.")
    if _find_staff(email) is not None:
        raise ValueError("A staff account with that email already exists.")

    staff_id = f"OPS_{uuid.uuid4().hex[:16].upper()}"
    with session_scope() as session:
        session.add(
            OpsStaff(
                staff_id=staff_id,
                name=name.strip(),
                email=email,
                role=role,
                is_active=True,
            )
        )
    return staff_id


def set_staff_active(email: str, is_active: bool) -> str:
    email = _normalized_email(email)
    with session_scope() as session:
        staff = session.query(OpsStaff).filter(func.lower(OpsStaff.email) == email).one_or_none()
        if staff is None:
            raise ValueError("No staff account exists with that email.")
        staff.is_active = is_active
        if not is_active:
            session.query(OpsAuthSession).filter(
                OpsAuthSession.staff_id == staff.staff_id,
                OpsAuthSession.revoked_at.is_(None),
            ).update({OpsAuthSession.revoked_at: datetime.utcnow()}, synchronize_session=False)
        return staff.staff_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)

    add = actions.add_parser("add", help="Add an active allowlisted staff account")
    add.add_argument("--email", required=True)
    add.add_argument("--name", required=True)
    add.add_argument("--role", required=True, choices=sorted(CANONICAL_OPS_ROLES))

    for action in ("enable", "disable"):
        command = actions.add_parser(
            action, help=f"{action.capitalize()} an existing staff account"
        )
        command.add_argument("--email", required=True)

    args = parser.parse_args()
    try:
        if args.action == "add":
            staff_id = add_staff(args.email, args.name, args.role)
            print(
                f"Added active ops staff {staff_id} "
                f"({args.email.strip().lower()}) with role {args.role}."
            )
        else:
            staff_id = set_staff_active(args.email, args.action == "enable")
            print(
                f"{args.action.capitalize()}d ops staff {staff_id} "
                f"({args.email.strip().lower()})."
            )
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
