"""
Phase 3 — Workload Allocation Model
=====================================
Records the decision to place a specific workload on a specific server.
One workload may have multiple allocation records (retries, migrations).
"""

import uuid
import enum
from sqlalchemy import String, Float, Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base


class AllocationStatus(str, enum.Enum):
    RECOMMENDED = "recommended"   # Engine output, awaiting approval
    APPROVED    = "approved"      # Operator approved, not yet deployed
    DEPLOYED    = "deployed"      # Actually running on the server
    REJECTED    = "rejected"      # Operator rejected the recommendation
    COMPLETED   = "completed"     # Workload finished successfully
    FAILED      = "failed"        # Workload failed after deployment


class WorkloadAllocation(Base):
    """
    Table: workload_allocations
    Maps a workload → server with the objective score at allocation time.
    """
    __tablename__ = "workload_allocations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Foreign Keys ──────────────────────────────────────────────────────────
    workload_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workloads.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    server_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("servers.id"),
        nullable=False, index=True
    )

    # ── Timing ────────────────────────────────────────────────────────────────
    allocation_time: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISO 8601 UTC timestamp when the allocation decision was made"
    )

    # ── Decision ──────────────────────────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        Enum(AllocationStatus, name="allocation_status_enum"),
        default=AllocationStatus.RECOMMENDED.value, nullable=False
    )
    objective_value: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment=(
            "Composite objective score F(x) = w_c·Ĉ + w_e·Ê + w_co2·CO2̂ + w_s·P̂_SLA. "
            "Lower is better (minimization problem)."
        )
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    workload: Mapped["Workload"] = relationship("Workload", back_populates="allocations")
    server: Mapped["Server"] = relationship("Server", back_populates="allocations")

    __table_args__ = (
        Index("ix_allocation_workload_server", "workload_id", "server_id"),
    )
