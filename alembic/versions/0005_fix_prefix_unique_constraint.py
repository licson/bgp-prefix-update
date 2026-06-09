"""fix prefix unique constraint to include asn_id

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-09
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DELETE FROM prefixes
        WHERE id NOT IN (
            SELECT DISTINCT ON (asn_id, prefix, origin_asn) id
            FROM prefixes
            ORDER BY asn_id, prefix, origin_asn, last_seen DESC
        )
        """
    )
    op.drop_constraint("unique_prefix", "prefixes", type_="unique")
    op.create_unique_constraint("unique_prefix", "prefixes", ["asn_id", "prefix", "origin_asn"])


def downgrade() -> None:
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
    op.drop_constraint("unique_prefix", "prefixes", type_="unique")
    op.create_unique_constraint("unique_prefix", "prefixes", ["prefix", "origin_asn"])