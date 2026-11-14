"""#12 Metingen (sprint 6b): game_events, sensor_minutes, game_settings and outing_results.settings_version.

Backfill (once): game events from what is already there, so the timeline has a history:

- `quest_opened` at `quests.created_at`; `quest_completed`/`quest_partial` at the first evaluation that gave
  energy for the quest (`outing_results.created_at`, else `quests.updated_at`); `quest_cancelled` at
  `quests.updated_at`;
- `energy_changed`: the start energy (5) at `players.onboarded_at`, then per
  `outing_results.energy_gained > 0` in order, from 5 and at most 100;
- `message_received` at `messages.created_at` and `guardian_revealed` at `guardians.revealed_at`.

No `mode_changed` history (not known). Backfilled events carry `detail.backfilled = true`. Written in Python
with plain selects and inserts, so it also runs on SQLite (e2e).

Revision ID: 0009_metrics
Revises: 0008_outings
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "0009_metrics"
down_revision: str | None = "0008_outings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Fixed here (not imported from the app): the values when this migration was written
START_COMM_ENERGY = 5
MAX_COMM_ENERGY = 100
CLOSED_QUEST_KINDS = {
    "completed": "quest_completed",
    "partial": "quest_partial",
    "cancelled": "quest_cancelled",
}


def upgrade() -> None:
    game_events = op.create_table(
        "game_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("energy_before", sa.Integer(), nullable=True),
        sa.Column("energy_after", sa.Integer(), nullable=True),
        sa.Column("quest_id", sa.Integer(), nullable=True),
        sa.Column("outing_id", sa.Integer(), nullable=True),
        sa.Column("message_id", sa.Integer(), nullable=True),
        sa.Column("detail", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quest_id"], ["quests.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["outing_id"], ["outings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["message_id"], ["messages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_game_events_player_occurred", "game_events", ["player_id", "occurred_at"], unique=False
    )
    op.create_table(
        "sensor_minutes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_pk", sa.Integer(), nullable=False),
        sa.Column("minute", sa.DateTime(timezone=True), nullable=False),
        sa.Column("activity", sa.JSON(), nullable=False),
        sa.Column("steps", sa.Integer(), nullable=False),
        sa.Column("values", sa.JSON(), nullable=False),
        sa.Column("outdoor_score", sa.Float(), nullable=True),
        sa.Column("weather", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["device_pk"], ["devices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_pk", "minute", name="uq_sensor_minutes_device_minute"),
    )
    op.create_table(
        "game_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("values", sa.JSON(), nullable=False),
        sa.Column("note", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version"),
    )
    with op.batch_alter_table("outing_results") as batch:
        batch.add_column(sa.Column("settings_version", sa.Integer(), server_default="0", nullable=False))

    rows = _backfill_events(op.get_bind())
    if rows:
        op.bulk_insert(game_events, rows)


def downgrade() -> None:
    with op.batch_alter_table("outing_results") as batch:
        batch.drop_column("settings_version")
    op.drop_table("game_settings")
    op.drop_table("sensor_minutes")
    op.drop_index("ix_game_events_player_occurred", table_name="game_events")
    op.drop_table("game_events")


def _event(player_id: int, occurred_at: datetime, kind: str, **fields: Any) -> dict[str, Any]:
    detail = {"backfilled": True, **fields.pop("detail", {})}
    return {
        "player_id": player_id,
        "occurred_at": occurred_at,
        "kind": kind,
        "energy_before": fields.get("energy_before"),
        "energy_after": fields.get("energy_after"),
        "quest_id": fields.get("quest_id"),
        "outing_id": fields.get("outing_id"),
        "message_id": fields.get("message_id"),
        "detail": detail,
    }


def _backfill_events(connection: sa.Connection) -> list[dict[str, Any]]:
    """The game events of the existing data, sorted by time per player."""
    events: list[dict[str, Any]] = []
    # Energy per player: the start, then every result that gave energy, in order
    players = connection.execute(sa.text("SELECT id, onboarded_at FROM players")).all()
    gains = connection.execute(
        sa.text(
            "SELECT q.player_id, r.created_at, r.energy_gained, o.id, q.id FROM outing_results r "
            "JOIN outings o ON o.id = r.outing_id JOIN quests q ON q.id = o.quest_id "
            "WHERE r.energy_gained > 0 ORDER BY r.created_at, r.id"
        )
    ).all()
    for player_id, onboarded_at in players:
        if onboarded_at is None:
            continue
        energy = START_COMM_ENERGY
        events.append(
            _event(player_id, onboarded_at, "energy_changed", energy_after=energy, detail={"reason": "start"})
        )
        for gain_player, at, gained, outing_id, quest_id in gains:
            if gain_player != player_id:
                continue
            after = min(MAX_COMM_ENERGY, energy + gained)
            events.append(
                _event(
                    player_id,
                    at,
                    "energy_changed",
                    energy_before=energy,
                    energy_after=after,
                    quest_id=quest_id,
                    outing_id=outing_id,
                )
            )
            energy = after

    first_gain = {quest_id: (at, outing_id) for _, at, _, outing_id, quest_id in reversed(gains)}
    quests = connection.execute(
        sa.text("SELECT id, player_id, source, quest_type, status, created_at, updated_at FROM quests")
    ).all()
    for quest_id, player_id, source, quest_type, status, created_at, updated_at in quests:
        events.append(
            _event(
                player_id,
                created_at,
                "quest_opened",
                quest_id=quest_id,
                detail={"source": source, "quest_type": quest_type},
            )
        )
        if status in CLOSED_QUEST_KINDS:
            at, outing_id = first_gain.get(quest_id, (updated_at, None))
            if status == "cancelled":
                at, outing_id = updated_at, None
            events.append(
                _event(player_id, at, CLOSED_QUEST_KINDS[status], quest_id=quest_id, outing_id=outing_id)
            )

    for message_id, player_id, template_key, guardian, created_at in connection.execute(
        sa.text("SELECT id, player_id, template_key, guardian_element, created_at FROM messages")
    ).all():
        events.append(
            _event(
                player_id,
                created_at,
                "message_received",
                message_id=message_id,
                detail={"template_key": template_key, "guardian": guardian},
            )
        )
    for player_id, element, revealed_at in connection.execute(
        sa.text("SELECT player_id, element, revealed_at FROM guardians WHERE revealed_at IS NOT NULL")
    ).all():
        events.append(_event(player_id, revealed_at, "guardian_revealed", detail={"guardian": element}))

    events.sort(key=lambda event: (event["player_id"], event["occurred_at"]))
    return events
