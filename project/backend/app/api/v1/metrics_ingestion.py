"""
Phase 1 — Server Metrics Ingestion Router
========================================
Receives, authenticates, and stores real-time telemetry reported by regional
monitoring agents (running psutil on EC2 nodes).
Endpoints:
  - POST /api/v1/metrics         — Ingest metric report from an agent
  - GET  /api/v1/metrics/latest  — Get latest metrics for all servers
  - GET  /api/v1/metrics/history — Get time-series metrics for a server/region
  - GET  /api/v1/metrics/summary — Get fleet-wide aggregate resource telemetry
"""

import time
import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session

from app.database.session import get_db, SessionLocal
from app.models.server_metric import ServerMetric
from app.aws.inventory import TARGET_INSTANCES
from app.aws.workloads import REGIONAL_FLEET_SPECS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/metrics", tags=["Server Resource Monitoring"])

# Standard agent secret for local + EC2 nodes
VALID_AGENT_KEYS = {"greencloud-agent-secret", "dev-agent-key", "prod-agent-key"}

# In-memory fast cache for instantaneous sub-millisecond dashboard queries
_LATEST_METRICS_CACHE: Dict[str, Dict[str, Any]] = {}


class ServerMetricPayload(BaseModel):
    server_id: str = Field(..., description="Unique server ID e.g. mumbai-01 or i-01f1e67c6e1719f60")
    region: str = Field(..., description="AWS region identifier e.g. ap-south-1, eu-central-1")
    instance_type: Optional[str] = Field("t3.micro", description="EC2 instance type")
    cpu_usage: float = Field(..., ge=0.0, le=100.0, description="CPU usage %")
    cpu_cores: Optional[int] = Field(2, description="Total vCPU cores")
    ram_usage: float = Field(..., ge=0.0, le=100.0, description="RAM usage %")
    ram_used_gb: float = Field(..., ge=0.0, description="RAM used in GB")
    ram_total_gb: float = Field(..., gt=0.0, description="Total RAM in GB")
    storage_usage: float = Field(..., ge=0.0, le=100.0, description="Storage/Disk usage %")
    storage_used_gb: float = Field(..., ge=0.0, description="Storage used in GB")
    storage_total_gb: float = Field(..., gt=0.0, description="Total storage in GB")
    network_in_mbps: float = Field(0.0, ge=0.0, description="Incoming network bandwidth Mbps")
    network_out_mbps: float = Field(0.0, ge=0.0, description="Outgoing network bandwidth Mbps")
    power_watts: Optional[float] = Field(None, ge=0.0, description="Modeled or measured power draw in Watts")
    timestamp: Optional[str] = Field(None, description="ISO 8601 UTC timestamp")


def _calculate_power(region: str, cpu_pct: float, instance_type: str = "t3.micro") -> float:
    """Calculate modeled server power using SPECpower non-linear curve if not provided."""
    spec = REGIONAL_FLEET_SPECS.get(region, {})
    p_idle = spec.get("idle_power_w", 5.0)
    p_max = spec.get("max_power_w", 22.0)
    u = max(0.0, min(100.0, cpu_pct)) / 100.0
    # Dynamic SPECpower non-linear model
    power_w = p_idle + (p_max - p_idle) * (u ** 0.75)
    return round(power_w, 2)


@router.post("", status_code=status.HTTP_201_CREATED)
def ingest_metrics(
    payload: ServerMetricPayload,
    x_agent_key: Optional[str] = Header(None, alias="X-Agent-Key"),
    db: Session = Depends(get_db)
):
    """
    Ingest a 10-second monitoring metrics payload from an EC2 instance agent.
    Validates token, computes power if absent, writes to database and memory cache.
    """
    if x_agent_key and x_agent_key not in VALID_AGENT_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid X-Agent-Key authentication token"
        )

    ts = payload.timestamp or datetime.now(timezone.utc).isoformat()
    calc_power = payload.power_watts
    if calc_power is None or calc_power <= 0:
        calc_power = _calculate_power(payload.region, payload.cpu_usage, payload.instance_type or "t3.micro")

    metric_record = ServerMetric(
        server_id=payload.server_id,
        region=payload.region,
        instance_type=payload.instance_type,
        cpu_usage=round(payload.cpu_usage, 2),
        cpu_cores=payload.cpu_cores or 2,
        ram_usage=round(payload.ram_usage, 2),
        ram_used_gb=round(payload.ram_used_gb, 2),
        ram_total_gb=round(payload.ram_total_gb, 2),
        storage_usage=round(payload.storage_usage, 2),
        storage_used_gb=round(payload.storage_used_gb, 2),
        storage_total_gb=round(payload.storage_total_gb, 2),
        network_in_mbps=round(payload.network_in_mbps, 3),
        network_out_mbps=round(payload.network_out_mbps, 3),
        power_watts=round(calc_power, 2),
        timestamp=ts,
    )

    db.add(metric_record)
    db.commit()
    db.refresh(metric_record)

    # Update in-memory fast cache
    data_dict = {
        "id": metric_record.id,
        "server_id": metric_record.server_id,
        "region": metric_record.region,
        "instance_type": metric_record.instance_type,
        "cpu_usage": metric_record.cpu_usage,
        "cpu_cores": metric_record.cpu_cores,
        "ram_usage": metric_record.ram_usage,
        "ram_used_gb": metric_record.ram_used_gb,
        "ram_total_gb": metric_record.ram_total_gb,
        "storage_usage": metric_record.storage_usage,
        "storage_used_gb": metric_record.storage_used_gb,
        "storage_total_gb": metric_record.storage_total_gb,
        "network_in_mbps": metric_record.network_in_mbps,
        "network_out_mbps": metric_record.network_out_mbps,
        "power_watts": metric_record.power_watts,
        "timestamp": metric_record.timestamp,
    }
    _LATEST_METRICS_CACHE[metric_record.server_id] = data_dict
    _LATEST_METRICS_CACHE[metric_record.region] = data_dict

    return {
        "status": "success",
        "message": f"Metrics ingested for {payload.server_id} ({payload.region})",
        "metric_id": metric_record.id,
        "recorded_at": metric_record.timestamp,
        "power_watts": metric_record.power_watts,
    }


@router.get("/latest")
def get_latest_metrics(db: Session = Depends(get_db)):
    """
    Return the most recent metric report for all 4 regions/servers.
    Queries the high-performance memory cache or falls back to database.
    """
    results: Dict[str, Any] = {}
    for reg, cfg in TARGET_INSTANCES.items():
        inst_id = cfg["instance_id"]
        cached = _LATEST_METRICS_CACHE.get(inst_id) or _LATEST_METRICS_CACHE.get(reg)
        if cached:
            results[reg] = cached
        else:
            # Fallback to database query
            row = (
                db.query(ServerMetric)
                .filter((ServerMetric.region == reg) | (ServerMetric.server_id == inst_id))
                .order_by(ServerMetric.timestamp.desc())
                .first()
            )
            if row:
                d = {
                    "id": row.id,
                    "server_id": row.server_id,
                    "region": row.region,
                    "instance_type": row.instance_type,
                    "cpu_usage": row.cpu_usage,
                    "cpu_cores": row.cpu_cores,
                    "ram_usage": row.ram_usage,
                    "ram_used_gb": row.ram_used_gb,
                    "ram_total_gb": row.ram_total_gb,
                    "storage_usage": row.storage_usage,
                    "storage_used_gb": row.storage_used_gb,
                    "storage_total_gb": row.storage_total_gb,
                    "network_in_mbps": row.network_in_mbps,
                    "network_out_mbps": row.network_out_mbps,
                    "power_watts": row.power_watts,
                    "timestamp": row.timestamp,
                }
                _LATEST_METRICS_CACHE[reg] = d
                results[reg] = d
            else:
                # Return calibrated baseline if no metrics ingested yet
                spec = REGIONAL_FLEET_SPECS.get(reg, {})
                base_d = {
                    "server_id": inst_id,
                    "region": reg,
                    "location": cfg["location"],
                    "instance_type": cfg["instance_type"],
                    "cpu_usage": spec.get("base_utilization", 2.5),
                    "cpu_cores": 2,
                    "ram_usage": 28.5,
                    "ram_used_gb": 0.28,
                    "ram_total_gb": 1.0,
                    "storage_usage": 22.0,
                    "storage_used_gb": 6.6,
                    "storage_total_gb": 30.0,
                    "network_in_mbps": 1.25,
                    "network_out_mbps": 2.40,
                    "power_watts": spec.get("idle_power_w", 5.0),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "source": "baseline_spec"
                }
                results[reg] = base_d

    return {"status": "success", "servers": results, "count": len(results)}


@router.get("/history")
def get_metrics_history(
    server_id: Optional[str] = None,
    region: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Query time-series telemetry history for an instance or region."""
    query = db.query(ServerMetric)
    if server_id:
        query = query.filter(ServerMetric.server_id == server_id)
    if region:
        query = query.filter(ServerMetric.region == region)

    rows = query.order_by(ServerMetric.timestamp.desc()).limit(limit).all()
    history = [
        {
            "id": r.id,
            "server_id": r.server_id,
            "region": r.region,
            "cpu_usage": r.cpu_usage,
            "ram_usage": r.ram_usage,
            "storage_usage": r.storage_usage,
            "network_in_mbps": r.network_in_mbps,
            "network_out_mbps": r.network_out_mbps,
            "power_watts": r.power_watts,
            "timestamp": r.timestamp,
        }
        for r in rows
    ]
    return {"status": "success", "history": history, "total": len(history)}
