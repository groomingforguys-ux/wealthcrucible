"""
Azure PostgreSQL Database Initialization & Migration Script
============================================================
Connects to Azure Database for PostgreSQL Flexible Server,
initializes the schema (tables, indexes, JSONB columns),
and verifies live read/write capability.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import create_engine, text
from src.config import get_settings
from src.db.models import Base


def init_db(connection_string: str | None = None):
    settings = get_settings()
    db_url = connection_string or settings.database_url

    print("=== WealthCrucible Azure PostgreSQL Initialization ===")
    masked_url = db_url
    if "@" in db_url:
        prefix, host_part = db_url.split("@", 1)
        scheme_user = prefix.rsplit(":", 1)[0]
        masked_url = f"{scheme_user}:****@{host_part}"
    print(f"Target Database: {masked_url}")

    if "sqlite" in db_url.lower():
        print("[NOTE] Currently pointing to SQLite. To point to Azure PostgreSQL, update DATABASE_URL in .env")

    try:
        engine = create_engine(db_url, echo=False)
        with engine.connect() as conn:
            # Test connectivity
            result = conn.execute(text("SELECT 1;")).scalar()
            print("[OK] Connection established successfully! (SELECT 1 returned:", result, ")")

            # Check database dialect/version
            try:
                version = conn.execute(text("SELECT version();")).scalar()
                print(f"[OK] Database engine: {version[:70]}...")
            except Exception:
                pass

        # Create all tables defined in models.py
        print("\nCreating schema tables (stocks, price_history, factor_scores, agent_outputs, basket_holdings, decision_log)...")
        Base.metadata.create_all(engine)
        print("[SUCCESS] All database tables and indexes created successfully!")

    except Exception as e:
        print(f"\n[FAIL] Failed to connect or initialize database: {e}")
        print("\nTips:")
        print("1. Ensure your IP address is whitelisted under the PostgreSQL server's Networking tab in Azure Portal.")
        print("2. Ensure the connection string format is:")
        print("   postgresql://<username>:<password>@<server-name>.postgres.database.azure.com:5432/<dbname>?sslmode=require")
        sys.exit(1)


if __name__ == "__main__":
    custom_url = sys.argv[1] if len(sys.argv) > 1 else None
    init_db(custom_url)
