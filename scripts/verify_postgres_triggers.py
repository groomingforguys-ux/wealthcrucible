"""Standalone AWS PostgreSQL Alembic Migration, Trigger & RLS Verification Script."""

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


def _verify_triggers_and_rls(engine) -> list[str]:
    """Verify PostgreSQL triggers and RLS policies in pg_trigger/pg_class metadata."""
    results: list[str] = []
    with engine.connect() as conn:
        triggers = {
            row[0]
            for row in conn.execute(
                text("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal")
            ).fetchall()
        }
        expected_triggers = [
            "trg_validate_published_basket_weights",
            "trg_prevent_published_version_mutation",
            "trg_enforce_client_regulatory_mode",
            "trg_advisory_audit_ledger_immutable",
        ]
        for trg in expected_triggers:
            if trg in triggers:
                results.append(f"[PASS] Trigger present: {trg}")
            elif trg == "trg_advisory_audit_ledger_immutable":
                raise RuntimeError(f"Required WORM audit trigger missing: {trg}")
            else:
                results.append(f"[WARN] Trigger missing (optional/table-specific): {trg}")

        expected_rls_tables = {
            "client_profiles",
            "risk_assessments",
            "client_rail_accounts",
            "execution_orders",
            "households",
            "household_members",
            "advisory_subscriptions",
            "fee_invoices",
            "client_onboarding_gates",
            "client_bank_accounts",
            "client_notifications",
        }
        table_list_sql = ", ".join(f"'{t}'" for t in sorted(expected_rls_tables))
        rls_rows = conn.execute(
            text(
                "SELECT c.relname, c.relrowsecurity "
                "FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind = 'r' "
                f"AND c.relname IN ({table_list_sql})"
            )
        ).fetchall()
        found_tables = {tbl for tbl, _ in rls_rows}
        missing = sorted(expected_rls_tables - found_tables)
        if missing:
            raise RuntimeError(f"Expected RLS tables missing from public schema: {missing}")

        for tbl, enabled in rls_rows:
            if not enabled:
                raise RuntimeError(f"RLS is NOT enabled on {tbl}!")
            results.append(f"[PASS] RLS enabled: {tbl}")

        policy_tables = {
            row[0]
            for row in conn.execute(
                text("SELECT DISTINCT tablename FROM pg_policies WHERE schemaname = 'public'")
            ).fetchall()
        }
        rls_tables_requiring_policy = {
            "client_profiles",
            "households",
            "household_members",
            "advisory_subscriptions",
            "fee_invoices",
            "client_onboarding_gates",
            "client_bank_accounts",
            "client_notifications",
        }
        missing_policies = sorted(rls_tables_requiring_policy - policy_tables)
        if missing_policies:
            raise RuntimeError(f"RLS enabled without CREATE POLICY on: {missing_policies}")
        results.append(f"[PASS] RLS policies verified on {len(rls_tables_requiring_policy)} tables.")

    return results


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
    except Exception as exc:
        ip = _public_ip()
        print(f"[UNREACHABLE] PostgreSQL connection/migration failed on {target}: {exc}")
        print(
            "Actionable diagnostic:\n"
            f"  1. This machine's public IP is {ip}. Allow-list {ip}/32 on the AWS RDS/EC2 Security Group (port 5432),\n"
            "     OR run `alembic upgrade head` directly from the EC2 quant/web host via SSH/SSM."
        )
        return 2

    try:
        for line in _verify_triggers_and_rls(engine):
            print(line)
        return 0
    except Exception as exc:
        print(f"[FAIL] Trigger/RLS verification failed: {exc}")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
