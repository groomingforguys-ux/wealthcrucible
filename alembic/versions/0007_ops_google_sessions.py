"""Add Google OIDC nonce and revocable ops session tables.

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "ops_auth_sessions" not in tables:
        op.create_table(
            "ops_auth_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "staff_id",
                sa.String(length=64),
                sa.ForeignKey("ops_staff.staff_id"),
                nullable=False,
            ),
            sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_ops_auth_sessions_staff_id", "ops_auth_sessions", ["staff_id"])
        op.create_index("ix_ops_auth_sessions_token_hash", "ops_auth_sessions", ["token_hash"])
        op.create_index("ix_ops_auth_sessions_expires_at", "ops_auth_sessions", ["expires_at"])

    if "ops_oidc_nonces" not in tables:
        op.create_table(
            "ops_oidc_nonces",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("nonce_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("consumed_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_ops_oidc_nonces_nonce_hash", "ops_oidc_nonces", ["nonce_hash"])
        op.create_index("ix_ops_oidc_nonces_expires_at", "ops_oidc_nonces", ["expires_at"])


def downgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "ops_oidc_nonces" in tables:
        op.drop_table("ops_oidc_nonces")
    if "ops_auth_sessions" in tables:
        op.drop_table("ops_auth_sessions")
