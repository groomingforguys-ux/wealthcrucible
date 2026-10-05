from src.db.session import get_engine
from sqlalchemy import text

def migrate():
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE client_accounts ADD COLUMN IF NOT EXISTS pipeline_phase VARCHAR(32) DEFAULT 'ANONYMOUS';"))
        conn.execute(text("ALTER TABLE client_accounts ADD COLUMN IF NOT EXISTS ltcg_exemption_used FLOAT DEFAULT 0.0;"))
        conn.execute(text("ALTER TABLE client_accounts ADD COLUMN IF NOT EXISTS ltcg_exemption_fy VARCHAR(9);"))
    print("MIGRATION APPLIED: client_accounts updated successfully!")

if __name__ == "__main__":
    migrate()
