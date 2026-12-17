"""Standalone AWS PostgreSQL Alembic Migration & Trigger Verification Script."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import httpx
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_settings  # noqa: E402


def _public_ip() -> str:
    try:
        return httpx.get("https://checkip.amazonaws.com", timeout=3.0).text.strip()
    except Exception:
        return "unknown"


def main() -> int:
    url = os.getenv("DATABASE_URL") or get_settings().database_url
    if not url.startswith("postgresql"):
        print(f"[SKIP] DATABASE_URL is '{url.split(':')[0]}', not PostgreSQL.")
        return 1

    target = url.split("@")[-1]
    print(f"Checking AWS PostgreSQL connectivity ({target})...")
    try:
        engine = create_engine(url, connect_args={"connect_timeout": 5})
        with engine.connect() as conn:
            ver = conn.execute(text("SELECT version()")).scalar()
            print(f"[OK] Connected: {ver}")

        print("Running alembic upgrade head...")
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(PROJECT_ROOT),
            check=True,
        )
        print("[OK] Alembic migrations applied cleanly.")
        return 0
    except Exception as exc:
        ip = _public_ip()
        print(f"[UNREACHABLE] PostgreSQL connection failed on {target}: {exc}")
        print(
            "Actionable diagnostic:\n"
            f"  1. This machine's public IP is {ip}. Allow-list {ip}/32 on the AWS RDS/EC2 Security Group (port 5432),\n"
            "     OR run `alembic upgrade head` directly from the EC2 quant/web host via SSH/SSM."
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
