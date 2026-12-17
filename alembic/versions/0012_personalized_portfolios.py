"""Personalized Portfolio Pipeline schema migration.

Revision ID: 0012_personalized_portfolios
Revises: 0011_three_baskets_engine
Create Date: 2026-12-16
"""

from alembic import op
import sqlalchemy as sa

revision = "0012_personalized_portfolios"
down_revision = "0011_three_baskets_engine"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "client_profiles",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("external_user_id", sa.String(length=128), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("pan_hash", sa.String(length=128), nullable=False),
        sa.Column("regulatory_mode", sa.String(length=24), nullable=False),
        sa.Column("kyc_verified", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("mitc_accepted_at", sa.DateTime(), nullable=True),
        sa.Column("agreement_signed_at", sa.DateTime(), nullable=True),
        sa.Column("cefcom_mandate_ref", sa.String(length=128), nullable=True),
        sa.Column("household_context", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_user_id"),
        sa.CheckConstraint(
            "regulatory_mode = 'ADVISORY' OR cefcom_mandate_ref IS NULL",
            name="chk_client_profile_cefcom_advisory",
        ),
    )

    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("answers_json", sa.JSON(), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("risk_tier", sa.String(length=24), nullable=False),
        sa.Column("goal_horizon_years", sa.Integer(), nullable=False),
        sa.Column("ips_json", sa.JSON(), nullable=False),
        sa.Column("assessed_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["client_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "external_holdings_snapshots",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=24), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("lots_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["client_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "client_portfolio_constraints",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("basket_id", sa.String(length=64), nullable=False),
        sa.Column("capital_inr", sa.Float(), nullable=False),
        sa.Column("monthly_sip_inr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("excluded_isins", sa.JSON(), nullable=False),
        sa.Column("excluded_sectors", sa.JSON(), nullable=False),
        sa.Column("do_not_sell_isins", sa.JSON(), nullable=False),
        sa.Column("max_single_weight_bps", sa.Integer(), nullable=False, server_default="1200"),
        sa.Column("annual_ltcg_tax_budget_inr", sa.Float(), nullable=False, server_default="125000.0"),
        sa.Column("custom_sleeve_bounds", sa.JSON(), nullable=False),
        sa.Column("glide_path_target_date", sa.Date(), nullable=True),
        sa.Column("allow_suitability_override", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("override_acknowledgement", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["basket_id"], ["baskets.id"]),
        sa.ForeignKeyConstraint(["client_id"], ["client_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "client_target_allocations",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("basket_version_id", sa.String(length=64), nullable=False),
        sa.Column("target_weights_json", sa.JSON(), nullable=False),
        sa.Column("tracking_error_bps", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("suitability_status", sa.String(length=24), nullable=False),
        sa.Column("solver_notes", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["basket_version_id"], ["basket_versions.id"]),
        sa.ForeignKeyConstraint(["client_id"], ["client_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "transition_plans",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("target_allocation_id", sa.String(length=64), nullable=False),
        sa.Column("estimated_exit_load_inr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("estimated_stcg_inr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("estimated_ltcg_inr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("tax_saved_vs_immediate_inr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["client_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_allocation_id"], ["client_target_allocations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "scheduled_transition_legs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("plan_id", sa.String(length=64), nullable=False),
        sa.Column("isin", sa.String(length=16), nullable=False),
        sa.Column("action", sa.String(length=24), nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("units_or_amount", sa.Float(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("estimated_gain_inr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="PENDING"),
        sa.ForeignKeyConstraint(["plan_id"], ["transition_plans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("scheduled_transition_legs")
    op.drop_table("transition_plans")
    op.drop_table("client_target_allocations")
    op.drop_table("client_portfolio_constraints")
    op.drop_table("external_holdings_snapshots")
    op.drop_table("risk_assessments")
    op.drop_table("client_profiles")
