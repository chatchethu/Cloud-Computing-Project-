"""
Phase 3 — Carbon Intensity Model
===================================
Time-series carbon intensity data per cloud region (gCO₂e per kWh).

Used by:
  - The carbon calculator to compute emissions per workload
  - The time-shift scheduler (RQ2) to identify low-carbon windows
  - The ML forecaster for 24-hour carbon intensity prediction

Sources:
  - Electricity Maps API (live, preferred)
  - WattTime API (live, alternative)
  - IEA / EPA / CEA static annual averages (fallback)
"""

import uuid
from sqlalchemy import String, Float, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class CarbonIntensity(Base):
    """
    Table: carbon_intensity
    Per-region time-series carbon intensity measurements.
    """
    __tablename__ = "carbon_intensity"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    region: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Cloud region identifier e.g. ap-south-1"
    )
    timestamp: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISO 8601 UTC timestamp of the measurement"
    )

    # ── Measurement ────────────────────────────────────────────────────────────
    carbon_gco2_per_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Grid carbon intensity in gCO₂e per kWh"
    )
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="static",
        comment="Data source: electricity_maps | watttime | iea_static | epa_egrid | cea_india | static"
    )

    __table_args__ = (
        # Primary query: "give me carbon intensity for region X between t1 and t2"
        Index("ix_carbon_region_time", "region", "timestamp"),
    )
