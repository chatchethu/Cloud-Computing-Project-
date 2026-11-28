"""
Phase 3 — Workload Allocator API Router (allocation_router.py)
=============================================================
Endpoints:
  - POST /api/v1/allocator/allocate — Evaluate multi-objective regional placement
  - POST /api/v1/allocator/deploy   — Allocate and deploy workload on chosen EC2 node
  - GET  /api/v1/allocator/weights  — Get default allocation weights and optimization strategies
"""

import uuid
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.workload_allocator import (
    DEFAULT_ALLOCATION_WEIGHTS,
    allocate_workload,
)
from app.api.v1.capacity import _get_latest_metrics_for_all
from app.aws.workloads import execute_workload_on_worker, _record_workload_in_local_db, _sync_workload_to_orchestrator

router = APIRouter(prefix="/allocator", tags=["Sustainable Workload Allocation"])


class AllocationRequest(BaseModel):
    workload_name: Optional[str] = Field("Microservice-Task", description="Name/label of workload")
    cpu_cores: float = Field(0.5, gt=0.0, le=4.0, description="CPU cores required")
    ram_gb: float = Field(0.25, gt=0.0, le=16.0, description="RAM in GB required")
    storage_gb: float = Field(1.0, ge=0.0, description="Storage in GB required")
    network_mbps: float = Field(5.0, ge=0.0, description="Bandwidth in Mbps required")
    duration_sec: float = Field(60.0, ge=1.0, description="Estimated execution time in seconds")
    origin_region: Optional[str] = Field("ap-south-1", description="Client origin AWS region")
    weights: Optional[Dict[str, float]] = Field(None, description="Custom weights: w_cost, w_carbon, w_latency, w_pressure")


STRATEGY_PRESETS = {
    "Balanced": {"w_cost": 0.30, "w_carbon": 0.30, "w_pressure": 0.25, "w_latency": 0.15},
    "GreenFirst": {"w_cost": 0.10, "w_carbon": 0.55, "w_pressure": 0.25, "w_latency": 0.10},
    "CostSaver": {"w_cost": 0.55, "w_carbon": 0.15, "w_pressure": 0.20, "w_latency": 0.10},
    "UltraLowLatency": {"w_cost": 0.15, "w_carbon": 0.15, "w_pressure": 0.20, "w_latency": 0.50},
}


@router.get("/weights")
def get_weights_and_strategies():
    """Return default allocation weights and pre-configured strategy profiles."""
    return {
        "status": "success",
        "default_weights": DEFAULT_ALLOCATION_WEIGHTS,
        "strategy_presets": STRATEGY_PRESETS,
    }


@router.post("/allocate")
def evaluate_allocation(req: AllocationRequest, db: Session = Depends(get_db)):
    """
    Evaluate multi-objective regional placement across all 4 AWS regions.
    Filters overloaded nodes, normalizes metrics, and ranks servers using:
    Score = w1*Norm(Cost) + w2*Norm(Carbon) + w3*Norm(Latency) + w4*Norm(Pressure)
    """
    fleet_metrics = _get_latest_metrics_for_all(db)
    result = allocate_workload(
        workload=req.dict(),
        fleet_metrics=fleet_metrics,
        origin_region=req.origin_region or "ap-south-1",
        weights=req.weights,
    )
    return result


@router.post("/deploy")
def allocate_and_deploy(req: AllocationRequest, db: Session = Depends(get_db)):
    """
    Allocate the best destination server and immediately deploy the workload.
    Executes on EC2 worker, records entry in SQLite greencloud.db, and syncs
    capacity to the Cross-Region Green Orchestrator.
    """
    fleet_metrics = _get_latest_metrics_for_all(db)
    alloc_result = allocate_workload(
        workload=req.dict(),
        fleet_metrics=fleet_metrics,
        origin_region=req.origin_region or "ap-south-1",
        weights=req.weights,
    )

    if alloc_result["status"] != "success" or not alloc_result.get("selected_destination"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workload rejected: No feasible servers available with sufficient capacity.",
        )

    winner = alloc_result["selected_destination"]
    dest_region = winner["region"]
    inst_id = winner["server_id"]
    w_id = str(uuid.uuid4()).replace("-", "")

    # Convert duration to simulated iterations (approx 100k iterations per 15ms)
    iterations = max(100000, int(req.duration_sec * 5000))

    # 1. Execute workload on chosen regional node
    exec_res = execute_workload_on_worker(
        region=dest_region,
        iterations=iterations,
        traffic_type="sustainable_allocation",
    )

    worker_ms = exec_res.get("worker_processing_ms") or 14.0
    router_ms = exec_res.get("total_roundtrip_ms") or 25.0

    # 2. Persist record to local greencloud.db
    _record_workload_in_local_db(
        w_id=w_id,
        region=dest_region,
        instance_id=inst_id,
        iterations=iterations,
        worker_ms=worker_ms,
        router_ms=router_ms,
        timestamp=alloc_result["timestamp"],
        cpu_required=req.cpu_cores,
        ram_required=req.ram_gb,
        custom_name=f"{req.workload_name}-{winner['location']}",
    )

    # 3. Sync allocation into Cross-Region Orchestrator in-memory capacity
    _sync_workload_to_orchestrator(
        task_id=w_id,
        region=dest_region,
        cpu_required=req.cpu_cores,
        ram_required=req.ram_gb,
        exec_time_ms=worker_ms,
    )

    return {
        "status": "deployed",
        "workload_id": w_id,
        "selected_region": dest_region,
        "instance_id": inst_id,
        "location": winner["location"],
        "allocation_score": winner["composite_score"],
        "raw_metrics": {
            "cost_usd": winner["raw_cost_usd"],
            "carbon_g": winner["raw_carbon_g"],
            "energy_kwh": winner["raw_energy_kwh"],
            "latency_ms": winner["raw_latency_ms"],
            "post_pressure_pi": winner["raw_pressure_pi"],
            "power_w": winner["power_w"],
        },
        "execution": {
            "worker_processing_ms": worker_ms,
            "router_latency_ms": router_ms,
            "transport": exec_res.get("transport", "SSM Loopback"),
        },
        "allocation_rationale": alloc_result["allocation_rationale"],
    }
