"""
Phase 4 — Datacenter API Endpoints
=====================================
REST endpoints exposing the simulated data center for the dashboard.
"""

from fastapi import APIRouter, Query
from typing import Optional
from app.simulation.datacenter import get_datacenter
from app.simulation.power_model import compute_power, power_curve

router = APIRouter(prefix="/datacenter", tags=["Data Center (Phase 4)"])


@router.get("/snapshot")
def get_snapshot():
    """
    Current state of all 50 simulated servers.
    Returns cpu%, ram%, network%, power_watts, available capacity,
    and carbon_intensity for each server.
    """
    dc = get_datacenter()
    return {
        "servers": dc.snapshot(),
        "total": len(dc.snapshot()),
    }


@router.get("/summary")
def get_fleet_summary():
    """
    Fleet-level aggregate metrics:
    total power, avg utilization, weighted carbon intensity, by-region breakdown.
    """
    dc = get_datacenter()
    return dc.fleet_summary()


@router.get("/power-breakdown")
def get_power_breakdown():
    """
    Per-server power breakdown sorted by power consumption (highest first).
    Useful for identifying hot servers.
    """
    dc = get_datacenter()
    return dc.power_breakdown()


@router.get("/available")
def get_available_servers(
    cpu: float = Query(..., description="vCores required"),
    ram: float = Query(..., description="GB RAM required"),
    storage: float = Query(0.0, description="GB storage required"),
    network: float = Query(0.0, description="Gbps network required"),
):
    """
    Return servers with sufficient free capacity for the given requirements.
    Useful for pre-flight allocation checks.
    """
    dc = get_datacenter()
    available = dc.available_servers(cpu, ram, storage, network)
    return {
        "query": {"cpu": cpu, "ram": ram, "storage": storage, "network": network},
        "count": len(available),
        "servers": [sv.to_dict() for sv in available],
    }


@router.get("/power-model")
def compute_power_model(
    idle_w: float = Query(..., description="Idle power (Watts)"),
    max_w: float = Query(..., description="Max power (Watts)"),
    utilization: float = Query(..., description="CPU utilization (0–100)", ge=0, le=100),
    pue: float = Query(1.5, description="Power Usage Effectiveness", ge=1.0),
):
    """
    Compute P(u) = P_idle + (P_max - P_idle) × u for given parameters.
    Useful for the dashboard's power model calculator.

    Example:
        GET /api/v1/datacenter/power-model?idle_w=120&max_w=300&utilization=50&pue=1.4
        → { "server_power_w": 210.0, "datacenter_power_w": 294.0, ... }
    """
    reading = compute_power(idle_w, max_w, utilization, pue)
    return {
        "formula":            "P(u) = P_idle + (P_max - P_idle) × u",
        "inputs": {
            "idle_power_w":       idle_w,
            "max_power_w":        max_w,
            "utilization_pct":    utilization,
            "pue":                pue,
        },
        "result": {
            "server_power_w":     reading.server_power_w,
            "datacenter_power_w": reading.datacenter_power_w,
            "energy_per_hour_kwh":reading.energy_per_hour_kwh,
        },
        "interpretation": (
            f"At {utilization}% load, this server draws {reading.server_power_w}W "
            f"(IT equipment) or {reading.datacenter_power_w}W (including PUE={pue} overhead). "
            f"That is {reading.energy_per_hour_kwh * 1000:.1f} Wh per hour."
        ),
    }


@router.get("/power-curve")
def get_power_curve(
    idle_w: float = Query(..., description="Idle power (Watts)"),
    max_w: float = Query(..., description="Max power (Watts)"),
    pue: float = Query(1.0, description="PUE", ge=1.0),
):
    """
    Return a 11-point power curve table (0% → 100% in 10% steps).
    Used to render the power model chart in the dashboard.
    """
    return {
        "formula": "P(u) = P_idle + (P_max - P_idle) × u",
        "curve":   power_curve(idle_w, max_w, pue),
    }


@router.get("/servers/{server_name}")
def get_server_detail(server_name: str):
    """Get the current state of a single server by name."""
    dc = get_datacenter()
    sv = dc.get_server(server_name)
    if not sv:
        from fastapi import HTTPException
        raise HTTPException(404, detail=f"Server '{server_name}' not found")

    pr = sv.power_reading
    curve = power_curve(sv.idle_power, sv.max_power, sv.pue)
    return {
        "server": sv.to_dict(),
        "power_curve": curve,
        "energy_proportionality": round(1 - sv.idle_power / sv.max_power, 3),
        "formula_example": {
            "formula": "P(u) = P_idle + (P_max - P_idle) × u",
            "values":  f"P({sv.cpu_utilization:.0f}%) = {sv.idle_power} + "
                       f"({sv.max_power} - {sv.idle_power}) × {sv.cpu_utilization/100:.2f} "
                       f"= {pr.server_power_w:.1f} W",
        },
    }
