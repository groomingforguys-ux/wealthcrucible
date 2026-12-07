"""Add close_reason, contact_consent, contact_consent_at to crm_leads

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def _cols(table_name: str) -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns(table_name)}


def upgrade() -> None:
    cols = _cols("crm_leads")
    if "close_reason" not in cols:
        op.add_column("crm_leads", sa.Column("close_reason", sa.Text(), nullable=True))
    if "contact_consent" not in cols:
        op.add_column(
            "crm_leads",
            sa.Column(
                "contact_consent",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )
    if "contact_consent_at" not in cols:
        op.add_column("crm_leads", sa.Column("contact_consent_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    cols = _cols("crm_leads")
    if "contact_consent_at" in cols:
        op.drop_column("crm_leads", "contact_consent_at")
    if "contact_consent" in cols:
        op.drop_column("crm_leads", "contact_consent")
    if "close_reason" in cols:
        op.drop_column("crm_leads", "close_reason")
