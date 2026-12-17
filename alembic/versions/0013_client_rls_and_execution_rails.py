"""Add client_rail_accounts and execution_webhook_events tables.

Revision ID: 0013_client_rls_rails
Revises: 0012_personalized_portfolios
Create Date: 2026-12-16
"""

from alembic import op
import sqlalchemy as sa

revision = "0013_client_rls_rails"
down_revision = "0012_personalized_portfolios"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("client_rail_accounts"):
        op.create_table(
            "client_rail_accounts",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("client_id", sa.String(length=64), nullable=False),
            sa.Column("rail_type", sa.String(length=24), nullable=False),
            sa.Column("external_account_ref", sa.String(length=128), nullable=False),
            sa.Column("mandate_id", sa.String(length=128), nullable=True),
            sa.Column("mandate_status", sa.String(length=24), nullable=False, server_default="PENDING"),
            sa.Column("kyc_status", sa.String(length=24), nullable=False, server_default="VERIFIED"),
            sa.Column("token_encrypted", sa.Text(), nullable=True),
            sa.Column("token_expires_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["client_id"], ["client_profiles.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("client_id", "rail_type", name="uq_client_rail_type"),
        )

    if not insp.has_table("execution_webhook_events"):
        op.create_table(
            "execution_webhook_events",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("provider", sa.String(length=32), nullable=False),
            sa.Column("event_id", sa.String(length=128), nullable=False),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("external_order_id", sa.String(length=128), nullable=True),
            sa.Column("payload_json", sa.JSON(), nullable=False),
            sa.Column("signature_verified", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("processed_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("event_id"),
        )

    if op.get_bind().dialect.name == "postgresql":
        for tbl in (
            "client_profiles",
            "risk_assessments",
            "external_holdings_snapshots",
            "client_portfolio_constraints",
            "client_target_allocations",
            "transition_plans",
            "scheduled_transition_legs",
            "client_rail_accounts",
            "rebalance_proposals",
            "execution_orders",
        ):
            op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")

        op.execute("""
            DROP POLICY IF EXISTS p_client_profiles_owner ON client_profiles;
            CREATE POLICY p_client_profiles_owner ON client_profiles
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR external_user_id = current_setting('app.current_user_sub', true)
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR external_user_id = current_setting('app.current_user_sub', true)
                );
        """)


def downgrade() -> None:
    op.drop_table("execution_webhook_events")
    op.drop_table("client_rail_accounts")
