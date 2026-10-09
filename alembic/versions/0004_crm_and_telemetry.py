"""Add CRM leads and User activity telemetry tables

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-06

New tables:
  - crm_leads              (sales pipeline, waitlist, discovery logs)
  - user_activity_events   (real-time postgresql user telemetry)
"""

import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.types import JSON

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def _existing_tables() -> set[str]:
    return set(inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing = _existing_tables()

    if "crm_leads" not in existing:
        op.create_table(
            "crm_leads",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("lead_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("full_name", sa.String(length=200), nullable=False),
            sa.Column("email", sa.String(length=200), nullable=False),
            sa.Column("phone", sa.String(length=20), nullable=True),
            sa.Column("city", sa.String(length=100), nullable=True),
            sa.Column("portfolio_size_inr", sa.Float(), nullable=True),
            sa.Column("current_broker", sa.String(length=50), nullable=True),
            sa.Column("esop_company", sa.String(length=100), nullable=True),
            sa.Column("risk_preference", sa.String(length=30), nullable=True),
            sa.Column("pipeline_stage", sa.String(length=40), nullable=False, server_default="WAITLIST"),
            sa.Column("lead_score", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("assigned_to", sa.String(length=64), nullable=True, server_default="Aryan"),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("call_logs", JSON(), nullable=True),
            sa.Column("source", sa.String(length=40), nullable=False, server_default="WAITLIST_WEB"),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("last_contacted_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_crm_leads_email", "crm_leads", ["email"])
        op.create_index("ix_crm_leads_stage", "crm_leads", ["pipeline_stage"])
        op.create_index("ix_crm_stage_score", "crm_leads", ["pipeline_stage", "lead_score"])

    if "user_activity_events" not in existing:
        op.create_table(
            "user_activity_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("lead_or_client_id", sa.String(length=64), nullable=True),
            sa.Column("event_type", sa.String(length=60), nullable=False),
            sa.Column("page_path", sa.String(length=255), nullable=False),
            sa.Column("metadata_payload", JSON(), nullable=True),
            sa.Column("ip_address", sa.String(length=45), nullable=True),
            sa.Column("geo_city", sa.String(length=100), nullable=True),
            sa.Column("user_agent", sa.String(length=300), nullable=True),
            sa.Column("timestamp", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_user_act_event_time", "user_activity_events", ["event_type", "timestamp"])
        op.create_index("ix_user_act_session_time", "user_activity_events", ["session_id", "timestamp"])


def downgrade() -> None:
    existing = _existing_tables()
    if "user_activity_events" in existing:
        op.drop_table("user_activity_events")
    if "crm_leads" in existing:
        op.drop_table("crm_leads")
