"""
Phase 3 — AWS Workload Execution API Endpoints
================================================
Endpoints allowing the GreenCloud OS UI & backend to trigger real workload executions
on Hyderabad, Mumbai, and Frankfurt, as well as fetch genuine historical executions.
"""

from fastapi import APIRouter, HTTPException, Query, Body
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.aws.workloads import (
    execute_workload_on_worker,
    route_workload_via_router,
    get_workload_history,
)
from app.aws.inventory import TARGET_INSTANCES

router = APIRouter(prefix="/aws/workloads", tags=["AWS Workloads"])


class ExecuteRequest(BaseModel):
    region: str = Field(..., description="Target region: ap-south-2, ap-south-1, eu-central-1, ap-northeast-1")
    iterations: int = Field(default=100000, ge=1000, le=10000000)
    traffic_type: str = "project_test"


class RouteRequest(BaseModel):
    iterations: int = Field(default=100000, ge=1000, le=10000000)
    mode: str = Field(default="automatic", description="'automatic' or 'manual'")
    target_region: Optional[str] = None
    traffic_type: str = "project_test"
    cpu_required: Optional[float] = Field(default=None, description="Demanded vCPUs (e.g. 0.5, 1.0, 1.5, 2.5)")
    ram_required: Optional[float] = Field(default=None, description="Demanded RAM in GB (e.g. 0.25, 0.5, 1.0)")
    workload_name: Optional[str] = Field(default=None, description="Human readable workload profile name")
    strategy: Optional[str] = Field(default="balanced", description="Optimization strategy preset")
    origin_region: Optional[str] = Field(default="ap-south-1", description="Client origin AWS region")


@router.post("/execute")
def execute_workload(req: ExecuteRequest):
    """
    Directly execute a computational workload on an EC2 worker in Hyderabad, Mumbai, or Frankfurt.
    Returns actual processing time, iterations, and checksum from the worker.
    """
    try:
        return execute_workload_on_worker(
            region=req.region,
            iterations=req.iterations,
            traffic_type=req.traffic_type,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/route")
def route_workload(req: RouteRequest):
    """
    Submit a workload to the central router in Hyderabad (ap-south-2).
    Evaluates scoring, dispatches to worker, and writes entry to persistent database.
    """
    try:
        return route_workload_via_router(
            iterations=req.iterations,
            mode=req.mode,
            target_region=req.target_region,
            traffic_type=req.traffic_type,
            cpu_required=req.cpu_required,
            ram_required=req.ram_required,
            workload_name=req.workload_name,
            strategy=req.strategy,
            origin_region=req.origin_region,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.get("/history")
def fetch_history(limit: int = Query(50, ge=1, le=200)):
    """
    Retrieve real workload execution history persisted in Hyderabad's SQLite database.
    """
    try:
        return get_workload_history(limit=limit)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/reset")
def reset_aws_workloads():
    """
    Drop and revoke all AWS workloads across local database and Hyderabad router.
    Counter resets to 0.
    """
    import logging
    from app.database.session import SessionLocal
    from app.models import Workload, WorkloadAllocation
    logger = logging.getLogger(__name__)

    # 1. Clear greencloud.db via SQLAlchemy Session
    try:
        db = SessionLocal()
        db.query(WorkloadAllocation).delete()
        db.query(Workload).delete()
        db.commit()
        db.close()
    except Exception as e:
        logger.warning(f"Failed to clear workloads in database: {e}")

    # 2. Clear remote Hyderabad router's workload_history.db via SSM
    try:
        from app.aws.workloads import _run_ssm_command
        router_instance = TARGET_INSTANCES["ap-south-2"]["instance_id"]
        py_code = (
            "import sqlite3\n"
            "with sqlite3.connect('/home/ec2-user/cloud-sustainability-project/workload_history.db') as conn:\n"
            "    conn.execute('DELETE FROM workloads')\n"
            "    conn.commit()\n"
        )
        import base64
        b64_script = base64.b64encode(py_code.encode("utf-8")).decode("ascii")
        cmd = f"python3 -c \"import base64; exec(base64.b64decode('{b64_script}').decode('utf-8'))\""
        _run_ssm_command("ap-south-2", router_instance, cmd, timeout=10)
    except Exception as e:
        logger.warning(f"Could not purge remote router db: {e}")

    try:
        from app.aws.workloads import _WORKLOAD_HISTORY_CACHE
        _WORKLOAD_HISTORY_CACHE["remote_workloads"] = []
        _WORKLOAD_HISTORY_CACHE["timestamp"] = 0.0
    except Exception:
        pass

    return {
        "status": "success",
        "message": "All real AWS workloads dropped and revoked. Counter reset to 0.",
        "total": 0
    }

