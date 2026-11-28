"""
Phase 6 — Energy API Router
=============================
Endpoints:
  POST  /api/v1/energy/estimate          — Estimate energy (exact Phase 6 spec)
  GET   /api/v1/energy/pue-comparison    — Compare facility energy across PUE values
  GET   /api/v1/energy/fleet             — Fleet-wide total energy estimate
  GET   /api/v1/energy/estimates         — Paginated estimate history
  GET   /api/v1/energy/estimates/{id}    — Single estimate by ID
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.energy_estimate import EnergyEstimate
from app.models.server import Server
from app.energy.engine import (
    EnergyEngine, EnergyBreakdown, save_energy_estimate,
    DEFAULT_PUE_BY_REGION, TIER_POWER_DEFAULTS,
)
from app.schemas.energy import (
    EnergyEstimateRequest, EnergyEstimateResponse,
    PowerModelDetail, EnergyModelDetail,
    PUEComparisonResponse, PUEComparisonRow,
    FleetEnergyResponse, FleetEnergyServerRow,
    EnergyEstimateRecord, EnergyEstimateListResponse,
)

router = APIRouter(prefix="/energy", tags=["Energy Engine (Phase 6)"])


def _build_engine_from_request(
    request: EnergyEstimateRequest,
    db: Session,
) -> tuple[EnergyEngine, float, Optional[str]]:
    """
    Resolve engine parameters from the request.
    Returns (engine, utilization_percent, server_id).
    """
    server_id = request.server_id
    region = request.region
    pue_override = request.pue

    # Load from DB server if server_id given
    if server_id:
        server = db.query(Server).filter(Server.id == server_id).first()
        if not server:
            raise HTTPException(404, detail=f"Server '{server_id}' not found")
        engine = EnergyEngine.from_server(server)
        region = server.region

        # Estimate utilization from cpu_required if utilization not explicit
        if request.utilization_percent is not None:
            utilization = request.utilization_percent
        elif request.cpu_required is not None:
            utilization = engine.estimate_utilization(
                request.cpu_required, server.cpu_capacity
            )
        else:
            utilization = 50.0  # assume midpoint if no info given
    else:
        # Build from explicit fields or defaults
        idle = request.idle_power_w or 120.0
        max_p = request.max_power_w or 300.0
        pue_default = DEFAULT_PUE_BY_REGION.get(region, DEFAULT_PUE_BY_REGION["default"])
        engine = EnergyEngine(
            idle_power_w=idle,
            max_power_w=max_p,
            default_pue=pue_override or pue_default,
            region=region,
        )
        utilization = request.utilization_percent if request.utilization_percent is not None else 50.0

    if pue_override is not None:
        engine.default_pue = pue_override

    return engine, utilization, server_id


def _breakdown_to_response(
    breakdown: EnergyBreakdown,
    estimate_id: Optional[str] = None,
) -> EnergyEstimateResponse:
    """Convert EnergyBreakdown → EnergyEstimateResponse."""
    resp = breakdown.to_api_response()
    return EnergyEstimateResponse(
        estimate_id=estimate_id,
        it_energy_kwh=resp["it_energy_kwh"],
        pue=resp["pue"],
        facility_energy_kwh=resp["facility_energy_kwh"],
        estimated=resp["estimated"],
        power_model=PowerModelDetail(**resp["power_model"]),
        energy_model=EnergyModelDetail(**resp["energy_model"]),
        region=resp["region"],
        source=resp["source"],
    )


# ══════════════════════════════════════════════════════════════════════════════
# POST /energy/estimate
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/estimate", response_model=EnergyEstimateResponse, status_code=201)
def estimate_energy(request: EnergyEstimateRequest, db: Session = Depends(get_db)):
    """
    Estimate energy consumption for a workload.

    **Input Mode A — Explicit power (spec example):**
    ```json
    { "power_w": 210, "runtime_hours": 2, "pue": 1.4 }
    ```
    → `it_energy_kwh = 0.42`, `facility_energy_kwh = 0.588`

    **Input Mode B — Power model (P(u) = P_idle + (P_max - P_idle) × u):**
    ```json
    { "idle_power_w": 120, "max_power_w": 300, "utilization_percent": 50,
      "runtime_hours": 2, "pue": 1.4 }
    ```
    → same result: `it_energy_kwh = 0.42`, `facility_energy_kwh = 0.588`

    **Input Mode C — From server ID:**
    ```json
    { "server_id": "...", "cpu_required": 4, "runtime_hours": 2 }
    ```
    → uses server's idle_power, max_power, pue, region from DB
    """
    engine, utilization, server_id = _build_engine_from_request(request, db)

    # Mode A: explicit power_w → bypass P(u) model
    if request.power_w is not None:
        breakdown = engine.estimate_from_power(
            power_w=request.power_w,
            runtime_hours=request.runtime_hours,
            pue=request.pue,
            region=request.region if not server_id else engine.region,
            server_id=server_id,
            workload_id=request.workload_id,
        )
    else:
        # Mode B/C: use P(u) model
        breakdown = engine.estimate(
            utilization_percent=utilization,
            runtime_hours=request.runtime_hours,
            server_id=server_id,
            workload_id=request.workload_id,
        )

    # Persist
    estimate_id = None
    if request.save:
        record = save_energy_estimate(db, breakdown)
        db.commit()
        db.refresh(record)
        estimate_id = record.id

    return _breakdown_to_response(breakdown, estimate_id)


# ══════════════════════════════════════════════════════════════════════════════
# GET /energy/pue-comparison
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/pue-comparison", response_model=PUEComparisonResponse)
def compare_pue(
    power_w: float = Query(..., gt=0, description="IT equipment power (Watts)"),
    runtime_hours: float = Query(..., gt=0, description="Duration (hours)"),
    db: Session = Depends(get_db),
):
    """
    Compare facility energy consumption across a range of PUE values (1.0–2.0).

    Answers: *"How much energy would we save by moving to a PUE=1.1 data center?"*

    This is directly relevant to RQ3 (sustainability without SLA violation).
    """
    engine = EnergyEngine(idle_power_w=power_w, max_power_w=power_w * 2 or power_w + 1)
    scenarios = engine.compare_pue_scenarios(
        utilization_percent=50,
        runtime_hours=runtime_hours,
        pue_values=[1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 2.0],
    )

    it_energy = (power_w * runtime_hours) / 1000.0

    # Override it_energy_kwh with the correct value (engine uses model, so recalc directly)
    for s in scenarios:
        s["it_energy_kwh"] = round(it_energy, 6)
        s["facility_energy_kwh"] = round(it_energy * s["pue"], 6)
        s["overhead_kwh"] = round(it_energy * (s["pue"] - 1.0), 6)

    best  = min(scenarios, key=lambda x: x["facility_energy_kwh"])
    worst = max(scenarios, key=lambda x: x["facility_energy_kwh"])
    savings = round(worst["facility_energy_kwh"] - best["facility_energy_kwh"], 6)
    savings_pct = round(savings / worst["facility_energy_kwh"] * 100, 2) if worst["facility_energy_kwh"] > 0 else 0

    return PUEComparisonResponse(
        it_energy_kwh=round(it_energy, 6),
        best_pue=best["pue"],
        worst_pue=worst["pue"],
        max_savings_kwh=savings,
        max_savings_pct=savings_pct,
        scenarios=[PUEComparisonRow(**s) for s in scenarios],
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /energy/fleet
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/fleet", response_model=FleetEnergyResponse)
def fleet_energy(
    utilization_pct: float = Query(50.0, ge=0, le=100),
    runtime_hours: float = Query(..., gt=0),
    region: Optional[str] = Query(None, description="Filter by region"),
    db: Session = Depends(get_db),
):
    """
    Compute total energy for the entire simulated fleet (or a regional subset).
    """
    q = db.query(Server).filter(Server.status == "active")
    if region:
        q = q.filter(Server.region == region)
    servers = q.all()

    if not servers:
        raise HTTPException(404, detail="No active servers found")

    server_dicts = [
        {
            "server_name": sv.server_name,
            "region":      sv.region,
            "idle_power":  sv.idle_power,
            "max_power":   sv.max_power,
            "pue":         sv.pue,
        }
        for sv in servers
    ]

    engine = EnergyEngine()
    result = engine.fleet_energy(server_dicts, utilization_pct, runtime_hours)

    return FleetEnergyResponse(
        total_it_kwh=result["total_it_kwh"],
        total_facility_kwh=result["total_facility_kwh"],
        server_count=result["server_count"],
        utilization_pct=utilization_pct,
        runtime_hours=runtime_hours,
        per_server=[FleetEnergyServerRow(**sv) for sv in result["per_server"]],
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /energy/estimates
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/estimates", response_model=EnergyEstimateListResponse)
def list_estimates(
    estimated_only: bool = Query(True),
    workload_id: Optional[str] = Query(None),
    server_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Paginated history of energy estimates (model predictions or sensor readings)."""
    q = db.query(EnergyEstimate).filter(EnergyEstimate.estimated == estimated_only)
    if workload_id:
        q = q.filter(EnergyEstimate.workload_id == workload_id)
    if server_id:
        q = q.filter(EnergyEstimate.server_id == server_id)
    total = q.count()
    items = q.order_by(EnergyEstimate.created_at.desc()).offset(offset).limit(limit).all()
    return EnergyEstimateListResponse(total=total, items=items)


@router.get("/estimates/{estimate_id}", response_model=EnergyEstimateRecord)
def get_estimate(estimate_id: str, db: Session = Depends(get_db)):
    """Get a single energy estimate record by ID."""
    record = db.query(EnergyEstimate).filter(EnergyEstimate.id == estimate_id).first()
    if not record:
        raise HTTPException(404, detail=f"Energy estimate '{estimate_id}' not found")
    return record
