"""
Initialize AWS RDS PostgreSQL Schema (sikka-wealth-db)
======================================================
Runs SQLAlchemy Base.metadata.create_all() and Alembic upgrade head
against the configured AWS RDS DATABASE_URL.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text

from src.config import get_settings
from src.db.models import Base
from src.db.session import get_engine


def main() -> None:
    settings = get_settings()
    engine = get_engine()
    print(f"Target AWS RDS region: {settings.aws_region}")
    print(f"Connecting to: {settings.database_url.split('@')[-1]}")
    with engine.connect() as conn:
        db_name, ver = conn.execute(text("SELECT current_database(), version()")).fetchone()
        print(f"Connected: {db_name} ({ver.splitlines()[0]})")
    Base.metadata.create_all(bind=engine)
    print("Schema verified/created successfully.")


if __name__ == "__main__":
    main()
