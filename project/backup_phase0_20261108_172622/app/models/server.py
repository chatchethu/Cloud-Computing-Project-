"""
Phase 3 — Server Model
======================
Represents a physical or virtual server in a cloud data center.
"""

import uuid
import enum
from sqlalchemy import String, Float, Enum, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class ServerStatus(str, enum.Enum):
    ACTIVE   = "active"
    INACTIVE = "inactive"
    FAILED   = "failed"
    MAINTENANCE = "maintenance"


class Server(Base, TimestampMixin):
    """
    Table: servers
    Primary reference table for all physical/virtual servers.
    """
    __tablename__ = "servers"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    server_name: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    region: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Cloud region identifier e.g. ap-south-1, westeurope"
    )

    # ── Capacity ─────────────────────────────────────────────────────────────
    cpu_capacity: Mapped[float] = mapped_column(Float, nullable=False, comment="vCores")
    ram_capacity: Mapped[float] = mapped_column(Float, nullable=False, comment="GB")
    storage_capacity: Mapped[float] = mapped_column(Float, nullable=False, comment="GB")
    network_capacity: Mapped[float] = mapped_column(Float, nullable=False, comment="Gbps")

    # ── Power Model ───────────────────────────────────────────────────────────
    idle_power: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Watts at 0% CPU utilization"
    )
    max_power: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Watts at 100% CPU utilization"
    )
    pue: Mapped[float] = mapped_column(
        Float, default=1.5, nullable=False,
        comment="Power Usage Effectiveness of the data center (≥ 1.0)"
    )

    # ── Status ────────────────────────────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        Enum(ServerStatus, name="server_status_enum"),
        default=ServerStatus.ACTIVE.value,
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    telemetry: Mapped[list["ServerTelemetry"]] = relationship(
        "ServerTelemetry", back_populates="server", cascade="all, delete-orphan"
    )
    allocations: Mapped[list["WorkloadAllocation"]] = relationship(
        "WorkloadAllocation", back_populates="server"
    )
    energy_measurements: Mapped[list["EnergyMeasurement"]] = relationship(
        "EnergyMeasurement", back_populates="server"
    )

    __table_args__ = (
        Index("ix_servers_region_status", "region", "status"),
    )
