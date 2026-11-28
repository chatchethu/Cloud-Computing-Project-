"""
Phase 5 — Pricing Assumptions & Cost Estimate Models
======================================================
Two new tables:

  pricing_assumptions — versioned, auditable pricing configs
  ─────────────────────────────────────────────────────────────
  Stores every set of simulation pricing rates ever used.
  Each estimate references the exact version of assumptions used
  → estimates remain reproducible even if prices change later.
  Only one row may be `is_active = True` at any time.

  cost_estimates — per-request estimated costs (NOT billed)
  ─────────────────────────────────────────────────────────────
  `estimated = True` flags these as model-computed predictions.
  When a workload is actually billed by a cloud provider, a
  separate record with `estimated = False` is created.
  Keeping both allows: |estimated - actual| accuracy reporting.
"""

import uuid
import enum
from sqlalchemy import String, Float, Boolean, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class CostEstimateStatus(str, enum.Enum):
    PENDING   = "pending"    # Generated, not yet used for allocation
    APPLIED   = "applied"    # Used to inform an allocation decision
    SUPERSEDED = "superseded" # A newer estimate replaced this one
    BILLED    = "billed"     # Actual billed cost recorded (estimated=False)


class PricingAssumption(Base, TimestampMixin):
    """
    Table: pricing_assumptions
    Versioned, auditable pricing configuration.
    Stores the simulation pricing rates used for cost estimates.

    Only one record should have is_active=True at any time.
    Historical records are kept so old estimates remain traceable.
    """
    __tablename__ = "pricing_assumptions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Version / Identity ────────────────────────────────────────────────────
    name: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="Human-readable name e.g. 'Phase5-Default-INR-v1'"
    )
    version: Mapped[str] = mapped_column(
        String(20), nullable=False, default="1.0",
        comment="Semantic version string"
    )
    description: Mapped[str] = mapped_column(
        String(500), nullable=True,
        comment="Description of this pricing configuration"
    )
    currency: Mapped[str] = mapped_column(
        String(10), nullable=False, default="INR",
        comment="ISO 4217 currency code: INR or USD"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment="Only one record should be active at a time"
    )

    # ── Compute Pricing ───────────────────────────────────────────────────────
    cpu_rate_per_core_hour: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.05,
        comment="Cost per vCPU per hour (default: ₹0.05/core-hour)"
    )
    ram_rate_per_gb_hour: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.01,
        comment="Cost per GB RAM per hour (default: ₹0.01/GB-hour)"
    )

    # ── Storage Pricing ───────────────────────────────────────────────────────
    storage_rate_per_gb_hour: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.002,
        comment="Cost per GB storage per hour (default: ₹0.002/GB-hour)"
    )

    # ── Network Pricing ───────────────────────────────────────────────────────
    network_rate_per_gb: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.001,
        comment="Cost per GB data transferred (default: ₹0.001/GB)"
    )

    # ── Optional region multipliers (JSON string) ─────────────────────────────
    region_multipliers: Mapped[str | None] = mapped_column(
        String(2000), nullable=True,
        comment=(
            'JSON dict of region → cost multiplier. '
            'e.g. {"europe-west1": 1.2, "ca-central-1": 0.9}'
        )
    )

    # ── Relationship ──────────────────────────────────────────────────────────
    cost_estimates: Mapped[list["CostEstimate"]] = relationship(
        "CostEstimate", back_populates="pricing_assumption"
    )


class CostEstimate(Base, TimestampMixin):
    """
    Table: cost_estimates
    Per-request cost calculation result.

    CRITICAL DESIGN DECISION:
      estimated=True  → computed by the cost engine (pre-allocation)
      estimated=False → actual billed cost from cloud provider (post-execution)

    Keeping both allows accuracy reporting:
        accuracy = |estimated - actual| / actual × 100%

    References pricing_assumption_id so estimates are always reproducible.
    """
    __tablename__ = "cost_estimates"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── FK to assumptions used ────────────────────────────────────────────────
    pricing_assumption_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pricing_assumptions.id"),
        nullable=False, index=True,
        comment="The pricing config version used to produce this estimate"
    )

    # ── FK to workload (optional — can estimate before workload is saved) ─────
    workload_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="SET NULL"),
        nullable=True, index=True
    )

    # ── FK to server (optional) ───────────────────────────────────────────────
    server_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("servers.id"),
        nullable=True, index=True
    )

    # ── Input snapshot (stored for reproducibility) ───────────────────────────
    cpu_required: Mapped[float] = mapped_column(Float, nullable=False, comment="vCores")
    ram_required: Mapped[float] = mapped_column(Float, nullable=False, comment="GB")
    storage_required: Mapped[float] = mapped_column(Float, nullable=False, comment="GB")
    network_required: Mapped[float] = mapped_column(Float, nullable=False, comment="GB transferred")
    runtime_hours: Mapped[float] = mapped_column(Float, nullable=False, comment="Hours")
    region: Mapped[str] = mapped_column(String(100), nullable=False, default="default")

    # ── Cost Components ───────────────────────────────────────────────────────
    compute_cost: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="(cpu × cpu_rate + ram × ram_rate) × runtime_hours"
    )
    storage_cost: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="storage_gb × storage_rate × runtime_hours"
    )
    network_cost: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="network_gb × network_rate_per_gb"
    )
    total_cost: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="compute_cost + storage_cost + network_cost"
    )
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")

    # ── Type Flag ─────────────────────────────────────────────────────────────
    estimated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment=(
            "True  = model-predicted cost (pre-allocation). "
            "False = actual billed cost (post-execution, from provider invoice)."
        )
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=CostEstimateStatus.PENDING.value
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    pricing_assumption: Mapped["PricingAssumption"] = relationship(
        "PricingAssumption", back_populates="cost_estimates"
    )

    __table_args__ = (
        Index("ix_cost_estimates_workload", "workload_id"),
        Index("ix_cost_estimates_server",   "server_id"),
        Index("ix_cost_estimates_estimated", "estimated"),
        Index("ix_cost_estimates_created",  "created_at"),
    )
