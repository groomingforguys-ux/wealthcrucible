"""Multi-bank accounts, OTP portfolio pull sessions, and proactive client notifications.

Revision ID: 0015_onboarding_banks_alerts
Revises: 0014_sebi_compliance_vault
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0015_onboarding_banks_alerts"
down_revision = "0014_sebi_compliance_vault"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("client_bank_accounts"):
        op.create_table(
            "client_bank_accounts",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("client_id", sa.String(length=64), sa.ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False),
            sa.Column("account_holder_name", sa.String(length=255), nullable=False),
            sa.Column("account_number_last4", sa.String(length=8), nullable=False),
            sa.Column("account_number_encrypted", sa.Text(), nullable=False),
            sa.Column("ifsc", sa.String(length=16), nullable=False),
            sa.Column("bank_name", sa.String(length=128), nullable=False),
            sa.Column("is_primary", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("penny_drop_verified", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("mandate_ref", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_client_bank_accounts_client_id", "client_bank_accounts", ["client_id"])

    if not insp.has_table("client_notifications"):
        op.create_table(
            "client_notifications",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("client_id", sa.String(length=64), sa.ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False),
            sa.Column("channel", sa.String(length=24), nullable=False),
            sa.Column("event_type", sa.String(length=48), nullable=False),
            sa.Column("notification_date", sa.Date(), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("payload_json", sa.JSON(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="PENDING"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("sent_at", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("client_id", "event_type", "notification_date", name="uq_client_notif_daily"),
        )
        op.create_index("ix_client_notifications_client_id", "client_notifications", ["client_id"])

    if not insp.has_table("otp_pull_sessions"):
        op.create_table(
            "otp_pull_sessions",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("provider", sa.String(length=24), nullable=False),
            sa.Column("mobile_hash", sa.String(length=128), nullable=False),
            sa.Column("pan_hash", sa.String(length=128), nullable=False),
            sa.Column("external_req_id", sa.String(length=128), nullable=True),
            sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="OTP_SENT"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_otp_pull_sessions_expires_at", "otp_pull_sessions", ["expires_at"])

    if op.get_bind().dialect.name == "postgresql":
        for tbl in ("client_bank_accounts", "client_notifications"):
            op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")

        op.execute("""
            DROP POLICY IF EXISTS p_client_bank_accounts_owner ON client_bank_accounts;
            CREATE POLICY p_client_bank_accounts_owner ON client_bank_accounts
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                );

            DROP POLICY IF EXISTS p_client_notifications_owner ON client_notifications;
            CREATE POLICY p_client_notifications_owner ON client_notifications
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                );
        """)


def downgrade() -> None:
    insp = sa.inspect(op.get_bind())
    for tbl in ("otp_pull_sessions", "client_notifications", "client_bank_accounts"):
        if insp.has_table(tbl):
            op.drop_table(tbl)
