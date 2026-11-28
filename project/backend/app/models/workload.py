"""
Phase 3 — Workload Model
=========================
Represents a cloud workload submitted for allocation.
Key change from Phase 2: sla_latency_ms replaces the sla_level enum
to enable quantitative SLA constraint enforcement in the optimizer.
"""

import uuid
import enum
from sqlalchemy import String, Float, Integer, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class WorkloadStatus(str, enum.Enum):
    PENDING   = "pending"
    QUEUED    = "queued"
    RUNNING   = "running"
    COMPLETED = "completed"
    FAILED    = "failed"
    CANCELLED = "cancelled"


class WorkloadPriority(int, enum.Enum):
    LOW      = 1
    MEDIUM   = 5
    HIGH     = 8
    CRITICAL = 10


class Workload(Base, TimestampMixin):
    """
    Table: workloads
    A workload is a unit of computation to be placed on a server.
    sla_latency_ms: maximum acceptable response/completion latency in ms.
                    This is used as a hard constraint in the optimizer.
    """
    __tablename__ = "workloads"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    workload_name: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )

    # ── Resource Requirements ─────────────────────────────────────────────────
    cpu_required: Mapped[float] = mapped_column(
        Float, nullable=False, comment="vCores required"
    )
    ram_required: Mapped[float] = mapped_column(
        Float, nullable=False, comment="GB RAM required"
    )
    storage_required: Mapped[float] = mapped_column(
        Float, nullable=False, comment="GB storage required"
    )
    network_required: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Gbps network bandwidth required"
    )

    # ── Scheduling ────────────────────────────────────────────────────────────
    runtime_minutes: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment="Estimated workload runtime in minutes"
    )
    priority: Mapped[int] = mapped_column(
        Integer, default=5, nullable=False,
        comment="Priority 1–10 (10 = highest)"
    )
    sla_latency_ms: Mapped[float] = mapped_column(
        Float, nullable=False,
        comment=(
            "Maximum acceptable end-to-end latency in milliseconds. "
            "Acts as a hard constraint in the optimizer. "
            "Examples: Critical=100ms, High=500ms, Medium=2000ms, Low=10000ms"
        )
    )
    deadline: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="ISO 8601 UTC deadline timestamp (null = no hard deadline)"
    )
    status: Mapped[str] = mapped_column(
        Enum(WorkloadStatus, name="workload_status_enum"),
        default=WorkloadStatus.PENDING.value, nullable=False
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    allocations: Mapped[list["WorkloadAllocation"]] = relationship(
        "WorkloadAllocation", back_populates="workload", cascade="all, delete-orphan"
    )
    energy_measurements: Mapped[list["EnergyMeasurement"]] = relationship(
        "EnergyMeasurement", back_populates="workload"
    )
    carbon_calculations: Mapped[list["CarbonCalculation"]] = relationship(
        "CarbonCalculation", back_populates="workload"
    )
    optimization_runs: Mapped[list["OptimizationRun"]] = relationship(
        "OptimizationRun", back_populates="workload"
    )

    @property
    def allocated_server_name(self) -> str | None:
        if self.allocations:
            alloc = self.allocations[-1]
            return alloc.server.server_name if alloc.server else None
        return None
