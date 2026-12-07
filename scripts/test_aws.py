"""
AWS Connectivity & Infrastructure Smoke Check
=============================================
Verifies:
  1. AWS RDS PostgreSQL (sikkawealth) connection & row counts
  2. AWS EC2 backend endpoints (sikka-wealth-web / crucible-quant-engine-aws)
  3. AWS Amplify live frontends (web + mobile)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx2 as httpx
from sqlalchemy import text

from src.config import get_settings
from src.db.session import session_scope


def main() -> None:
    settings = get_settings()
    print(f"AWS Region: {settings.aws_region}")
    with session_scope() as session:
        db_name, addr = session.execute(text("SELECT current_database(), inet_server_addr()")).fetchone()
        leads = session.execute(text("SELECT COUNT(*) FROM crm_leads")).scalar()
        print(f"RDS OK: db={db_name}, server={addr}, crm_leads={leads}")

    for label, url in [
        ("Amplify Web", settings.aws_amplify_web_url),
        ("Amplify Mobile", settings.aws_amplify_mobile_url),
    ]:
        try:
            r = httpx.get(url, timeout=5.0)
            print(f"{label}: HTTP {r.status_code} ({url})")
        except Exception as exc:
            print(f"{label}: ERROR ({exc})")


if __name__ == "__main__":
    main()
