"""Devices remember their address and the reason of their last start: devices.ip and devices.reset_reason.

Revision ID: 0004_device_ip_reset_reason
Revises: 0003_yard_feature_locked
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_device_ip_reset_reason"
down_revision: str | None = "0003_yard_feature_locked"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("devices", sa.Column("ip", sa.String(length=45), nullable=True))
    op.add_column("devices", sa.Column("reset_reason", sa.String(length=16), nullable=True))


def downgrade() -> None:
    op.drop_column("devices", "reset_reason")
    op.drop_column("devices", "ip")
