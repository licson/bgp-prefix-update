"""add composite index on prefix_history for dedup lookups

Revision ID: 0009
Revises: 0008
Create Date: 2026-06-10
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op


revision: str = "0009"
down_revision: Union[str, None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "idx_prefix_history_lookup",
        "prefix_history",
        ["asn_id", "prefix", "origin_asn", sa.text("changed_at DESC")],
    )


def downgrade() -> None:
    op.drop_index("idx_prefix_history_lookup", table_name="prefix_history")