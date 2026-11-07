"""Onboarding: players with guardians, meters, messages and quests; devices get login_code, player_id, mode.

Revision ID: 0006_onboarding
Revises: 0005_device_components
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_onboarding"
down_revision: str | None = "0005_device_components"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def _player_fk() -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE")


def upgrade() -> None:
    op.create_table(
        "players",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("comm_energy", sa.Integer(), server_default="5", nullable=False),
        sa.Column("buddy_element", sa.String(length=8), nullable=True),
        sa.Column("onboarded_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "guardians",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("element", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=8), server_default="offline", nullable=False),
        sa.Column("revealed_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        _player_fk(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("player_id", "element", name="uq_guardians_player_element"),
    )
    op.create_index(op.f("ix_guardians_player_id"), "guardians", ["player_id"], unique=False)
    op.create_table(
        "meters",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=16), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        *_timestamps(),
        _player_fk(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("player_id", "key", name="uq_meters_player_key"),
    )
    op.create_index(op.f("ix_meters_player_id"), "meters", ["player_id"], unique=False)
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("guardian_element", sa.String(length=8), nullable=True),
        sa.Column("kind", sa.String(length=8), server_default="text", nullable=False),
        sa.Column("template_key", sa.String(length=64), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("clarity", sa.Integer(), server_default="100", nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        _player_fk(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("player_id", "template_key", name="uq_messages_player_template"),
    )
    op.create_index(op.f("ix_messages_player_id"), "messages", ["player_id"], unique=False)
    op.create_table(
        "quests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("parent_quest_id", sa.Integer(), nullable=True),
        sa.Column("quest_type", sa.String(length=32), nullable=False),
        sa.Column("params", sa.JSON(), nullable=False),
        sa.Column("place_id", sa.Integer(), nullable=True),
        sa.Column("instruction", sa.Text(), nullable=False),
        sa.Column("energy_reward", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="open", nullable=False),
        *_timestamps(),
        _player_fk(),
        sa.ForeignKeyConstraint(["parent_quest_id"], ["quests.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["place_id"], ["places.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_quests_player_id"), "quests", ["player_id"], unique=False)

    # Batch mode: SQLite (the e2e backend) cannot add a unique constraint or foreign key with ALTER TABLE
    with op.batch_alter_table("devices") as batch:
        batch.add_column(sa.Column("login_code", sa.String(length=4), nullable=True))
        batch.add_column(sa.Column("player_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("mode", sa.String(length=16), server_default="unlinked", nullable=False))
        batch.create_unique_constraint("uq_devices_login_code", ["login_code"])
        batch.create_foreign_key(
            "devices_player_id_fkey", "players", ["player_id"], ["id"], ondelete="SET NULL"
        )
        batch.create_index(op.f("ix_devices_player_id"), ["player_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("devices") as batch:
        batch.drop_index(op.f("ix_devices_player_id"))
        batch.drop_constraint("devices_player_id_fkey", type_="foreignkey")
        batch.drop_constraint("uq_devices_login_code", type_="unique")
        batch.drop_column("mode")
        batch.drop_column("player_id")
        batch.drop_column("login_code")
    for table in ("quests", "messages", "meters", "guardians"):
        op.drop_index(op.f(f"ix_{table}_player_id"), table_name=table)
        op.drop_table(table)
    op.drop_table("players")
