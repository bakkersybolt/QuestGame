"""The continuous log of a communicator (sprint 6): one session per boot, stored in chunks of one minute.

The chunks arrive over MQTT on `log_chunk` (contract/messages.json) and are stored as sent (`payload`); the
backend derives the outings (app/models/outing.py) from them. `log_chunks` are pruned after LOG_KEEP_DAYS;
sessions and outings stay.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.device import Device


class LogSession(Base):
    """One boot of a communicator: `session_id` is new (random) at every boot, unique per device."""

    __tablename__ = "log_sessions"
    __table_args__ = (UniqueConstraint("device_pk", "session_id", name="uq_log_sessions_device_session"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_pk: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    # 8 hex characters from the device (contract: log_chunk.session_id_pattern)
    session_id: Mapped[str] = mapped_column(String(36))
    # Unix seconds of the boot (from the first chunk with clock time); None = no chunk with time yet. A chunk
    # may fill it in later: a session that started without wifi gets its time once NTP worked
    boot_epoch: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Real time of the first line (boot_epoch + start_ms of the first chunk); None without time
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Real time of the last line received so far; None without time
    last_line_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    device: Mapped["Device"] = relationship(back_populates="log_sessions")
    chunks: Mapped[list["LogChunk"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", passive_deletes=True, order_by="LogChunk.seq"
    )


class LogChunk(Base):
    """One chunk as the device sent it. A duplicate (same session and seq) is not stored again."""

    __tablename__ = "log_chunks"
    __table_args__ = (UniqueConstraint("log_session_id", "seq", name="uq_log_chunks_session_seq"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    log_session_id: Mapped[int] = mapped_column(ForeignKey("log_sessions.id", ondelete="CASCADE"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    # Uptime in ms of the first second (uint32 on the device, so larger than an INTEGER)
    start_ms: Mapped[int] = mapped_column(BigInteger)
    # The message as received (contract.LogChunk): the raw JSON, so `wifi_rssi: null` and a left-out
    # `wifi_rssi` stay different
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    # When the backend received it; the pruning (LOG_KEEP_DAYS) uses this
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    session: Mapped[LogSession] = relationship(back_populates="chunks")
