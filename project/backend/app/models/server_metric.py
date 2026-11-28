"""
Phase 1 — Server Metrics Model
==============================
Stores time-series resource measurements collected from the regional monitoring agents:
CPU %, RAM (used & total GB), Storage/Disk (used & total GB),
Network Throughput (in & out Mbps via delta math), and estimated power consumption.
"""

import uuid
from sqlalchemy import String, Float, Integer, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class ServerMetric(Base):
    """
    Table: server_metrics
    Time-series operational metrics ingested from regional EC2 monitoring agents.
    """
    __tablename__ = "server_metrics"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    server_id: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Unique server ID e.g. mumbai-01 or AWS instance ID i-01f1e67c6e1719f60"
    )
    region: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="AWS Region identifier e.g. ap-south-1, eu-central-1"
    )
    instance_type: Mapped[str] = mapped_column(
        String(50), nullable=True, default="t3.micro"
    )

    # ── CPU Metrics ───────────────────────────────────────────────────────────
    cpu_usage: Mapped[float] = mapped_column(
        Float, nullable=False, comment="CPU utilization percentage (0-100)"
    )
    cpu_cores: Mapped[int] = mapped_column(
        Integer, nullable=False, default=2, comment="Total vCPU cores"
    )

    # ── Memory Metrics ────────────────────────────────────────────────────────
    ram_usage: Mapped[float] = mapped_column(
        Float, nullable=False, comment="RAM utilization percentage (0-100)"
    )
    ram_used_gb: Mapped[float] = mapped_column(
        Float, nullable=False, comment="RAM currently used in GB"
    )
    ram_total_gb: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Total physical RAM in GB"
    )

    # ── Storage Metrics ───────────────────────────────────────────────────────
    storage_usage: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Storage utilization percentage (0-100)"
    )
    storage_used_gb: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Storage used in GB"
    )
    storage_total_gb: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Total storage capacity in GB"
    )

    # ── Network Metrics (Calculated from Delta Bytes over Time) ────────────────
    network_in_mbps: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0,
        comment="Incoming bandwidth in Megabits per second: (delta_bytes_in * 8) / (dt * 1e6)"
    )
    network_out_mbps: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0,
        comment="Outgoing bandwidth in Megabits per second: (delta_bytes_out * 8) / (dt * 1e6)"
    )

    # ── Power & Carbon Estimates ──────────────────────────────────────────────
    power_watts: Mapped[float] = mapped_column(
        Float, nullable=False, default=10.0,
        comment="Modeled server power draw in Watts"
    )

    # ── Timestamp ─────────────────────────────────────────────────────────────
    timestamp: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="ISO 8601 UTC timestamp of agent collection"
    )

    __table_args__ = (
        Index("ix_server_metrics_server_time", "server_id", "timestamp"),
        Index("ix_server_metrics_region_time", "region", "timestamp"),
    )
