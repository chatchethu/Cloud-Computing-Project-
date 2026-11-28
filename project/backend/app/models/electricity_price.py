"""
Phase 3 — Electricity Prices Model
=====================================
Time-series electricity pricing data per cloud region.
Used by the cost optimizer to compute real monetary cost of workloads.

Sources:
  - AWS / Azure / GCP pricing APIs (dynamic)
  - Static configured prices (manual)
  - Grid spot pricing APIs (future)
"""

import uuid
from sqlalchemy import String, Float, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class ElectricityPrice(Base):
    """
    Table: electricity_prices
    Stores time-stamped electricity price records per region.
    """
    __tablename__ = "electricity_prices"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    region: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Cloud region identifier e.g. ap-south-1"
    )
    timestamp: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISO 8601 UTC timestamp of the price record"
    )

    # ── Pricing ───────────────────────────────────────────────────────────────
    price_per_kwh: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Electricity price per kWh"
    )
    currency: Mapped[str] = mapped_column(
        String(10), nullable=False, default="USD",
        comment="ISO 4217 currency code: USD, EUR, INR, etc."
    )
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="static",
        comment="Data source: static | aws_pricing_api | azure_retail | gcp_pricing | spot"
    )

    __table_args__ = (
        Index("ix_electricity_region_time", "region", "timestamp"),
    )
