"""Add custom_blueprint_snapshots, payment_orders, client_subscriptions, billing_invoices

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def _tables() -> set[str]:
    return set(inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing = _tables()
    if "custom_blueprint_snapshots" not in existing:
        op.create_table(
            "custom_blueprint_snapshots",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("blueprint_id", sa.String(64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(64), nullable=True),
            sa.Column("plan_type", sa.String(32), nullable=False),
            sa.Column("capital_inr", sa.Float(), nullable=False),
            sa.Column("suitability_json", sa.JSON(), nullable=False),
            sa.Column("policy_json", sa.JSON(), nullable=False),
            sa.Column("sector_breakdown_json", sa.JSON(), nullable=False),
            sa.Column("redacted_backtest_json", sa.JSON(), nullable=True),
            sa.Column("full_target_weights_json", sa.JSON(), nullable=False),
            sa.Column("full_proposal_json", sa.JSON(), nullable=False),
            sa.Column("is_unlocked", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("expires_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
    if "payment_orders" not in existing:
        op.create_table(
            "payment_orders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("order_id", sa.String(64), nullable=False, unique=True),
            sa.Column("gateway_provider", sa.String(32), nullable=False),
            sa.Column("gateway_order_id", sa.String(128), nullable=False, unique=True),
            sa.Column("gateway_payment_id", sa.String(128), nullable=True, unique=True),
            sa.Column("gateway_signature", sa.String(256), nullable=True),
            sa.Column("client_id", sa.String(64), nullable=False),
            sa.Column("blueprint_id", sa.String(64), nullable=True),
            sa.Column("plan_type", sa.String(32), nullable=False),
            sa.Column("billing_cycle", sa.String(16), nullable=False),
            sa.Column("capital_band_inr", sa.Float(), nullable=False),
            sa.Column("base_amount_inr", sa.Float(), nullable=False),
            sa.Column("gst_amount_inr", sa.Float(), nullable=False),
            sa.Column("total_amount_inr", sa.Float(), nullable=False),
            sa.Column("currency", sa.String(8), nullable=False, server_default="INR"),
            sa.Column("status", sa.String(24), nullable=False, server_default="CREATED"),
            sa.Column("idempotency_key", sa.String(128), nullable=False, unique=True),
            sa.Column("gateway_metadata", sa.JSON(), nullable=True),
            sa.Column("webhook_verified_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
    if "client_subscriptions" not in existing:
        op.create_table(
            "client_subscriptions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("subscription_id", sa.String(64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(64), nullable=False),
            sa.Column("gateway_subscription_id", sa.String(128), nullable=True, unique=True),
            sa.Column("plan_type", sa.String(32), nullable=False),
            sa.Column("billing_cycle", sa.String(16), nullable=False),
            sa.Column("active_blueprint_id", sa.String(64), nullable=True),
            sa.Column("status", sa.String(24), nullable=False, server_default="ACTIVE"),
            sa.Column("current_period_start", sa.DateTime(), nullable=False),
            sa.Column("current_period_end", sa.DateTime(), nullable=False),
            sa.Column("auto_renew", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
    if "billing_invoices" not in existing:
        op.create_table(
            "billing_invoices",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("invoice_number", sa.String(64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(64), nullable=False),
            sa.Column("payment_order_id", sa.String(64), nullable=False, unique=True),
            sa.Column("sac_code", sa.String(16), nullable=False, server_default="998319"),
            sa.Column("base_inr", sa.Float(), nullable=False),
            sa.Column("cgst_inr", sa.Float(), nullable=False),
            sa.Column("sgst_inr", sa.Float(), nullable=False),
            sa.Column("igst_inr", sa.Float(), nullable=False, server_default="0"),
            sa.Column("total_inr", sa.Float(), nullable=False),
            sa.Column("sebi_cap_ytd_inr", sa.Float(), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    existing = _tables()
    for name in (
        "billing_invoices",
        "client_subscriptions",
        "payment_orders",
        "custom_blueprint_snapshots",
    ):
        if name in existing:
            op.drop_table(name)
