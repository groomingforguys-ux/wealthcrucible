"""RIA client suitability, lots, proposals, audit.

Revision ID: 0001_ria_client
Revises:
Create Date: 2026-10-02
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
from src.db.models import Base

revision: str = "0001_ria_client"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    op.drop_table("client_audit_log")
    op.drop_table("advisory_proposals")
    op.drop_table("client_tax_lots")
    op.drop_table("suitability_assessments")
    op.drop_table("client_accounts")
