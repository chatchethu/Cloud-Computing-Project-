"""
Phase 7 — Carbon Estimate ORM Model
=====================================
Stores the output of POST /api/v1/carbon/estimate calls.

Separate from carbon_calculations (Phase 3, seeded per-workload
aggregates) — this table records every on-demand API estimate
with full provenance: which energy value was used, which intensity
source, whether time-shift optimization was applied, and how much
CO₂e could have been saved.

Research traceability (Radovanovic et al., 2023):
  temporal_optimized = True   → scheduler shifted workload to a
                                lower-intensity hour (RQ2)
  potential_saving_gco2       → quantifies the benefit of shifting
                                (RQ4 trade-off analysis)
"""

import uuid
import enum
from sqlalchemy import String, Float, Boolean, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base, TimestampMixin


class CarbonIntensitySource(str, enum.Enum):
    STATIC   = "static"       # IEA / CEA annual averages
    DB_HOURLY= "db_hourly"    # From carbon_intensity table (Phase 3 seed)
    LIVE_API = "live_api"     # From Electricity Maps API
    MANUAL   = "manual"       # User-provided override


class CarbonEstimate(Base, TimestampMixin):
    """
    Table: carbon_estimates
    Each row = one on-demand carbon estimation call.

    Key design:
      carbon_gco2  = energy_kwh × carbon_intensity   [gCO₂e]
      carbon_kg    = carbon_gco2 / 1000              [kgCO₂e]
      estimated    = True (model) | False (actual monitored)

    potential_saving_gco2: how many gCO₂e would be saved if the
    workload ran in the greenest available hour/region instead.
    This field directly supports RQ4 analysis.
    """
    __tablename__ = "carbon_estimates"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Optional FKs ──────────────────────────────────────────────────────────
    workload_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="SET NULL"),
        nullable=True, index=True
    )
    server_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("servers.id"), nullable=True, index=True
    )

    # ── Input snapshot ─────────────────────────────────────────────────────────
    energy_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Facility energy (PUE-adjusted kWh) used in calculation"
    )
    carbon_intensity_gco2_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Grid carbon intensity (gCO₂e/kWh) at time of estimate"
    )
    region: Mapped[str] = mapped_column(
        String(100), nullable=False, default="default"
    )
    hour_of_day: Mapped[float | None] = mapped_column(
        Float, nullable=True,
        comment="Hour (0–23.99) at which estimate applies (for temporal analysis)"
    )

    # ── Results ───────────────────────────────────────────────────────────────
    carbon_gco2: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Carbon emissions in gCO₂e = energy_kwh × carbon_intensity"
    )
    carbon_kg: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Carbon emissions in kgCO₂e = carbon_gco2 / 1000"
    )

    # ── Temporal optimization ─────────────────────────────────────────────────
    temporal_optimized: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="True if best-window time-shifting was applied (Radovanovic et al.)"
    )
    best_hour: Mapped[float | None] = mapped_column(
        Float, nullable=True,
        comment="Optimal hour of day identified by temporal optimizer"
    )
    potential_saving_gco2: Mapped[float | None] = mapped_column(
        Float, nullable=True,
        comment=(
            "gCO₂e saved vs worst hour / worst region. "
            "Used for RQ4 trade-off analysis."
        )
    )
    potential_saving_pct: Mapped[float | None] = mapped_column(
        Float, nullable=True,
        comment="Percentage CO₂e reduction vs baseline"
    )

    # ── Flags ─────────────────────────────────────────────────────────────────
    estimated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment="True = model estimate / False = actual measured post-execution"
    )
    source: Mapped[str] = mapped_column(
        String(20), nullable=False, default=CarbonIntensitySource.STATIC.value,
        comment="Where the carbon intensity value came from"
    )

    __table_args__ = (
        Index("ix_carbon_estimates_workload",    "workload_id"),
        Index("ix_carbon_estimates_server",      "server_id"),
        Index("ix_carbon_estimates_region",      "region"),
        Index("ix_carbon_estimates_estimated",   "estimated"),
        Index("ix_carbon_estimates_created",     "created_at"),
    )
