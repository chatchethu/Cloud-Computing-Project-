"""
Cross-Region Orchestrator API — Phase 3/5
==========================================
Endpoints:
  POST /crossregion/dispatch     — Route a task through the Global Green Orchestrator
  POST /crossregion/release      — Release a task's resources
  GET  /crossregion/status       — Per-region utilisation snapshots
  GET  /crossregion/stats        — Phase 5 aggregate metrics
  GET  /crossregion/history      — Last N dispatch decisions
  POST /crossregion/simulate     — Run the 4 canonical test cases
  POST /crossregion/reset        — Reset state (testing / demo)
"""

import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.crossregion.models import Task
from app.crossregion.orchestrator_state import get_orchestrator
from app.crossregion.config import DEFAULT_PRIMARY_REGION, CROSSREGION_CONFIG

router = APIRouter(prefix="/crossregion", tags=["Cross-Region Orchestrator"])


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class DispatchRequest(BaseModel):
    task_id: Optional[str] = Field(None, description="Unique task ID; auto-generated if omitted")
    req_vcpu: float = Field(..., ge=0.1, le=16.0, description="vCPUs required")
    req_ram: float = Field(..., ge=0.1, le=64.0, description="GB RAM required")
    exec_time_ms: float = Field(..., ge=10.0, le=300_000.0, description="Estimated execution time (ms)")
    sla_limit_ms: float = Field(..., ge=50.0, le=600_000.0, description="Maximum end-to-end latency (ms)")
    primary_region: str = Field(DEFAULT_PRIMARY_REGION, description="AWS region code for primary placement")


class ReleaseRequest(BaseModel):
    task_id: str
    region: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/dispatch")
def dispatch_task(req: DispatchRequest):
    """
    Route a task through the Global Green Orchestrator.

    Algorithm:
      1. Try primary region (lowest delta-power server, 80% green cap enforced)
      2. If full → migrate to greenest backup region (carbon_score = Δwatts × gCO₂/kWh)
      3. If all regions full or SLA impossible → DROPPED
    """
    if req.primary_region not in CROSSREGION_CONFIG:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown region: {req.primary_region}. "
                   f"Valid regions: {list(CROSSREGION_CONFIG.keys())}",
        )

    task_id = req.task_id or f"T-{uuid.uuid4().hex[:8].upper()}"
    task = Task(
        task_id=task_id,
        req_vcpu=req.req_vcpu,
        req_ram=req.req_ram,
        exec_time_ms=req.exec_time_ms,
        sla_limit_ms=req.sla_limit_ms,
    )

    orch = get_orchestrator()
    result = orch.dispatch_task(task, primary_region=req.primary_region)
    res_dict = result.to_dict()

    # Sync with live GreenCloud OS database and Eco-Sleep subsystem
    if result.status in ("LOCAL", "MIGRATED") and result.placed_region:
        from datetime import datetime, timezone
        from app.aws.workloads import _record_workload_in_local_db
        from app.aws.inventory import TARGET_INSTANCES
        from app.aws.energy import register_auto_wake_event, ECO_SLEEP_CONFIG

        loc_name = TARGET_INSTANCES.get(result.placed_region, {}).get("location", result.placed_region)
        now_iso = datetime.now(timezone.utc).isoformat()
        target_inst = result.placed_instance or TARGET_INSTANCES.get(result.placed_region, {}).get("instance_id", "i-live")

        # If Mumbai was in 0W Eco-Sleep Standby, trigger auto-wake event
        if result.placed_region == "ap-south-1" and ECO_SLEEP_CONFIG.get("enabled"):
            register_auto_wake_event("ap-south-1", target_inst, task_id)
            res_dict["auto_wake_triggered"] = True
            res_dict["wake_message"] = f"⚡ Live Auto-Wake: Mumbai ({target_inst}) woken from Eco-Sleep to execute {task_id}."

        try:
            custom_name = f"CrossRegion-{loc_name}-{result.status}-{task_id}"
            _record_workload_in_local_db(
                w_id=task_id,
                region=result.placed_region,
                instance_id=target_inst,
                iterations=int(req.exec_time_ms * 1000),
                worker_ms=req.exec_time_ms,
                router_ms=req.exec_time_ms + result.network_delay_ms,
                timestamp=now_iso,
                cpu_required=req.req_vcpu,
                ram_required=req.req_ram,
                custom_name=custom_name,
            )
            res_dict["persisted_to_db"] = True
        except Exception as e:
            res_dict["persisted_to_db"] = False

    return res_dict


@router.post("/release")
def release_task(req: ReleaseRequest):
    """Release resources used by a completed task."""
    orch = get_orchestrator()
    released = orch.release_task(req.task_id, req.region)
    if not released:
        raise HTTPException(
            status_code=404,
            detail=f"Task '{req.task_id}' not found in region '{req.region}'",
        )
    return {"released": True, "task_id": req.task_id, "region": req.region}


@router.get("/status")
def get_status():
    """
    Returns per-region utilisation snapshots:
    used vCPU, used RAM, CPU%, RAM%, eco-sleep status, green-cap status.

    NOTE: `is_sleeping` reflects the real system-level Eco-Sleep managed by the
    CloudWatch-backed energy module (ECO_SLEEP_CONFIG), NOT whether the in-memory
    orchestrator model currently has tasks assigned. This ensures all pages show
    the same consistent eco-sleep state.
    """
    from app.aws.energy import ECO_SLEEP_CONFIG

    orch = get_orchestrator()
    regions = orch.get_status()

    # Merge real eco-sleep state from CloudWatch-backed ECO_SLEEP_CONFIG
    # so this endpoint agrees with /api/v1/aws/energy/fleet on which node is in eco-sleep.
    real_eco_sleep_enabled = ECO_SLEEP_CONFIG.get("enabled", True)
    real_eco_sleep_region = ECO_SLEEP_CONFIG.get("target_region", "ap-south-1")
    real_eco_sleep_instance = ECO_SLEEP_CONFIG.get("target_instance_id", "i-01f1e67c6e1719f60")

    for region_data in regions:
        for inst in region_data.get("instances", []):
            # Determine real eco-sleep state: only the CloudWatch-selected target sleeps
            is_real_eco_sleep = (
                real_eco_sleep_enabled
                and (
                    region_data["region"] == real_eco_sleep_region
                    or inst["instance_id"] == real_eco_sleep_instance
                )
            )
            # Expose both: real eco-sleep (system-level) and orchestrator task state
            inst["is_eco_sleep"] = is_real_eco_sleep          # real CloudWatch eco-sleep
            inst["has_active_tasks"] = inst["active_task_count"] > 0  # orchestrator-level
            # Override is_sleeping to reflect REAL eco-sleep (consistent with energy/fleet)
            inst["is_sleeping"] = is_real_eco_sleep

        # Update region-level sleeping count
        region_data["sleeping_count"] = sum(
            1 for inst in region_data.get("instances", []) if inst.get("is_sleeping", False)
        )

    return {"regions": regions, "eco_sleep_target_region": real_eco_sleep_region}


@router.get("/region-summary")
def get_region_summary():
    """
    Unified Region Summary — combines:
    1. Live Cross-Region Orchestrator capacity (used_vcpu, avail_vcpu, 80% green cap)
    2. Real workload counts from greencloud.db (how many workloads each region has executed)

    This is the single source of truth for:
      - Total workloads taken per region
      - Current space left per region
      - Overall fleet utilization
    """
    from app.aws.energy import ECO_SLEEP_CONFIG
    from datetime import datetime, timezone

    orch = get_orchestrator()
    regions = orch.get_status()

    # Real workload counts from greencloud.db
    workload_counts: dict = {}
    try:
        from app.database.session import SessionLocal
        from app.models import Workload, WorkloadAllocation
        db = SessionLocal()
        allocs = db.query(WorkloadAllocation).all()
        for alloc in allocs:
            # Match instance_id -> region via orchestrator
            for reg_data in regions:
                for inst in reg_data.get("instances", []):
                    if inst["instance_id"] == alloc.server_id:
                        region_code = reg_data["region"]
                        workload_counts[region_code] = workload_counts.get(region_code, 0) + 1
        db.close()
    except Exception as e:
        pass  # graceful fallback: 0 counts

    # Also count from crossregion dispatch history
    cr_history = orch.get_history(limit=50)
    cr_counts: dict = {}
    for h in cr_history:
        pr = h.get("placed_region")
        if pr:
            cr_counts[pr] = cr_counts.get(pr, 0) + 1

    real_eco_sleep_region = ECO_SLEEP_CONFIG.get("target_region", "ap-south-1")
    real_eco_sleep_enabled = ECO_SLEEP_CONFIG.get("enabled", True)

    summary = []
    for reg_data in regions:
        region_code = reg_data["region"]
        cfg = CROSSREGION_CONFIG.get(region_code, {})
        inst = reg_data["instances"][0] if reg_data.get("instances") else {}

        is_eco_sleep = real_eco_sleep_enabled and region_code == real_eco_sleep_region

        db_workload_count = workload_counts.get(region_code, 0)
        cr_workload_count = cr_counts.get(region_code, 0)
        total_workloads = db_workload_count + cr_workload_count

        max_vcpu = inst.get("max_vcpu", 2.0)
        used_vcpu = inst.get("used_vcpu", 0.0)
        avail_vcpu = inst.get("avail_vcpu", max_vcpu * 0.8)
        green_cap_vcpu = max_vcpu * 0.8

        summary.append({
            "region": region_code,
            "name": cfg.get("name", region_code),
            "carbon_gco2_kwh": cfg.get("carbon_gco2_kwh", 0),
            "instance_id": inst.get("instance_id", ""),
            "instance_type": cfg.get("instance_type", "t3.micro"),
            # Capacity
            "max_vcpu": max_vcpu,
            "green_cap_vcpu": round(green_cap_vcpu, 2),
            "used_vcpu": round(used_vcpu, 3),
            "avail_vcpu": round(avail_vcpu, 3),
            "cpu_utilization_pct": inst.get("cpu_utilization_pct", 0.0),
            "is_green_capped": inst.get("is_green_capped", False),
            "max_ram_gb": inst.get("max_ram", 1.0),
            "used_ram_gb": round(inst.get("used_ram", 0.0), 3),
            "avail_ram_gb": round(inst.get("avail_ram", 0.8), 3),
            # Workload counts
            "db_workload_count": db_workload_count,
            "cr_workload_count": cr_workload_count,
            "total_workloads_taken": total_workloads,
            "active_task_count": inst.get("active_task_count", 0),
            # Eco-sleep
            "is_eco_sleep": is_eco_sleep,
            "is_sleeping": is_eco_sleep,
            # Power
            "current_power_w": inst.get("current_power_w", 0.0),
        })

    total_workloads_fleet = sum(r["total_workloads_taken"] for r in summary)
    return {
        "summary": summary,
        "total_workloads_fleet": total_workloads_fleet,
        "eco_sleep_target_region": real_eco_sleep_region,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/stats")
def get_stats():
    """
    Returns Phase 5 aggregate metrics:
    - local_count, migrated_count, dropped_count
    - local_ratio_pct, migrated_ratio_pct
    - carbon_saved_gco2
    - sla_violation_reduction_pct
    - avg_utilization_pct
    """
    orch = get_orchestrator()
    return orch.get_stats()


@router.get("/history")
def get_history(limit: int = 20):
    """Return the last N dispatch decisions (default 20)."""
    orch = get_orchestrator()
    return {"history": orch.get_history(limit=min(limit, 50))}


@router.post("/simulate")
def simulate_phase4():
    """
    Run the 4 canonical Phase 4 test cases from the Implementation Plan:

    Benchmark Setup:
      - ap-south-1 (Mumbai): 450 gCO₂/kWh, t3.xlarge (4 vCPUs, 16 GB, 40W/160W)
      - ap-southeast-1 (Singapore): 380 gCO₂/kWh, m5.2xlarge (8 vCPUs, 32 GB, 70W/280W), +65ms delay
      - eu-north-1 (Stockholm): 20 gCO₂/kWh, m5.2xlarge (8 vCPUs, 32 GB, 70W/280W), +145ms delay

    Test 1 (Normal Load): T1 (3 vCPU, 10 GB) fits in Mumbai -> LOCAL
    Test 2 (Green Migration): Mumbai full -> T2 (loose SLA 350ms) migrates to Stockholm (20 gCO₂)
    Test 3 (SLA-Aware Failover): T3 (strict SLA 200ms) skips Stockholm (265ms), migrates to Singapore (185ms)
    Test 4 (Space Release): Release T1 -> Mumbai frees space -> T4 stays LOCAL
    """
    from app.crossregion.models import AWSInstance, Task
    from app.crossregion.region_controller import RegionController
    from app.crossregion.global_orchestrator import GlobalGreenOrchestrator

    # 1. Setup Canonical Benchmark Regions
    mumbai = RegionController("ap-south-1", carbon_intensity=450)
    mumbai.add_instance(AWSInstance("i-mum-01", "t3.xlarge", 4.0, 16.0, 40.0, 160.0))

    singapore = RegionController("ap-southeast-1", carbon_intensity=380)
    singapore.add_instance(AWSInstance("i-sg-01", "m5.2xlarge", 8.0, 32.0, 70.0, 280.0))

    stockholm = RegionController("eu-north-1", carbon_intensity=20)
    stockholm.add_instance(AWSInstance("i-eu-01", "m5.2xlarge", 8.0, 32.0, 70.0, 280.0))

    # 2. Register with Global Green Orchestrator
    sim = GlobalGreenOrchestrator()
    sim.register_region(mumbai)
    sim.register_region(singapore)
    sim.register_region(stockholm)

    results = []

    # Test 1 (Normal Load): 3 vCPU on t3.xlarge (cap = 4 * 0.8 = 3.2 vCPU) -> Fits Mumbai
    t1 = Task("T1", req_vcpu=3.0, req_ram=10.0, exec_time_ms=100, sla_limit_ms=300)
    r1 = sim.dispatch_task(t1, primary_region="ap-south-1")
    results.append({
        "test": "Test 1: Normal Load (Fits Local Green Cap)",
        "expected": "LOCAL in ap-south-1 (Mumbai)",
        "passed": r1.status == "LOCAL" and r1.placed_region == "ap-south-1",
        "description": "Small task stays in Mumbai. Avail vCPU decreases from 3.2 to 0.2 under 80% cap.",
        **r1.to_dict(),
    })

    # Test 2 (Green Migration): Mumbai full (0.2 vCPU left) -> Loose SLA 350ms -> Stockholm (265ms total, 20 gCO₂)
    t2 = Task("T2", req_vcpu=2.0, req_ram=8.0, exec_time_ms=120, sla_limit_ms=350)
    r2 = sim.dispatch_task(t2, primary_region="ap-south-1")
    results.append({
        "test": "Test 2: Green Migration (Carbon-Aware Failover)",
        "expected": "MIGRATED to eu-north-1 (Stockholm)",
        "passed": r2.status == "MIGRATED" and r2.placed_region == "eu-north-1",
        "description": "Mumbai full -> migrates to Stockholm for ultra-low carbon (20 gCO₂/kWh) within SLA (265ms <= 350ms).",
        **r2.to_dict(),
    })

    # Test 3 (SLA-Aware Failover): Mumbai full -> Strict SLA 200ms -> Skips Stockholm (265ms > 200ms), picks Singapore (185ms)
    t3 = Task("T3", req_vcpu=2.0, req_ram=8.0, exec_time_ms=120, sla_limit_ms=200)
    r3 = sim.dispatch_task(t3, primary_region="ap-south-1")
    results.append({
        "test": "Test 3: SLA-Aware Failover (Latency Guard)",
        "expected": "MIGRATED to ap-southeast-1 (Singapore)",
        "passed": r3.status == "MIGRATED" and r3.placed_region == "ap-southeast-1",
        "description": "Stockholm network latency (145ms + 120ms = 265ms) violates 200ms SLA. Fails over to Singapore (65ms + 120ms = 185ms).",
        **r3.to_dict(),
    })

    # Test 4 (Space Release): Release T1 from Mumbai -> Mumbai frees 3 vCPU -> accepts new local task T4
    released = sim.release_task("T1", "ap-south-1")
    t4 = Task("T4", req_vcpu=2.0, req_ram=8.0, exec_time_ms=100, sla_limit_ms=300)
    r4 = sim.dispatch_task(t4, primary_region="ap-south-1")
    results.append({
        "test": "Test 4: Space Release & Recovery",
        "expected": "LOCAL in ap-south-1 (Mumbai)",
        "passed": released and r4.status == "LOCAL" and r4.placed_region == "ap-south-1",
        "description": "Releasing T1 frees 3 vCPU in Mumbai. Next incoming task is successfully scheduled locally.",
        **r4.to_dict(),
    })

    passed_count = sum(1 for r in results if r.get("passed"))
    return {
        "simulation": "Phase 4 — Canonical 4 Test Cases",
        "passed": passed_count,
        "total": len(results),
        "all_passed": passed_count == len(results),
        "results": results,
        "final_stats": sim.get_stats(),
    }


@router.post("/reset")
def reset_orchestrator():
    """Reset live orchestrator state — clears all allocations and stats. Use for demos/testing."""
    orch = get_orchestrator()
    orch.reset()
    return {"reset": True, "message": "All allocations cleared, stats zeroed, instances in eco-sleep"}
