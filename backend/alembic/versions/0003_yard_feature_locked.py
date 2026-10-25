"""Yard features can be locked on the map: the column yard_features.locked.

Revision ID: 0003_yard_feature_locked
Revises: 0002_playfield_v2
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_yard_feature_locked"
down_revision: str | None = "0002_playfield_v2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "yard_features", sa.Column("locked", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )


def downgrade() -> None:
    op.drop_column("yard_features", "locked")
