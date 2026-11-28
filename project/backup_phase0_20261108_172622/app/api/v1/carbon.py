"""
Phase 7 — Carbon Intelligence API Router
==========================================
Extends the existing /carbon prefix with Phase 7 endpoints.
Registered as a separate router with tag "Carbon Intelligence (Phase 7)".

Endpoints:
  POST /api/v1/carbon/estimate           — Main Phase 7 estimation
  GET  /api/v1/carbon/compare-regions    — All 5 regions ranked by CO₂e
  GET  /api/v1/carbon/savings            — CO₂e savings: from_region → to_region
  GET  /api/v1/carbon/best-window        — Temporal optimizer (Radovanovic et al.)
  GET  /api/v1/carbon/optimal-placement  — Best (region, hour) out of 120 combos
  GET  /api/v1/carbon/estimates          — Paginated estimate history
  GET  /api/v1/carbon/estimates/{id}     — Single record
"""

from datetime import datetime, timezone
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.carbon_estimate import CarbonEstimate
from app.models.server import Server
from app.models.energy_estimate import EnergyEstimate
from app.carbon.intelligence import (
    CarbonIntelligence, CarbonResult, RegionCarbonRow,
    BestWindowResult, save_carbon_estimate, PROJECT_REGIONS,
)

router = APIRouter(prefix="/carbon", tags=["Carbon Intelligence (Phase 7)"])

_ci = CarbonIntelligence()   # module-level singleton — stateless


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ══════════════════════════════════════════════════════════════════════════════
# POST /carbon/estimate
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/estimate", status_code=201)
def estimate_carbon(
    energy_kwh: float = Query(..., gt=0, description="Facility energy (kWh)"),
    carbon_intensity: Optional[float] = Query(
        None, ge=0,
        description="Override intensity (gCO₂e/kWh). If omitted, region lookup is used."
    ),
    region: str = Query("default", description="Cloud region"),
    hour_of_day: Optional[float] = Query(
        None, ge=0, lt=24,
        description="Hour 0–23.99 for time-varying intensity (RQ2)"
    ),
    workload_id: Optional[str] = Query(None),
    server_id: Optional[str] = Query(None),
    save: bool = Query(True),
    db: Session = Depends(get_db),
):
    """
    Estimate carbon emissions from facility energy and grid intensity.

    **Phase 7 spec example:**
    ```
    GET /api/v1/carbon/estimate?energy_kwh=0.588&carbon_intensity=320&region=default
    ```
    → `{ "carbon_gco2e": 188.16, "carbon_kg": 0.18816, ... }`

    If `carbon_intensity` is omitted, the static regional average is used.
    If `hour_of_day` is provided, the diurnal-adjusted intensity is used (RQ2).
    """
    if carbon_intensity is not None:
        result = _ci.calculate(energy_kwh, carbon_intensity, region, hour_of_day, "manual")
    else:
        result = _ci.calculate_for_region(energy_kwh, region, hour_of_day)

    # Temporal optimization context
    window = _ci.find_best_window(energy_kwh, region)
    potential_saving = round(result.carbon_gco2 - window.best_carbon_gco2, 4)
    potential_pct = round(potential_saving / result.carbon_gco2 * 100, 2) if result.carbon_gco2 > 0 else 0.0

    estimate_id = None
    if save:
        record = save_carbon_estimate(
            db, result,
            workload_id=workload_id,
            server_id=server_id,
            temporal_optimized=False,
            best_hour=window.best_hour,
            potential_saving_gco2=potential_saving,
            potential_saving_pct=potential_pct,
        )
        db.commit()
        db.refresh(record)
        estimate_id = record.id

    resp = result.to_api_response()
    resp["estimate_id"] = estimate_id
    resp["temporal_context"] = {
        "best_hour":             window.best_hour,
        "best_intensity":        window.best_intensity_gco2_kwh,
        "best_carbon_gco2":      window.best_carbon_gco2,
        "potential_saving_gco2": potential_saving,
        "potential_saving_pct":  potential_pct,
        "recommendation": (
            f"Schedule at {int(window.best_hour):02d}:00 to save "
            f"{potential_saving:.2f} gCO₂e ({potential_pct:.1f}%)."
            if potential_saving > 0 else
            "Already running at the optimal carbon hour."
        ),
    }
    return resp


# ══════════════════════════════════════════════════════════════════════════════
# GET /carbon/compare-regions
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/compare-regions")
def compare_regions(
    energy_kwh: float = Query(..., gt=0, description="Facility energy (kWh)"),
    hour_of_day: Optional[float] = Query(
        None, ge=0, lt=24,
        description="Apply time-varying intensity at this hour (RQ2)"
    ),
):
    """
    Compare carbon emissions for the same workload across all 5 project regions.
    Returns regions sorted cleanest-first (lowest CO₂e first).

    Directly answers RQ4: *"What trade-offs exist between cost, energy and carbon?"*
    """
    rows = _ci.compare_regions(energy_kwh, hour_of_day)
    worst_co2 = rows[-1].carbon_gco2 if rows else 0

    return {
        "energy_kwh":         energy_kwh,
        "hour_of_day":        hour_of_day,
        "cleanest_region":    rows[0].region if rows else None,
        "dirtiest_region":    rows[-1].region if rows else None,
        "max_saving_gco2":    round(worst_co2 - rows[0].carbon_gco2, 4) if rows else 0,
        "max_saving_pct":     rows[0].vs_worst_saving_pct if rows else 0,
        "results": [
            {
                "rank":                       i + 1,
                "region":                     r.region,
                "carbon_intensity_gco2_kwh":  r.carbon_intensity_gco2_kwh,
                "carbon_gco2e":               r.carbon_gco2,
                "carbon_kg":                  r.carbon_kg,
                "saving_vs_worst_gco2":       r.vs_worst_saving_gco2,
                "saving_vs_worst_pct":        r.vs_worst_saving_pct,
            }
            for i, r in enumerate(rows)
        ],
    }


# ══════════════════════════════════════════════════════════════════════════════
# GET /carbon/savings
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/savings")
def carbon_savings(
    energy_kwh: float = Query(..., gt=0),
    from_region: str = Query(..., description="High-carbon source region"),
    to_region: str   = Query(..., description="Low-carbon target region"),
    hour_of_day: Optional[float] = Query(None, ge=0, lt=24),
):
    """
    Calculate CO₂e savings from moving a workload to a cleaner region.

    Example: ap-south-1 (708 gCO₂e/kWh) → europe-west1 (76 gCO₂e/kWh)
    saves up to 89% of carbon for the same workload.

    Supports RQ3: *"Can sustainability be improved without violating SLA?"*
    """
    return _ci.carbon_savings(energy_kwh, from_region, to_region, hour_of_day)


# ══════════════════════════════════════════════════════════════════════════════
# GET /carbon/best-window
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/best-window")
def best_carbon_window(
    energy_kwh: float = Query(..., gt=0, description="Facility energy (kWh)"),
    region:     str   = Query(..., description="Cloud region to optimize"),
    db: Session = Depends(get_db),
):
    """
    Find the hour of day with the lowest carbon intensity for a given region.

    Implements Radovanovic et al. (2023) temporal carbon-aware scheduling:
    *"Shift flexible workloads to the hours when the grid is cleanest."*

    Uses the Phase 3 carbon_intensity table (real diurnal data) when available,
    otherwise falls back to the analytical sinusoidal model.

    Answers RQ2: *"How does time-varying carbon intensity affect allocation?"*
    """
    window = _ci.find_best_window(energy_kwh, region, db)
    return {
        "region":                    window.region,
        "energy_kwh":                window.energy_kwh,
        "recommendation": {
            "best_hour":             window.best_hour,
            "best_hour_label":       f"{int(window.best_hour):02d}:00 UTC",
            "best_intensity_gco2_kwh":window.best_intensity_gco2_kwh,
            "best_carbon_gco2":      window.best_carbon_gco2,
        },
        "current": {
            "current_hour":          window.current_hour,
            "current_intensity_gco2_kwh": window.current_intensity_gco2_kwh,
            "current_carbon_gco2":   window.current_carbon_gco2,
            "saving_if_shifted_gco2":window.schedule_now_saving_gco2,
        },
        "worst": {
            "worst_hour":            window.worst_hour,
            "worst_intensity_gco2_kwh": window.worst_intensity_gco2_kwh,
            "worst_carbon_gco2":     window.worst_carbon_gco2,
        },
        "temporal_saving": {
            "saving_gco2":           window.temporal_saving_gco2,
            "saving_pct":            window.temporal_saving_pct,
            "interpretation":        (
                f"By scheduling at {int(window.best_hour):02d}:00 instead of "
                f"{int(window.worst_hour):02d}:00, you save "
                f"{window.temporal_saving_gco2:.2f} gCO₂e "
                f"({window.temporal_saving_pct:.1f}% reduction)."
            ),
        },
        "hourly_profile": window.hourly_profile,
        "reference": "Radovanovic et al. (2023). Carbon-Aware Computing for Datacenters. IEEE Trans. Power Systems.",
    }


# ══════════════════════════════════════════════════════════════════════════════
# GET /carbon/optimal-placement
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/optimal-placement")
def optimal_placement(
    energy_kwh: float = Query(..., gt=0, description="Facility energy (kWh)"),
):
    """
    Find the globally optimal (region, hour) combination out of 120 candidates
    (5 regions × 24 hours) for minimum carbon emissions.

    Answers RQ1: *"How can cloud resources be allocated while jointly considering
    cost, energy and carbon emissions?"*
    """
    return _ci.optimal_placement(energy_kwh)


# ══════════════════════════════════════════════════════════════════════════════
# GET /carbon/estimates  (history)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/estimates")
def list_estimates(
    estimated_only: bool = Query(True),
    region: Optional[str] = Query(None),
    workload_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Paginated history of carbon estimates."""
    q = db.query(CarbonEstimate).filter(CarbonEstimate.estimated == estimated_only)
    if region:
        q = q.filter(CarbonEstimate.region == region)
    if workload_id:
        q = q.filter(CarbonEstimate.workload_id == workload_id)
    total = q.count()
    items = q.order_by(CarbonEstimate.created_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id":                        r.id,
                "region":                    r.region,
                "energy_kwh":                r.energy_kwh,
                "carbon_intensity_gco2_kwh": r.carbon_intensity_gco2_kwh,
                "carbon_gco2":               r.carbon_gco2,
                "carbon_kg":                 r.carbon_kg,
                "temporal_optimized":        r.temporal_optimized,
                "potential_saving_gco2":     r.potential_saving_gco2,
                "estimated":                 r.estimated,
                "source":                    r.source,
                "created_at":                r.created_at,
            }
            for r in items
        ],
    }


@router.get("/estimates/{estimate_id}")
def get_estimate(estimate_id: str, db: Session = Depends(get_db)):
    r = db.query(CarbonEstimate).filter(CarbonEstimate.id == estimate_id).first()
    if not r:
        raise HTTPException(404, detail=f"Carbon estimate '{estimate_id}' not found")
    return r
