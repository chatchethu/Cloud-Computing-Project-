"""
Phase 3 — Carbon Calculation Model
=====================================
Stores the output of carbon emission calculations per workload.

This is derived data — the carbon_kg computed from:
    carbon_kg = (energy_kwh × carbon_intensity_gco2_per_kwh) / 1000

Storing computed results separately from raw measurements allows:
  1. Fast reporting without recomputing from raw energy + intensity data
  2. Auditable provenance: which intensity value was used at decision time
  3. Comparison of same workload's carbon in different regions (what-if analysis)
"""

import uuid
from sqlalchemy import String, Float, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base


class CarbonCalculation(Base):
    """
    Table: carbon_calculations
    Computed carbon emission record per workload allocation decision.
    """
    __tablename__ = "carbon_calculations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Foreign Key ───────────────────────────────────────────────────────────
    workload_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="CASCADE"),
        nullable=False, index=True
    )

    # ── Input Values ──────────────────────────────────────────────────────────
    energy_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Energy consumed (kWh), PUE-adjusted"
    )
    carbon_intensity: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Carbon intensity used in calculation (gCO₂e/kWh)"
    )

    # ── Output ────────────────────────────────────────────────────────────────
    carbon_kg: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment=(
            "Total carbon emissions in kg CO₂e. "
            "Formula: carbon_kg = (energy_kwh × carbon_intensity) / 1000"
        )
    )

    # ── Provenance ────────────────────────────────────────────────────────────
    region: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="Cloud region for which the calculation was performed"
    )
    timestamp: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISO 8601 UTC timestamp of when this calculation was performed"
    )
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="static",
        comment="Carbon intensity source used: electricity_maps | watttime | static"
    )

    # ── Relationship ──────────────────────────────────────────────────────────
    workload: Mapped["Workload"] = relationship("Workload", back_populates="carbon_calculations")

    __table_args__ = (
        Index("ix_carbon_calc_workload_time", "workload_id", "timestamp"),
        Index("ix_carbon_calc_region_time", "region", "timestamp"),
    )
