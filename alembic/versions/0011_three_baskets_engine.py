"""Unified 3-Basket Engine schema migration.

Revision ID: 0011_three_baskets_engine
Revises: 0010_broker_oauth_sessions
Create Date: 2026-12-16
"""

from alembic import op
import sqlalchemy as sa

revision = "0011_three_baskets_engine"
down_revision = "0010_broker_oauth_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("instruments"):
        op.create_table(
            "instruments",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("isin", sa.String(length=16), nullable=False),
            sa.Column("symbol", sa.String(length=32), nullable=False),
            sa.Column("amfi_code", sa.Integer(), nullable=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("asset_class", sa.String(length=16), nullable=False),
            sa.Column("execution_rail", sa.String(length=24), nullable=False),
            sa.Column("plan_type", sa.String(length=16), nullable=False),
            sa.Column("metadata", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("isin"),
        )
        op.create_index("ix_instruments_symbol", "instruments", ["symbol"])

    if not insp.has_table("baskets"):
        op.create_table(
            "baskets",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("slug", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("category", sa.String(length=24), nullable=False),
            sa.Column("execution_rail", sa.String(length=24), nullable=False),
            sa.Column("regulatory_mode", sa.String(length=24), nullable=False),
            sa.Column("rebalance_drift_bps", sa.Integer(), nullable=False, server_default="500"),
            sa.Column("rebalance_cadence", sa.String(length=24), nullable=False),
            sa.Column("risk_profile", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
            sa.Column("preset_weights", sa.JSON(), nullable=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("slug"),
        )

    if not insp.has_table("basket_versions"):
        op.create_table(
            "basket_versions",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("basket_id", sa.String(length=64), nullable=False),
            sa.Column("version_number", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
            sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("effective_from", sa.Date(), nullable=False),
            sa.Column("published_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["basket_id"], ["baskets.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("basket_id", "version_number", name="uq_basket_version_number"),
        )

    if not insp.has_table("basket_constituents"):
        op.create_table(
            "basket_constituents",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("version_id", sa.String(length=64), nullable=False),
            sa.Column("instrument_id", sa.String(length=64), nullable=False),
            sa.Column("sleeve", sa.String(length=64), nullable=False),
            sa.Column("target_weight_bps", sa.Integer(), nullable=False),
            sa.Column("min_weight_bps", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("max_weight_bps", sa.Integer(), nullable=False, server_default="10000"),
            sa.ForeignKeyConstraint(["instrument_id"], ["instruments.id"]),
            sa.ForeignKeyConstraint(["version_id"], ["basket_versions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("version_id", "instrument_id", name="uq_version_instrument"),
        )

    if not insp.has_table("market_prices_daily"):
        op.create_table(
            "market_prices_daily",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("instrument_id", sa.String(length=64), nullable=False),
            sa.Column("trade_date", sa.Date(), nullable=False),
            sa.Column("raw_close", sa.Float(), nullable=False),
            sa.Column("distribution_cash", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("split_ratio", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("adjusted_tri_price", sa.Float(), nullable=False),
            sa.Column("source", sa.String(length=32), nullable=False, server_default="SEED"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["instrument_id"], ["instruments.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("instrument_id", "trade_date", name="uq_market_price_inst_date"),
        )

    if not insp.has_table("client_portfolios"):
        op.create_table(
            "client_portfolios",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("client_id", sa.String(length=64), nullable=False),
            sa.Column("basket_id", sa.String(length=64), nullable=False),
            sa.Column("regulatory_mode", sa.String(length=24), nullable=False),
            sa.Column("basket_regulatory_mode", sa.String(length=24), nullable=False),
            sa.Column("risk_preset", sa.String(length=24), nullable=False, server_default="BALANCED"),
            sa.Column("cash_balance_inr", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["basket_id"], ["baskets.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.CheckConstraint(
                "(regulatory_mode = 'DISTRIBUTOR' AND basket_regulatory_mode = 'MFD_REGULAR') OR "
                "(regulatory_mode = 'ADVISORY' AND basket_regulatory_mode IN ('RIA_DIRECT', 'RA_MODEL'))",
                name="chk_client_sebi_isolation",
            ),
        )

    if not insp.has_table("client_tax_lots"):
        op.create_table(
            "client_tax_lots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("portfolio_id", sa.String(length=64), nullable=False),
            sa.Column("instrument_id", sa.String(length=64), nullable=False),
            sa.Column("folio_number", sa.String(length=64), nullable=True),
            sa.Column("purchase_date", sa.Date(), nullable=False),
            sa.Column("units", sa.Float(), nullable=False),
            sa.Column("cost_basis_per_unit", sa.Float(), nullable=False),
            sa.Column("remaining_units", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["instrument_id"], ["instruments.id"]),
            sa.ForeignKeyConstraint(["portfolio_id"], ["client_portfolios.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if not insp.has_table("rebalance_proposals"):
        op.create_table(
            "rebalance_proposals",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("portfolio_id", sa.String(length=64), nullable=False),
            sa.Column("basket_version_id", sa.String(length=64), nullable=False),
            sa.Column("current_weights", sa.JSON(), nullable=False),
            sa.Column("target_weights", sa.JSON(), nullable=False),
            sa.Column("estimated_exit_load", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("estimated_tax_impact", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("proposed_legs", sa.JSON(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="PENDING_APPROVAL"),
            sa.Column("approved_at", sa.DateTime(), nullable=True),
            sa.Column("approval_meta", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["basket_version_id"], ["basket_versions.id"]),
            sa.ForeignKeyConstraint(["portfolio_id"], ["client_portfolios.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if not insp.has_table("execution_orders"):
        op.create_table(
            "execution_orders",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("proposal_id", sa.String(length=64), nullable=False),
            sa.Column("idempotency_key", sa.String(length=128), nullable=False),
            sa.Column("instrument_id", sa.String(length=64), nullable=False),
            sa.Column("side", sa.String(length=16), nullable=False),
            sa.Column("quantity_or_amount", sa.Float(), nullable=False),
            sa.Column("limit_price", sa.Float(), nullable=True),
            sa.Column("execution_rail", sa.String(length=24), nullable=False),
            sa.Column("sequence_order", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="PENDING"),
            sa.Column("external_order_id", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["instrument_id"], ["instruments.id"]),
            sa.ForeignKeyConstraint(["proposal_id"], ["rebalance_proposals.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("idempotency_key"),
        )


def downgrade() -> None:
    op.drop_table("execution_orders")
    op.drop_table("rebalance_proposals")
    op.drop_table("client_tax_lots")
    op.drop_table("client_portfolios")
    op.drop_table("market_prices_daily")
    op.drop_table("basket_constituents")
    op.drop_table("basket_versions")
    op.drop_table("baskets")
    op.drop_index("ix_instruments_symbol", table_name="instruments")
    op.drop_table("instruments")
