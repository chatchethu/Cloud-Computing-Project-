import uuid
from sqlalchemy import String, Float, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base, TimestampMixin


class CarbonIntensity(Base, TimestampMixin):
    """Time-series record of grid carbon intensity per region."""
    __tablename__ = "carbon_intensity"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    region: Mapped[str] = mapped_column(String(100), nullable=False, index=True,
                                         comment="Cloud region identifier, e.g. ap-south-1")
    provider: Mapped[str] = mapped_column(String(50), nullable=False)

    # ── Measurement ─────────────────────────────────────────────────────────
    carbon_intensity_gco2_kwh: Mapped[float] = mapped_column(
        Float, nullable=False, comment="gCO₂e per kWh"
    )
    # Timestamp stored as ISO string for SQLite compatibility;
    # use DateTime(timezone=True) with PostgreSQL
    measured_at: Mapped[str] = mapped_column(String(50), nullable=False)
    source: Mapped[str] = mapped_column(
        String(100), default="static", comment="electricity_maps | watttime | static"
    )

    __table_args__ = (
        Index("ix_carbon_region_time", "region", "measured_at"),
    )
