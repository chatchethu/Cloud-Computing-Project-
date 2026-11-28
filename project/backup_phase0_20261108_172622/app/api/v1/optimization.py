from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid, time

from app.database.session import get_db
from app.models import Workload, Server, WorkloadAllocation, OptimizationRun
from app.schemas.optimization import (
    OptimizationRequest, OptimizationResponse,
    AllocationResult, OptimizationRunResponse
)
from app.optimization.engine import (
    MultiObjectiveOptimizer, WorkloadInput, ServerInput
)

router = APIRouter(prefix="/optimize", tags=["Optimization"])


def _workload_to_input(wl: Workload) -> WorkloadInput:
    priority_map = {1: "Critical", 2: "High", 3: "Medium", 4: "Low", 5: "Lowest"}
    priority_str = priority_map.get(wl.priority, "Medium") if isinstance(wl.priority, int) else str(wl.priority)
    return WorkloadInput(
        id=wl.id, name=wl.workload_name,
        cpu_required=float(wl.cpu_required), ram_required=float(wl.ram_required),
        storage_required=float(wl.storage_required), network_required=float(wl.network_required),
        runtime_hours=wl.runtime_minutes / 60.0, priority=priority_str,
        sla_level=str(wl.sla_latency_ms), workload_type="generic",
        deadline=wl.deadline,
    )


def _server_to_input(sv: Server, usage_map: dict) -> ServerInput:
    # Introduce regional cost variance to create realistic Pareto trade-offs
    cost_map = {
        "ca-central-1": 0.15,   # Expensive but green
        "europe-west1": 0.08,   # Medium-expensive
        "eu-central-1": 0.05,   # Average
        "ap-south-1": 0.02,     # Cheap but dirty
        "ap-southeast-1": 0.03,
    }
    hourly_cost = cost_map.get(sv.region, 0.05)
    
    # Extract current real usage from map
    usage = usage_map.get(sv.id, {"cpu": 0.0, "ram": 0.0})
    
    return ServerInput(
        id=sv.id, name=sv.server_name, provider="Simulated",
        region=sv.region, instance_type="generic",
        cpu_capacity=float(sv.cpu_capacity), ram_capacity=float(sv.ram_capacity),
        storage_capacity=float(sv.storage_capacity), network_capacity=float(sv.network_capacity),
        cpu_utilization=float(usage["cpu"]), ram_utilization=float(usage["ram"]),
        idle_power=float(sv.idle_power), max_power=float(sv.max_power),
        pue=float(sv.pue), cost_per_hour=hourly_cost,
        electricity_price=0.1,
        carbon_intensity=None,  # Live carbon fetched separately
    )


@router.post("/run", response_model=OptimizationResponse, status_code=200)
def run_optimization(payload: OptimizationRequest, db: Session = Depends(get_db)):
    """
    Trigger the multi-objective optimization engine.
    Returns a ranked list of allocation recommendations.
    """
    # ── Load workloads ──────────────────────────────────────────────────────
    q = db.query(Workload).filter(Workload.status == "PENDING")
    if payload.workload_ids:
        q = q.filter(Workload.id.in_(payload.workload_ids))
    workloads = q.all()

    if not workloads:
        raise HTTPException(status_code=404, detail="No PENDING workloads found to optimize")

    # ── Load active servers ─────────────────────────────────────────────────
    servers = db.query(Server).filter(Server.status == "active").all()
    if not servers:
        raise HTTPException(status_code=404, detail="No active servers registered")

    # ── Create optimization run record ──────────────────────────────────────
    run_id = str(uuid.uuid4())
    weights = {
        "Balanced":       (0.25, 0.25, 0.25, 0.25),
        "CostOptimized":  (0.70, 0.10, 0.10, 0.10),
        "CarbonMinimized":(0.10, 0.20, 0.60, 0.10),
        "SLACritical":    (0.10, 0.10, 0.10, 0.70),
    }.get(payload.strategy, (payload.weight_cost, payload.weight_energy, payload.weight_carbon, payload.weight_sla))

    # ── Run optimizer ───────────────────────────────────────────────────────
    optimizer = MultiObjectiveOptimizer(
        strategy=payload.strategy,
        weight_cost=weights[0], weight_energy=weights[1],
        weight_carbon=weights[2], weight_sla=weights[3],
    )

    # Calculate real-time server utilization from RUNNING workloads
    running_workloads = db.query(Workload).filter(Workload.status == "running").all()
    usage_map = {}
    for rw in running_workloads:
        if rw.allocations:
            # Get the target server of the most recent allocation
            alloc = rw.allocations[-1]
            if alloc.server_id not in usage_map:
                usage_map[alloc.server_id] = {"cpu": 0.0, "ram": 0.0}
            usage_map[alloc.server_id]["cpu"] += rw.cpu_required
            usage_map[alloc.server_id]["ram"] += rw.ram_required

    wl_inputs = [_workload_to_input(w) for w in workloads]
    sv_inputs = [_server_to_input(s, usage_map) for s in servers]
    run_id = str(uuid.uuid4())
    result = optimizer.optimize(wl_inputs, sv_inputs, run_id=run_id)
    
    # ── Phase 11: Generate Pareto Frontier ──────────────────────────────────
    pareto_solutions = optimizer.generate_pareto_frontier(wl_inputs, sv_inputs)

    # ── Persist allocations (per-workload OptimizationRun & WorkloadAllocation)
    for ad in result.allocations:
        if not ad.feasible:
            continue
        
        # 1. Create OptimizationRun for this workload
        opt_run = OptimizationRun(
            workload_id=ad.workload_id,
            algorithm="greedy_weighted_sum",
            cost_weight=weights[0],
            energy_weight=weights[1],
            carbon_weight=weights[2],
            sla_weight=weights[3],
            objective_value=ad.objective_score,
            runtime_ms=result.solve_time_ms,
        )
        db.add(opt_run)
        db.flush() # flush to get opt_run.id
        
        # 2. Create Allocation
        alloc = WorkloadAllocation(
            id=str(uuid.uuid4()),
            workload_id=ad.workload_id,
            server_id=ad.server_id,
            allocation_time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            status="recommended",
            objective_value=ad.objective_score,
        )
        db.add(alloc)

        # 3. Update workload status to reflect allocation
        wl = next((w for w in workloads if w.id == ad.workload_id), None)
        if wl:
            wl.status = "running"

    db.commit()

    # ── Build response ──────────────────────────────────────────────────────
    allocation_results = [
        AllocationResult(
            workload_id=ad.workload_id, workload_name=ad.workload_name,
            server_id=ad.server_id,
            provider=ad.provider, region=ad.region,
            instance_type=ad.instance_type, instance_count=ad.instance_count,
            estimated_cost_usd=ad.estimated_cost_usd,
            estimated_energy_kwh=ad.estimated_energy_kwh,
            estimated_carbon_gco2e=ad.estimated_carbon_gco2e,
            objective_score=ad.objective_score, sla_risk=ad.sla_risk,
        )
        for ad in result.allocations
    ]

    return OptimizationResponse(
        run_id=run_id, strategy=payload.strategy,
        status="Completed", solve_time_ms=result.solve_time_ms,
        workload_count=len(workloads),
        total_cost_usd=result.total_cost_usd,
        total_energy_kwh=result.total_energy_kwh,
        total_carbon_gco2e=result.total_carbon_gco2e,
        sla_violations=result.sla_violations,
        allocations=allocation_results,
        pareto_solutions=pareto_solutions
    )


@router.get("/runs", response_model=List[OptimizationRunResponse])
def list_optimization_runs(
    skip: int = 0, limit: int = 20, db: Session = Depends(get_db)
):
    """List past optimization runs."""
    runs = db.query(OptimizationRun).order_by(
        OptimizationRun.created_at.desc()
    ).offset(skip).limit(limit).all()
    return runs


@router.get("/runs/{run_id}", response_model=OptimizationRunResponse)
def get_optimization_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return run
