"""
Phase 6 — Energy Estimate ORM Model
=====================================
Separate from EnergyMeasurement (Phase 3):

  energy_measurements — telemetry records (estimated | measured)
                         linked to server + workload, filled by the
                         monitoring pipeline or seed scripts.

  energy_estimates    — API-driven on-demand estimates produced by
                         POST /api/v1/energy/estimate. Think of it
                         as the "calculator output" table.

Both tables use estimated=True/False to track whether the value
came from the model (True) or from a real sensor (False).

Keeping them separate follows the roadmap requirement:
  "estimated cost should be separated from actual billed cost
   and the assumptions used in calculations should be stored."
"""

import uuid
import enum
from sqlalchemy import String, Float, Boolean, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class EnergyEstimateSource(str, enum.Enum):
    POWER_MODEL  = "power_model"   # P(u) = P_idle + (P_max - P_idle) × u
    SPEC_POWER   = "spec_power"    # From SPEC Power benchmark data
    SENSOR       = "sensor"        # From real IPMI / BMC power sensor
    MANUAL       = "manual"        # Manually entered


class EnergyEstimate(Base, TimestampMixin):
    """
    Table: energy_estimates
    Stores the output of POST /api/v1/energy/estimate calls.

    Key fields:
      it_energy_kwh      — IT equipment energy (W × h / 1000)
      pue                — Power Usage Effectiveness applied
      facility_energy_kwh— it_energy_kwh × pue (total facility energy)
      estimated          — True = model prediction / False = actual sensor
    """
    __tablename__ = "energy_estimates"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Optional FKs ──────────────────────────────────────────────────────────
    server_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("servers.id"), nullable=True, index=True
    )
    workload_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="SET NULL"),
        nullable=True, index=True
    )

    # ── Input Snapshot (stored for reproducibility) ────────────────────────────
    idle_power_w: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="P_idle used in calculation (Watts)"
    )
    max_power_w: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="P_max used in calculation (Watts)"
    )
    utilization_percent: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="CPU utilization u ∈ [0, 100] used in P(u)"
    )
    power_w: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="P(u) = P_idle + (P_max - P_idle) × u/100  (Watts)"
    )
    runtime_hours: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Workload duration (hours)"
    )
    region: Mapped[str] = mapped_column(
        String(100), nullable=False, default="default"
    )

    # ── Results ───────────────────────────────────────────────────────────────
    it_energy_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="IT equipment energy = power_w × runtime_hours / 1000  (kWh)"
    )
    pue: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Power Usage Effectiveness (≥ 1.0)"
    )
    facility_energy_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Total facility energy = it_energy_kwh × pue  (kWh)"
    )

    # ── Type & Source ─────────────────────────────────────────────────────────
    estimated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment=(
            "True  = computed by P(u) model (pre-allocation estimate). "
            "False = measured by real IPMI/BMC power sensor (post-execution)."
        )
    )
    source: Mapped[str] = mapped_column(
        String(30), nullable=False, default=EnergyEstimateSource.POWER_MODEL.value,
        comment="Source of power value: power_model | spec_power | sensor | manual"
    )

    __table_args__ = (
        Index("ix_energy_estimates_workload",  "workload_id"),
        Index("ix_energy_estimates_server",    "server_id"),
        Index("ix_energy_estimates_estimated", "estimated"),
        Index("ix_energy_estimates_created",   "created_at"),
    )
