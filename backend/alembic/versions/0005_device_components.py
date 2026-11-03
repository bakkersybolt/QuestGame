"""Devices remember the state of their parts (sensors, led ring, speaker, ...): devices.components.

Revision ID: 0005_device_components
Revises: 0004_device_ip_reset_reason
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_device_components"
down_revision: str | None = "0004_device_ip_reset_reason"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("devices", sa.Column("components", sa.JSON(), nullable=True))
    op.add_column("devices", sa.Column("components_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("devices", "components_at")
    op.drop_column("devices", "components")
