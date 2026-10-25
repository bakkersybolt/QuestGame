"""Play field v2 (sprint 2): circle, base and OSM layer on play_areas; user_edited and dismissed on
places; the table yard_features.

Revision ID: 0002_playfield_v2
Revises: 0001_baseline
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_playfield_v2"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("play_areas", sa.Column("address", sa.String(length=200), nullable=True))
    op.add_column("play_areas", sa.Column("base_lat", sa.Float(), nullable=True))
    op.add_column("play_areas", sa.Column("base_lon", sa.Float(), nullable=True))
    op.add_column("play_areas", sa.Column("radius_m", sa.Float(), server_default="50", nullable=False))
    op.add_column(
        "play_areas", sa.Column("warning_margin_m", sa.Float(), server_default="10", nullable=False)
    )
    op.add_column("play_areas", sa.Column("map_layers", sa.JSON(none_as_null=True), nullable=True))
    op.add_column("play_areas", sa.Column("osm_fetched_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "places", sa.Column("user_edited", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )
    op.add_column(
        "places", sa.Column("dismissed", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )
    op.create_table(
        "yard_features",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("play_area_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("geometry", sa.JSON(), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=True),
        sa.Column("crown_radius_m", sa.Float(), nullable=True),
        sa.Column("needs_check", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("source", sa.String(length=8), server_default="user", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["play_area_id"], ["play_areas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_yard_features_play_area_id"), "yard_features", ["play_area_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_yard_features_play_area_id"), table_name="yard_features")
    op.drop_table("yard_features")
    for column in ("dismissed", "user_edited"):
        op.drop_column("places", column)
    for column in (
        "osm_fetched_at",
        "map_layers",
        "warning_margin_m",
        "radius_m",
        "base_lon",
        "base_lat",
        "address",
    ):
        op.drop_column("play_areas", column)
