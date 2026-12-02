"""Add auditable CRM invitation history.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "crm_leads" in tables:
        lead_columns = {column["name"] for column in inspector.get_columns("crm_leads")}
        if "contact_consent" not in lead_columns:
            op.add_column(
                "crm_leads",
                sa.Column(
                    "contact_consent",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )
        if "contact_consent_at" not in lead_columns:
            op.add_column(
                "crm_leads",
                sa.Column("contact_consent_at", sa.DateTime(), nullable=True),
            )
        if "close_reason" not in lead_columns:
            op.add_column("crm_leads", sa.Column("close_reason", sa.Text(), nullable=True))

    if "crm_invitations" not in tables:
        op.create_table(
            "crm_invitations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("invitation_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("lead_id", sa.String(length=64), nullable=False),
            sa.Column("channel", sa.String(length=24), nullable=False, server_default="EMAIL"),
            sa.Column("recipient", sa.String(length=200), nullable=False),
            sa.Column("message", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("sent_at", sa.DateTime(), nullable=True),
            sa.Column("responded_at", sa.DateTime(), nullable=True),
            sa.Column("response_notes", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
        )
        op.create_index(
            "ix_crm_invitations_invitation_id", "crm_invitations", ["invitation_id"]
        )
        op.create_index("ix_crm_invitations_lead_id", "crm_invitations", ["lead_id"])
        op.create_index(
            "ix_crm_invitation_lead_status", "crm_invitations", ["lead_id", "status"]
        )
        op.create_index(
            "ix_crm_invitation_status_created", "crm_invitations", ["status", "created_at"]
        )


def downgrade() -> None:
    if "crm_invitations" in inspect(op.get_bind()).get_table_names():
        op.drop_table("crm_invitations")
    lead_columns = {column["name"] for column in inspect(op.get_bind()).get_columns("crm_leads")}
    if "contact_consent_at" in lead_columns:
        op.drop_column("crm_leads", "contact_consent_at")
    if "contact_consent" in lead_columns:
        op.drop_column("crm_leads", "contact_consent")
    if "close_reason" in lead_columns:
        op.drop_column("crm_leads", "close_reason")
