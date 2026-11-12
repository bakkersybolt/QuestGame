"""The continuous log and the outings (sprint 6): log_sessions, log_chunks, outings, outing_results.

No changes to existing tables: OutingStatus is a plain string.

Revision ID: 0008_outings
Revises: 0007_compass
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_outings"
down_revision: str | None = "0007_compass"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "log_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_pk", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.String(length=36), nullable=False),
        sa.Column("boot_epoch", sa.BigInteger(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_line_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(["device_pk"], ["devices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_pk", "session_id", name="uq_log_sessions_device_session"),
    )
    op.create_index(op.f("ix_log_sessions_device_pk"), "log_sessions", ["device_pk"], unique=False)
    op.create_table(
        "log_chunks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("log_session_id", sa.Integer(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("start_ms", sa.BigInteger(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["log_session_id"], ["log_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("log_session_id", "seq", name="uq_log_chunks_session_seq"),
    )
    op.create_index(op.f("ix_log_chunks_log_session_id"), "log_chunks", ["log_session_id"], unique=False)
    op.create_index(op.f("ix_log_chunks_received_at"), "log_chunks", ["received_at"], unique=False)
    op.create_table(
        "outings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_pk", sa.Integer(), nullable=False),
        sa.Column("log_session_id", sa.Integer(), nullable=True),
        sa.Column("quest_id", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=16), server_default="receiving", nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["device_pk"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["log_session_id"], ["log_sessions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["quest_id"], ["quests.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_outings_device_started", "outings", ["device_pk", "started_at"], unique=False)
    op.create_index(op.f("ix_outings_log_session_id"), "outings", ["log_session_id"], unique=False)
    op.create_index(op.f("ix_outings_quest_id"), "outings", ["quest_id"], unique=False)
    op.create_table(
        "outing_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("outing_id", sa.Integer(), nullable=False),
        sa.Column("outdoor_seconds", sa.Integer(), nullable=False),
        sa.Column("steps", sa.Integer(), nullable=False),
        sa.Column("runs", sa.JSON(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=True),
        sa.Column("energy_gained", sa.Integer(), server_default="0", nullable=False),
        sa.Column("fraction", sa.Float(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("timeline", sa.JSON(), nullable=False),
        sa.Column("weather_used", sa.Boolean(), server_default="true", nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["outing_id"], ["outings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("outing_id"),
    )


def downgrade() -> None:
    op.drop_table("outing_results")
    op.drop_index(op.f("ix_outings_quest_id"), table_name="outings")
    op.drop_index(op.f("ix_outings_log_session_id"), table_name="outings")
    op.drop_index("ix_outings_device_started", table_name="outings")
    op.drop_table("outings")
    op.drop_index(op.f("ix_log_chunks_received_at"), table_name="log_chunks")
    op.drop_index(op.f("ix_log_chunks_log_session_id"), table_name="log_chunks")
    op.drop_table("log_chunks")
    op.drop_index(op.f("ix_log_sessions_device_pk"), table_name="log_sessions")
    op.drop_table("log_sessions")
