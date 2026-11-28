"""
Phase 5 — Cost API Router
==========================
Endpoints:
  POST  /api/v1/cost/estimate           — Estimate workload cost
  GET   /api/v1/cost/compare-regions    — Compare cost across regions
  GET   /api/v1/cost/assumptions        — List pricing assumption versions
  POST  /api/v1/cost/assumptions        — Create a new pricing assumption version
  PATCH /api/v1/cost/assumptions/{id}/activate — Make an assumption the active one
  GET   /api/v1/cost/estimates          — Paginated estimate history
  GET   /api/v1/cost/estimates/{id}     — Single estimate by ID
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.pricing import PricingAssumption, CostEstimate
from app.models.server import Server
from app.cost.engine import CostEngine, get_active_engine, save_estimate, DEFAULT_PRICING
from app.schemas.cost import (
    CostEstimateRequest, CostEstimateResponse,
    RegionCompareRequest, RegionCompareResponse, RegionCostRow,
    PricingAssumptionResponse, PricingAssumptionCreate,
    CostEstimateRecord, CostEstimateListResponse,
)

router = APIRouter(prefix="/cost", tags=["Cost Engine (Phase 5)"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ══════════════════════════════════════════════════════════════════════════════
# POST /cost/estimate
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/estimate", response_model=CostEstimateResponse, status_code=201)
def estimate_cost(request: CostEstimateRequest, db: Session = Depends(get_db)):
    """
    Estimate the cost of running a workload.

    If `server_id` is provided, the server's region is used for the
    regional multiplier. Otherwise, the `region` field is used.

    The estimate is persisted to `cost_estimates` (with `estimated=True`)
    unless `save=False` is passed.

    Example request body:
    ```json
    {
      "server_id": null,
      "cpu_required": 4,
      "ram_required": 8,
      "storage_required": 100,
      "network_required": 1.0,
      "runtime_hours": 2,
      "region": "ap-south-1"
    }
    ```
    """
    # Resolve region from server if server_id given
    region = request.region
    server_id = request.server_id

    if server_id:
        server = db.query(Server).filter(Server.id == server_id).first()
        if not server:
            raise HTTPException(404, detail=f"Server '{server_id}' not found")
        region = server.region

    # Load active pricing assumptions from DB
    engine = get_active_engine(db)

    # Calculate cost breakdown
    breakdown = engine.estimate(
        cpu_required=request.cpu_required,
        ram_required=request.ram_required,
        storage_required=request.storage_required,
        network_required=request.network_required,
        runtime_hours=request.runtime_hours,
        region=region,
    )

    # Persist the estimate
    estimate_id = None
    if request.save:
        # Ensure assumption_id points to a real DB record
        if not breakdown.assumption_id:
            # Use the default assumption from DB (or create it)
            active = (
                db.query(PricingAssumption)
                .filter(PricingAssumption.is_active == True)
                .first()
            )
            if active:
                breakdown.assumption_id = active.id

        record = save_estimate(
            db, breakdown,
            workload_id=request.workload_id,
            server_id=server_id,
        )
        db.commit()
        db.refresh(record)
        estimate_id = record.id

    # Build the response dict from breakdown
    resp_dict = breakdown.to_api_response()
    resp_dict["estimate_id"] = estimate_id

    return CostEstimateResponse(**resp_dict)


# ══════════════════════════════════════════════════════════════════════════════
# GET /cost/compare-regions
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/compare-regions", response_model=RegionCompareResponse)
def compare_regions(
    cpu: float = Query(..., gt=0, description="vCores required"),
    ram: float = Query(..., gt=0, description="GB RAM required"),
    storage: float = Query(..., ge=0, description="GB storage required"),
    network: float = Query(0.0, ge=0, description="GB network transfer"),
    runtime_hours: float = Query(..., gt=0, description="Workload runtime in hours"),
    db: Session = Depends(get_db),
):
    """
    Compare estimated cost across all configured regions for the same workload.

    Returns regions sorted cheapest to most expensive — directly answers RQ4.
    """
    engine = get_active_engine(db)
    results = engine.compare_regions(cpu, ram, storage, network, runtime_hours)

    if not results:
        raise HTTPException(500, detail="No regions configured in pricing assumptions")

    cheapest   = results[0]["region"]
    expensive  = results[-1]["region"]
    max_cost   = results[-1]["total_cost"]
    min_cost   = results[0]["total_cost"]
    savings    = round(max_cost - min_cost, 4)

    return RegionCompareResponse(
        cheapest_region=cheapest,
        most_expensive_region=expensive,
        savings_if_cheapest=savings,
        results=[RegionCostRow(**r) for r in results],
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /cost/assumptions
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/assumptions", response_model=list[PricingAssumptionResponse])
def list_assumptions(db: Session = Depends(get_db)):
    """List all pricing assumption versions (active + historical)."""
    return (
        db.query(PricingAssumption)
        .order_by(PricingAssumption.created_at.desc())
        .all()
    )


@router.get("/assumptions/active", response_model=PricingAssumptionResponse)
def get_active_assumption(db: Session = Depends(get_db)):
    """Get the currently active pricing assumption."""
    record = (
        db.query(PricingAssumption)
        .filter(PricingAssumption.is_active == True)
        .first()
    )
    if not record:
        raise HTTPException(404, detail="No active pricing assumption found. POST /cost/assumptions first.")
    return record


@router.post("/assumptions", response_model=PricingAssumptionResponse, status_code=201)
def create_assumption(payload: PricingAssumptionCreate, db: Session = Depends(get_db)):
    """
    Create a new pricing assumption version.
    The new version is set as active, and all previous versions are deactivated.
    """
    now = _now()
    # Deactivate all existing
    db.query(PricingAssumption).update({"is_active": False})
    db.flush()

    record = PricingAssumption(
        id=str(uuid.uuid4()),
        name=payload.name,
        version=payload.version,
        description=payload.description,
        currency=payload.currency,
        is_active=True,
        cpu_rate_per_core_hour=payload.cpu_rate_per_core_hour,
        ram_rate_per_gb_hour=payload.ram_rate_per_gb_hour,
        storage_rate_per_gb_hour=payload.storage_rate_per_gb_hour,
        network_rate_per_gb=payload.network_rate_per_gb,
        region_multipliers=payload.region_multipliers,
        created_at=now, updated_at=now,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.patch("/assumptions/{assumption_id}/activate",
              response_model=PricingAssumptionResponse)
def activate_assumption(assumption_id: str, db: Session = Depends(get_db)):
    """Activate a specific pricing assumption version (deactivates all others)."""
    record = db.query(PricingAssumption).filter(
        PricingAssumption.id == assumption_id
    ).first()
    if not record:
        raise HTTPException(404, detail=f"Pricing assumption '{assumption_id}' not found")

    db.query(PricingAssumption).update({"is_active": False})
    record.is_active = True
    record.updated_at = _now()
    db.commit()
    db.refresh(record)
    return record


# ══════════════════════════════════════════════════════════════════════════════
# GET /cost/estimates (history)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/estimates", response_model=CostEstimateListResponse)
def list_estimates(
    estimated_only: bool = Query(True, description="True = predicted; False = actual billed"),
    workload_id: Optional[str] = Query(None),
    server_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """
    Paginated history of all cost estimates (or actual billed costs).
    Filter by estimated=True (predictions) or estimated=False (actuals).
    """
    q = db.query(CostEstimate).filter(CostEstimate.estimated == estimated_only)
    if workload_id:
        q = q.filter(CostEstimate.workload_id == workload_id)
    if server_id:
        q = q.filter(CostEstimate.server_id == server_id)

    total = q.count()
    items = q.order_by(CostEstimate.created_at.desc()).offset(offset).limit(limit).all()
    return CostEstimateListResponse(total=total, items=items)


@router.get("/estimates/{estimate_id}", response_model=CostEstimateRecord)
def get_estimate(estimate_id: str, db: Session = Depends(get_db)):
    """Get a single cost estimate record by ID."""
    record = db.query(CostEstimate).filter(CostEstimate.id == estimate_id).first()
    if not record:
        raise HTTPException(404, detail=f"Cost estimate '{estimate_id}' not found")
    return record
