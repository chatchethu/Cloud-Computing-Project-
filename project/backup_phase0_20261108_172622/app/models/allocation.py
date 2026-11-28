import uuid
import enum
from sqlalchemy import String, Float, Enum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class SLARisk(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class AllocationStatus(str, enum.Enum):
    RECOMMENDED = "Recommended"
    APPROVED = "Approved"
    DEPLOYED = "Deployed"
    REJECTED = "Rejected"
    CANCELLED = "Cancelled"


class Allocation(Base, TimestampMixin):
    """An allocation decision: maps a workload to a server/instance."""
    __tablename__ = "allocations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # ── Foreign Keys ────────────────────────────────────────────────────────
    workload_id: Mapped[str] = mapped_column(String(36), ForeignKey("workloads.id"), nullable=False)
    server_id: Mapped[str] = mapped_column(String(36), ForeignKey("servers.id"), nullable=False)
    optimization_run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("optimization_runs.id"), nullable=True
    )

    # ── Allocation Details ──────────────────────────────────────────────────
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    instance_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    instance_count: Mapped[int] = mapped_column(default=1)

    # ── Cost / Energy / Carbon Estimates ────────────────────────────────────
    estimated_cost_usd: Mapped[float] = mapped_column(Float, nullable=False, comment="USD/hour")
    estimated_energy_kwh: Mapped[float] = mapped_column(Float, nullable=False, comment="kWh")
    estimated_carbon_gco2e: Mapped[float] = mapped_column(Float, nullable=False, comment="gCO₂e")

    # ── Optimization Scores ─────────────────────────────────────────────────
    objective_score: Mapped[float] = mapped_column(Float, nullable=False, comment="0–1 composite")
    sla_risk: Mapped[str] = mapped_column(
        Enum(SLARisk, name="sla_risk_enum"), default=SLARisk.LOW.value
    )
    status: Mapped[str] = mapped_column(
        Enum(AllocationStatus, name="allocation_status_enum"),
        default=AllocationStatus.RECOMMENDED.value,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    workload: Mapped["Workload"] = relationship("Workload", back_populates="allocations")
    server: Mapped["Server"] = relationship("Server", back_populates="allocations")
    optimization_run: Mapped["OptimizationRun"] = relationship(
        "OptimizationRun", back_populates="allocations"
    )
