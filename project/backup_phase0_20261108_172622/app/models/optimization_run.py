"""
Phase 3 — Optimization Run Model
===================================
Records every invocation of the optimization engine for a specific workload.

Design note: This table is per-workload (not per-batch), allowing:
  1. Granular performance tracking per workload class
  2. Weight sensitivity analysis (run same workload with different weights)
  3. Algorithm comparison (run same workload with different algorithms)
  4. Direct experimental data for RQ5 baseline comparison
"""

import uuid
import enum
from sqlalchemy import String, Float, Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class AlgorithmType(str, enum.Enum):
    GREEDY_WEIGHTED_SUM = "greedy_weighted_sum"   # Phase 3 baseline
    STATIC_ROUND_ROBIN  = "static_round_robin"    # B1 baseline
    COST_ONLY           = "cost_only"             # B2 baseline
    ENERGY_AWARE        = "energy_aware"          # B3 baseline
    CARBON_AWARE        = "carbon_aware"          # B4 baseline
    GENETIC_ALGORITHM   = "genetic_algorithm"     # Future Phase 6


class OptimizationRun(Base, TimestampMixin):
    """
    Table: optimization_runs
    Per-workload record of an optimization engine invocation.
    """
    __tablename__ = "optimization_runs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Per-Workload FK ───────────────────────────────────────────────────────
    workload_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="CASCADE"),
        nullable=False, index=True
    )

    # ── Algorithm used ────────────────────────────────────────────────────────
    algorithm: Mapped[str] = mapped_column(
        Enum(AlgorithmType, name="algorithm_type_enum"),
        nullable=False,
        default=AlgorithmType.GREEDY_WEIGHTED_SUM.value,
        comment="Optimization algorithm used for this run"
    )

    # ── Objective Weights ─────────────────────────────────────────────────────
    cost_weight: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.25,
        comment="w_c — weight for monetary cost objective (0–1)"
    )
    energy_weight: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.25,
        comment="w_e — weight for energy consumption objective (0–1)"
    )
    carbon_weight: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.25,
        comment="w_co2 — weight for carbon emissions objective (0–1)"
    )
    sla_weight: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.25,
        comment="w_s — weight for SLA penalty objective (0–1)"
    )

    # ── Result ────────────────────────────────────────────────────────────────
    objective_value: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment=(
            "Composite objective F(x) = w_c·Ĉ + w_e·Ê + w_co2·CO2̂ + w_s·P̂_SLA "
            "for the best allocation found. Lower = better."
        )
    )
    runtime_ms: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Wall-clock time for the optimizer to solve this workload (milliseconds)"
    )

    # ── Relationship ──────────────────────────────────────────────────────────
    workload: Mapped["Workload"] = relationship("Workload", back_populates="optimization_runs")

    __table_args__ = (
        Index("ix_opt_run_workload_algo", "workload_id", "algorithm"),
        Index("ix_opt_run_created", "created_at"),
    )
