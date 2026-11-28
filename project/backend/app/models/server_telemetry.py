"""
Phase 3 — Server Telemetry Model
=================================
Time-series metrics collected from servers at regular intervals (≥ 60s).
This is the hot read/write table — index on (server_id, timestamp).
"""

import uuid
from sqlalchemy import String, Float, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base


class ServerTelemetry(Base):
    """
    Table: server_telemetry
    Per-server time-series: CPU%, RAM%, network%, power draw, temperature.
    """
    __tablename__ = "server_telemetry"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    server_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("servers.id", ondelete="CASCADE"),
        nullable=False, index=True
    )

    # ── Timestamp (ISO UTC string, compatible with SQLite + PostgreSQL) ────────
    timestamp: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISO 8601 UTC timestamp of the measurement"
    )

    # ── Metrics ───────────────────────────────────────────────────────────────
    cpu_utilization: Mapped[float] = mapped_column(
        Float, nullable=False, comment="CPU utilization 0–100 %"
    )
    ram_utilization: Mapped[float] = mapped_column(
        Float, nullable=False, comment="RAM utilization 0–100 %"
    )
    network_utilization: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Network utilization 0–100 %"
    )
    power_watts: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Measured or modeled instantaneous power draw (Watts)"
    )
    temperature: Mapped[float | None] = mapped_column(
        Float, nullable=True,
        comment="CPU/inlet temperature in °C (null if sensor unavailable)"
    )

    # ── Relationship ──────────────────────────────────────────────────────────
    server: Mapped["Server"] = relationship("Server", back_populates="telemetry")

    __table_args__ = (
        # Primary query pattern: "give me all metrics for server X between t1 and t2"
        Index("ix_telemetry_server_time", "server_id", "timestamp"),
    )
