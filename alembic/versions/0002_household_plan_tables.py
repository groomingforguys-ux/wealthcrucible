"""Household factbase and issued financial plans.

Revision ID: 0002_household_plan
Revises: 0001_ria_client
Create Date: 2026-10-04
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
from src.db.models import Base

revision: str = "0002_household_plan"
down_revision: Union[str, Sequence[str], None] = "0001_ria_client"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    op.drop_table("financial_plans")
    op.drop_table("household_factbases")
