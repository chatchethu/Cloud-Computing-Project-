"""
Phase 2 — Capacity & Server Classification Router
=================================================
Exposes capacity calculations, remaining safe margins, server classification
(Underutilized, Balanced, High-Utilization, Overloaded), pressure scores (Pi),
and workload admission slot evaluations (N_max).
"""

from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.server_metric import ServerMetric
from app.core.capacity_calculator import (
    DEFAULT_SERVER_PROFILES,
    DEFAULT_SAFE_THRESHOLDS,
    calculate_capacity,
    calculate_workload_slots,
)
from app.core.server_classifier import (
    calculate_pressure_score,
    classify_server,
    classify_fleet,
    ServerClassification,
)
from app.api.v1.metrics_ingestion import _LATEST_METRICS_CACHE

router = APIRouter(prefix="/capacity", tags=["Capacity & Server Classification"])


class WorkloadDemandPayload(BaseModel):
    cpu_cores: float = Field(0.5, gt=0.0, description="Required vCPU cores")
    ram_gb: float = Field(0.25, gt=0.0, description="Required RAM in GB")
    storage_gb: float = Field(1.0, ge=0.0, description="Required Storage in GB")
    network_mbps: float = Field(5.0, ge=0.0, description="Required Network bandwidth Mbps")
    workload_name: Optional[str] = Field("Microservice-Task", description="Label")


def _get_latest_metrics_for_all(db: Session) -> Dict[str, Dict[str, Any]]:
    """Retrieve the freshest metrics for all 4 regions from cache or database."""
    metrics_map: Dict[str, Dict[str, Any]] = {}

    for reg, prof in DEFAULT_SERVER_PROFILES.items():
        inst_id = prof["server_id"]
        # Check cache
        cached = _LATEST_METRICS_CACHE.get(inst_id) or _LATEST_METRICS_CACHE.get(reg)
        if cached:
            metrics_map[reg] = cached
        else:
            row = (
                db.query(ServerMetric)
                .filter((ServerMetric.region == reg) | (ServerMetric.server_id == inst_id))
                .order_by(ServerMetric.timestamp.desc())
                .first()
            )
            if row:
                metrics_map[reg] = {
                    "server_id": row.server_id,
                    "region": row.region,
                    "cpu_usage": row.cpu_usage,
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
            else:
                # Default baseline
                metrics_map[reg] = {
                    "server_id": inst_id,
                    "region": reg,
                    "cpu_usage": 15.0,
                    "ram_usage": 35.0,
                    "ram_used_gb": 0.35,
                    "ram_total_gb": prof["ram_total_gb"],
                    "storage_usage": 20.0,
                    "storage_used_gb": 6.0,
                    "storage_total_gb": prof["storage_total_gb"],
                    "network_in_mbps": 1.0,
                    "network_out_mbps": 1.5,
                    "power_watts": 8.5,
                }

    return metrics_map


@router.get("/servers")
def get_fleet_capacity_and_classification(db: Session = Depends(get_db)):
    """
    Returns complete capacity calculation, remaining margins, pressure score Pi,
    classification badge, and default workload slots for all 4 AWS regions.
    """
    metrics_map = _get_latest_metrics_for_all(db)
    servers_result: Dict[str, Any] = {}
    default_workload = {"cpu_cores": 0.5, "ram_gb": 0.25, "storage_gb": 1.0, "network_mbps": 5.0}

    for reg, prof in DEFAULT_SERVER_PROFILES.items():
        metrics = metrics_map.get(reg, {})
        cap = calculate_capacity(prof, metrics)
        cls_info = classify_server(metrics, cap)
        slots_info = calculate_workload_slots(cap, default_workload)

        servers_result[reg] = {
            **cap,
            "classification": cls_info,
            "workload_slots_default": slots_info,
        }

    return {
        "status": "success",
        "thresholds": DEFAULT_SAFE_THRESHOLDS,
        "servers": servers_result,
        "count": len(servers_result),
    }


@router.get("/summary")
def get_capacity_summary(db: Session = Depends(get_db)):
    """
    Returns fleet-wide capacity summary: server classification counts
    (Total, Balanced, Underutilized, Overloaded), average pressure Pi, and remaining headroom.
    """
    metrics_map = _get_latest_metrics_for_all(db)
    fleet_caps: Dict[str, Any] = {}
    for reg, prof in DEFAULT_SERVER_PROFILES.items():
        fleet_caps[reg] = calculate_capacity(prof, metrics_map.get(reg, {}))

    fleet_eval = classify_fleet(fleet_caps, metrics_map)

    total_cpu_rem = sum(c["remaining_safe_capacity"]["cpu_remaining_cores"] for c in fleet_caps.values())
    total_ram_rem = sum(c["remaining_safe_capacity"]["ram_remaining_gb"] for c in fleet_caps.values())
    total_storage_rem = sum(c["remaining_safe_capacity"]["storage_remaining_gb"] for c in fleet_caps.values())
    avg_pressure = sum(
        cls["capacity_pressure_score_pi"]
        for cls in fleet_eval["server_classifications"].values()
    ) / max(1, len(fleet_caps))

    return {
        "status": "success",
        "fleet_counts": fleet_eval["fleet_counts"],
        "fleet_pressure_avg": round(avg_pressure, 4),
        "total_remaining_headroom": {
            "cpu_cores": round(total_cpu_rem, 3),
            "ram_gb": round(total_ram_rem, 3),
            "storage_gb": round(total_storage_rem, 3),
        },
        "servers": fleet_eval["server_classifications"],
    }


@router.post("/evaluate-workload")
def evaluate_workload_admission(payload: WorkloadDemandPayload, db: Session = Depends(get_db)):
    """
    Evaluates whether a new workload can be safely admitted across the 4 regions.
    Computes N_max slots, identifies bottleneck resource for each server, and
    ranks feasible servers by lowest capacity pressure score Pi.
    """
    metrics_map = _get_latest_metrics_for_all(db)
    workload_dict = payload.dict()
    evaluations: List[Dict[str, Any]] = []

    for reg, prof in DEFAULT_SERVER_PROFILES.items():
        metrics = metrics_map.get(reg, {})
        cap = calculate_capacity(prof, metrics)
        cls_info = classify_server(metrics, cap)
        slots = calculate_workload_slots(cap, workload_dict)

        rem = cap["remaining_safe_capacity"]
        can_fit = (
            rem["cpu_remaining_cores"] >= payload.cpu_cores and
            rem["ram_remaining_gb"] >= payload.ram_gb and
            rem["storage_remaining_gb"] >= payload.storage_gb and
            rem["network_remaining_mbps"] >= payload.network_mbps and
            cls_info["can_accept_new_workloads"]
        )

        evaluations.append({
            "region": reg,
            "name": prof["name"],
            "server_id": prof["server_id"],
            "feasible": can_fit,
            "classification": cls_info["classification"],
            "badge": cls_info["badge"],
            "pressure_score_pi": cls_info["capacity_pressure_score_pi"],
            "bottleneck_resource": slots["bottleneck_resource"],
            "additional_slots_supported": slots["additional_workloads_supported"],
            "slots_breakdown": slots["slots_breakdown"],
            "remaining_after_allocation": {
                "cpu_cores": round(max(0.0, rem["cpu_remaining_cores"] - payload.cpu_cores), 3) if can_fit else rem["cpu_remaining_cores"],
                "ram_gb": round(max(0.0, rem["ram_remaining_gb"] - payload.ram_gb), 3) if can_fit else rem["ram_remaining_gb"],
                "storage_gb": round(max(0.0, rem["storage_remaining_gb"] - payload.storage_gb), 3) if can_fit else rem["storage_remaining_gb"],
            }
        })

    # Sort feasible servers by lowest capacity pressure score (best fit first)
    feasible_servers = [s for s in evaluations if s["feasible"]]
    infeasible_servers = [s for s in evaluations if not s["feasible"]]
    feasible_servers.sort(key=lambda s: s["pressure_score_pi"])

    return {
        "status": "success",
        "workload_demand": workload_dict,
        "feasible_count": len(feasible_servers),
        "infeasible_count": len(infeasible_servers),
        "recommended_destination": feasible_servers[0] if feasible_servers else None,
        "servers_ranking": feasible_servers + infeasible_servers,
    }
