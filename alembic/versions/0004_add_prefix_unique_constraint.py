"""add unique_prefix constraint

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-08
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Deduplicate existing prefixes keeping the most recently seen row
    op.execute(
        """
        DELETE FROM prefixes
        WHERE id NOT IN (
            SELECT DISTINCT ON (prefix, origin_asn) id
            FROM prefixes
            ORDER BY prefix, origin_asn, last_seen DESC
        )
        """
    )
    # Add unique constraint required by the upsert ON CONFLICT clause
    op.create_unique_constraint("unique_prefix", "prefixes", ["prefix", "origin_asn"])


def downgrade() -> None:
    op.drop_constraint("unique_prefix", "prefixes", type_="unique")
