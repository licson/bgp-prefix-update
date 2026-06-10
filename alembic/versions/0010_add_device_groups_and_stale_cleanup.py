"""add device groups, deploy targets, and prefix list scans

Revision ID: 0010
Revises: 0009
Create Date: 2026-06-10
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0010"
down_revision: Union[str, None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "device_groups",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "router_group_members",
        sa.Column("router_id", sa.Integer(), nullable=False),
        sa.Column("group_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["router_id"], ["routers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["group_id"], ["device_groups.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("router_id", "group_id"),
    )

    op.create_table(
        "asn_deploy_targets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("asn_id", sa.Integer(), nullable=False),
        sa.Column("target_type", sa.String(20), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["asn_id"], ["asns.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("asn_id", "target_type", "target_id"),
    )

    op.create_table(
        "router_prefix_list_scans",
        sa.Column("router_id", sa.Integer(), nullable=False),
        sa.Column("managed_count", sa.Integer(), nullable=False),
        sa.Column("stale_count", sa.Integer(), nullable=False),
        sa.Column("stale_names", sa.JSON(), nullable=False),
        sa.Column("scanned_at", sa.DateTime(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["router_id"], ["routers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("router_id"),
    )

    op.create_index(
        "idx_asn_deploy_targets_type_id",
        "asn_deploy_targets",
        ["target_type", "target_id"],
    )
    op.create_index(
        "idx_asn_deploy_targets_asn_id",
        "asn_deploy_targets",
        ["asn_id"],
    )
    op.create_index(
        "idx_router_group_members_group",
        "router_group_members",
        ["group_id"],
    )


def downgrade() -> None:
    op.drop_table("router_prefix_list_scans")
    op.drop_table("asn_deploy_targets")
    op.drop_table("router_group_members")
    op.drop_table("device_groups")