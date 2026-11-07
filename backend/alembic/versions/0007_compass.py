"""Compass on the led ring: devices.compass_mode (off | north | quest, default quest).

QuestStatus `cancelled`, QuestSource `test` and QuestType `go_to_place` are plain strings: no column changes.

Revision ID: 0007_compass
Revises: 0006_onboarding
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_compass"
down_revision: str | None = "0006_onboarding"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "devices", sa.Column("compass_mode", sa.String(length=8), server_default="quest", nullable=False)
    )


def downgrade() -> None:
    op.drop_column("devices", "compass_mode")
