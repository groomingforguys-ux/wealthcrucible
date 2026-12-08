"""Add client_broker_sessions table for encrypted OAuth broker credentials.

Revision ID: 0010_broker_oauth_sessions
Revises: 0009_billing_and_blueprints
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa

revision = "0010_broker_oauth_sessions"
down_revision = "0009_billing_and_blueprints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "client_broker_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("broker", sa.String(length=32), nullable=False),
        sa.Column("broker_account_id", sa.String(length=128), nullable=False),
        sa.Column("access_token_enc", sa.Text(), nullable=False),
        sa.Column("iv_hex", sa.String(length=32), nullable=False),
        sa.Column("auth_tag_hex", sa.String(length=64), nullable=False),
        sa.Column("refresh_token_enc", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_client_broker_sessions_client_id", "client_broker_sessions", ["client_id"])
    op.create_index("ix_client_broker_active", "client_broker_sessions", ["client_id", "broker", "status"])


def downgrade() -> None:
    op.drop_index("ix_client_broker_active", table_name="client_broker_sessions")
    op.drop_index("ix_client_broker_sessions_client_id", table_name="client_broker_sessions")
    op.drop_table("client_broker_sessions")
