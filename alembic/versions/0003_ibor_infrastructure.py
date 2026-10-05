"""Add IBOR infrastructure tables

Revision ID: 0003
Revises: 0002_household_plan
Create Date: 2026-10-04

New tables:
  - ibor_holdings           (materialized aggregate of client_tax_lots)
  - aa_recurring_consents   (12-month AA consent tracking)
  - reconciliation_events   (IBOR vs Demat discrepancies)
  - rebalance_deep_links    (1-tap execution lifecycle)
  - ops_staff               (internal RBAC)
  - ops_audit_log           (immutable ops trail)
"""

import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.types import JSON

from alembic import op

revision = "0003"
down_revision = "0002_household_plan"
branch_labels = None
depends_on = None

_IBOR_TABLES = (
    "ibor_holdings",
    "aa_recurring_consents",
    "reconciliation_events",
    "rebalance_deep_links",
    "ops_staff",
    "ops_audit_log",
)


def _existing_tables() -> set[str]:
    return set(inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing = _existing_tables()
    if set(_IBOR_TABLES).issubset(existing):
        return

    if "ibor_holdings" not in existing:
        op.create_table(
            "ibor_holdings",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("client_id", sa.String(64), nullable=False, index=True),
            sa.Column("ticker", sa.String(20), nullable=False),
            sa.Column("isin", sa.String(12), nullable=True),
            sa.Column("total_qty", sa.Integer, nullable=False),
            sa.Column("avg_cost_price", sa.Float, nullable=False),
            sa.Column("total_cost_basis", sa.Float, nullable=False),
            sa.Column("last_refreshed_at", sa.DateTime, nullable=False),
            sa.Column("source_lots_count", sa.Integer, nullable=False, server_default="1"),
            sa.UniqueConstraint("client_id", "ticker", name="uq_ibor_client_ticker"),
        )
        op.create_index("ix_ibor_client", "ibor_holdings", ["client_id"])

    if "aa_recurring_consents" not in existing:
        op.create_table(
            "aa_recurring_consents",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("client_id", sa.String(64), nullable=False, index=True),
            sa.Column("consent_handle_id", sa.String(64), unique=True, nullable=False),
            sa.Column("aa_provider", sa.String(32), nullable=False, server_default="SETU"),
            sa.Column("depository_scope", JSON, nullable=False),
            sa.Column("consent_granted_at", sa.DateTime, nullable=False),
            sa.Column("consent_expires_at", sa.DateTime, nullable=False),
            sa.Column("last_fetch_at", sa.DateTime, nullable=True),
            sa.Column("last_fetch_status", sa.String(20), nullable=True),
            sa.Column("fetch_count", sa.Integer, server_default="0"),
            sa.Column("is_active", sa.Boolean, server_default=sa.text("1")),
        )
        op.create_index(
            "ix_aa_consent_client_active",
            "aa_recurring_consents",
            ["client_id", "is_active"],
        )

    if "reconciliation_events" not in existing:
        op.create_table(
            "reconciliation_events",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("client_id", sa.String(64), nullable=False, index=True),
            sa.Column("ticker", sa.String(20), nullable=False),
            sa.Column("event_type", sa.String(30), nullable=False),
            sa.Column("ibor_qty", sa.Integer, nullable=False),
            sa.Column("demat_qty", sa.Integer, nullable=False),
            sa.Column("delta", sa.Integer, nullable=False),
            sa.Column("resolution", sa.String(30), nullable=True),
            sa.Column("resolved_by", sa.String(64), nullable=True),
            sa.Column("detected_at", sa.DateTime, nullable=False),
            sa.Column("resolved_at", sa.DateTime, nullable=True),
        )
        op.create_index(
            "ix_recon_client_status",
            "reconciliation_events",
            ["client_id", "resolution"],
        )

    if "rebalance_deep_links" not in existing:
        op.create_table(
            "rebalance_deep_links",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("link_id", sa.String(64), unique=True, nullable=False, index=True),
            sa.Column("client_id", sa.String(64), nullable=False, index=True),
            sa.Column("proposal_id", sa.String(80), nullable=False),
            sa.Column("gateway_provider", sa.String(20), nullable=False),
            sa.Column("gateway_transaction_id", sa.String(80), nullable=True),
            sa.Column("short_url", sa.String(128), nullable=False),
            sa.Column("basket_payload", JSON, nullable=False),
            sa.Column("state", sa.String(30), nullable=False, server_default="CREATED"),
            sa.Column("dispatched_via", sa.String(20), nullable=True),
            sa.Column("dispatched_at", sa.DateTime, nullable=True),
            sa.Column("opened_at", sa.DateTime, nullable=True),
            sa.Column("executed_at", sa.DateTime, nullable=True),
            sa.Column("expires_at", sa.DateTime, nullable=False),
            sa.Column("approved_by", sa.String(64), nullable=False),
            sa.Column("approved_at", sa.DateTime, nullable=False),
            sa.Column("batch_id", sa.String(64), nullable=True),
        )
        op.create_index(
            "ix_deeplink_client_state",
            "rebalance_deep_links",
            ["client_id", "state"],
        )
        op.create_index("ix_deeplink_batch", "rebalance_deep_links", ["batch_id"])

    if "ops_staff" not in existing:
        op.create_table(
            "ops_staff",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("staff_id", sa.String(64), unique=True, nullable=False, index=True),
            sa.Column("name", sa.String(200), nullable=False),
            sa.Column("email", sa.String(200), unique=True, nullable=False),
            sa.Column("role", sa.String(30), nullable=False),
            sa.Column("nism_xa_certified", sa.Boolean, server_default=sa.text("0")),
            sa.Column("nism_xb_certified", sa.Boolean, server_default=sa.text("0")),
            sa.Column("is_active", sa.Boolean, server_default=sa.text("1")),
            sa.Column("created_at", sa.DateTime, nullable=False),
        )

    if "ops_audit_log" not in existing:
        op.create_table(
            "ops_audit_log",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("staff_id", sa.String(64), nullable=False, index=True),
            sa.Column("action", sa.String(40), nullable=False),
            sa.Column("target_client_id", sa.String(64), nullable=True),
            sa.Column("target_batch_id", sa.String(64), nullable=True),
            sa.Column("payload", JSON, nullable=True),
            sa.Column("hash_signature", sa.String(64), nullable=False),
            sa.Column("timestamp", sa.DateTime, nullable=False),
        )
        op.create_index(
            "ix_ops_audit_staff_time",
            "ops_audit_log",
            ["staff_id", "timestamp"],
        )


def downgrade() -> None:
    existing = _existing_tables()
    for table in reversed(_IBOR_TABLES):
        if table in existing:
            op.drop_table(table)
