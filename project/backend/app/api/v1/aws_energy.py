"""
Phase 5 — AWS Energy Measurement & Estimation API Endpoints
============================================================
Exposes live power modeling, CloudWatch-driven fleet energy consumption,
and workload energy attribution with documented assumptions.
"""

from fastapi import APIRouter, HTTPException, Query, Body
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.aws.energy import (
    get_live_fleet_energy,
    estimate_workload_energy,
    estimate_instance_energy,
    POWER_MODEL_REGISTRY,
    set_eco_sleep_mode,
    ECO_SLEEP_CONFIG,
)
from app.aws.workloads import get_workload_history

router = APIRouter(prefix="/aws/energy", tags=["AWS Energy & Power Modeling"])


class EnergyEstimateRequest(BaseModel):
    cpu_percent: float = Field(..., ge=0.0, le=100.0, description="Average CPU utilization (0-100%)")
    runtime_hours: float = Field(..., ge=0.0, description="Runtime in hours")
    instance_type: str = Field(default="t3.micro", description="EC2 instance type")
    pue: Optional[float] = Field(default=None, ge=1.0, description="Optional PUE override")


@router.get("/fleet")
def get_fleet_energy(eco_sleep: Optional[bool] = Query(None, description="Dynamic workload consolidation & eco-sleep toggle")):
    """
    Returns live power and energy consumption across AWS EC2 regions
    calculated directly from real CloudWatch CPU utilization and SPECpower models.
    Supports dynamic workload consolidation and 0W Eco-Sleep standby.
    """
    try:
        return get_live_fleet_energy(eco_sleep=eco_sleep)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/eco-sleep/toggle")
def toggle_eco_sleep(enabled: bool = Query(..., description="Enable/disable dynamic workload consolidation")):
    """
    Toggle dynamic workload consolidation and eco-sleep power-down.
    When enabled, idle nodes transition to 0W STANDBY (ECO-SLEEP), saving power and cost.
    """
    cfg = set_eco_sleep_mode(enabled)
    return {"status": "success", "eco_sleep_enabled": cfg["enabled"], "config": cfg}


@router.get("/eco-sleep/status")
def get_eco_sleep_status():
    """Returns the current dynamic workload consolidation status and target node profile."""
    return ECO_SLEEP_CONFIG


@router.get("/models")
def get_power_models():
    """
    Returns the documented hardware power model registry and assumptions.
    """
    return {
        "status": "Documented",
        "power_models": POWER_MODEL_REGISTRY,
    }


@router.post("/estimate")
def calculate_custom_energy(req: EnergyEstimateRequest):
    """
    Calculate modeled IT and facility energy for specified parameters.
    """
    try:
        return estimate_instance_energy(
            cpu_percent=req.cpu_percent,
            runtime_hours=req.runtime_hours,
            instance_type=req.instance_type,
            pue_override=req.pue,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/workloads")
def get_workloads_with_energy(limit: int = Query(20, ge=1, le=100)):
    """
    Retrieves real completed workloads from Hyderabad's workload_history.db
    and enriches each record with modeled IT and facility energy consumption.
    """
    try:
        history = get_workload_history(limit=limit)
        workloads = history.get("workloads", [])
        enriched = []
        for w in workloads:
            energy_info = estimate_workload_energy(w)
            enriched.append({
                **w,
                "energy_estimate": energy_info,
            })
        return {
            "status": "Calculated",
            "count": len(enriched),
            "workloads": enriched,
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.get("/eco-sleep/solver")
def get_eco_sleep_solver_breakdown():
    """
    Returns the real-time multi-objective mathematical ranking of all 4 AWS nodes
    evaluating carbon avoided, idle power penalty, and CloudWatch CPU burden.
    """
    from app.aws.cloudwatch import get_all_metrics
    from app.aws.energy import evaluate_fleet_consolidation_candidates
    try:
        metrics = get_all_metrics()
        return evaluate_fleet_consolidation_candidates(metrics)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/eco-sleep/resume")
def resume_eco_sleep():
    """
    Clears any auto-wake state overrides and resumes 0W Eco-Sleep consolidation immediately.
    """
    from app.aws.energy import clear_auto_wake, set_eco_sleep_mode, get_live_fleet_energy
    clear_auto_wake()
    set_eco_sleep_mode(True)
    return {
        "status": "success",
        "message": "Eco-Sleep consolidation resumed. Redundant idle node placed back into 0W sleep.",
        "fleet_energy": get_live_fleet_energy(eco_sleep=True)
    }
