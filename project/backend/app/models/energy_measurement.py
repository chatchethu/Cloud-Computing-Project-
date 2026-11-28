"""
Phase 3 — Energy Measurement Model
=====================================
Records energy consumption for a server/workload pair.

CRITICAL DESIGN DECISION — measurement_type:
  - "estimated" : computed before/during allocation using the linear power model
                  P(u) = P_idle + (P_max - P_idle) * u
                  Used by the optimizer for decision-making.
  - "measured"  : collected after execution from real power meters / IPMI / BMC
                  Used for model validation, accuracy reporting, and research (RQ5).

These two types MUST be stored separately so that:
  1. Estimated vs. actual accuracy can be computed (|estimated - measured| / measured)
  2. Research papers can report both predicted and ground-truth values
  3. The ML model can be trained/validated on the gap between them
"""

import uuid
import enum
from sqlalchemy import String, Float, Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base


class MeasurementType(str, enum.Enum):
    ESTIMATED = "estimated"   # From linear power model (pre-allocation)
    MEASURED  = "measured"    # From real power sensors (post-execution)


class EnergyMeasurement(Base):
    """
    Table: energy_measurements
    Per server+workload energy record, split by measurement_type.
    """
    __tablename__ = "energy_measurements"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Foreign Keys ──────────────────────────────────────────────────────────
    server_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("servers.id"), nullable=False, index=True
    )
    workload_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="CASCADE"),
        nullable=False, index=True
    )

    timestamp: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISO 8601 UTC timestamp of the measurement or estimate"
    )

    # ── Energy Data ───────────────────────────────────────────────────────────
    power_watts: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Power draw at the time of measurement (Watts, PUE-adjusted)"
    )
    runtime_hours: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Duration over which energy was consumed (hours)"
    )
    energy_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Total energy: power_watts × runtime_hours / 1000 (kWh)"
    )

    # ── Type ──────────────────────────────────────────────────────────────────
    measurement_type: Mapped[str] = mapped_column(
        Enum(MeasurementType, name="measurement_type_enum"),
        nullable=False,
        comment=(
            "ESTIMATED: from linear power model pre-allocation. "
            "MEASURED: from real IPMI/BMC sensors post-execution."
        )
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    server: Mapped["Server"] = relationship("Server", back_populates="energy_measurements")
    workload: Mapped["Workload"] = relationship("Workload", back_populates="energy_measurements")

    __table_args__ = (
        Index("ix_energy_server_workload", "server_id", "workload_id"),
        Index("ix_energy_type_time", "measurement_type", "timestamp"),
    )
