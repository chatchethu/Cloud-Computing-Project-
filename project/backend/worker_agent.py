#!/usr/bin/env python3
"""
GreenCloud OS — Regional Worker Agent
=======================================
This FastAPI application runs on each regional EC2 instance.
It accepts workload execution requests from the central Hyderabad router,
runs them locally, and reports status back.

Deploy this file to each regional EC2 instance and start with:
    uvicorn worker_agent:app --host 0.0.0.0 --port 8000

Non-negotiable constraints (from master task):
  - Does NOT launch, terminate, resize or restart EC2 instances.
  - Does NOT embed AWS credentials or SSH keys.
  - Does NOT auto-execute optimization recommendations.
  - Credentials for any sub-service come from the instance IAM role, not env vars.
"""

import os
import sys
import time
import uuid
import socket
import logging
import platform
import subprocess
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s — %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Region detection — read from EC2 instance metadata (IMDSv2)
# ---------------------------------------------------------------------------
def _detect_region() -> str:
    try:
        import urllib.request
        # IMDSv2: get token first
        req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "21600"},
            method="PUT",
        )
        token = urllib.request.urlopen(req, timeout=2).read().decode()
        # Use token to get region
        req2 = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/placement/region",
            headers={"X-aws-ec2-metadata-token": token},
        )
        return urllib.request.urlopen(req2, timeout=2).read().decode()
    except Exception:
        return os.environ.get("AWS_DEFAULT_REGION", "unknown")


def _detect_instance_id() -> str:
    try:
        import urllib.request
        req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "21600"},
            method="PUT",
        )
        token = urllib.request.urlopen(req, timeout=2).read().decode()
        req2 = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/instance-id",
            headers={"X-aws-ec2-metadata-token": token},
        )
        return urllib.request.urlopen(req2, timeout=2).read().decode()
    except Exception:
        return os.environ.get("INSTANCE_ID", "unknown")


REGION = _detect_region()
INSTANCE_ID = _detect_instance_id()
HOSTNAME = socket.gethostname()
STARTUP_TIME = datetime.now(timezone.utc).isoformat()

# ---------------------------------------------------------------------------
# In-memory workload registry (persists for process lifetime)
# Production: replace with SQLite or write to S3
# ---------------------------------------------------------------------------
_workloads: dict[str, dict] = {}

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title=f"GreenCloud Worker Agent — {REGION}",
    version="1.0.0",
    description="Regional worker agent for GreenCloud OS. Accepts workload execution requests from the central router.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class WorkloadRequest(BaseModel):
    workload_id: str
    name: str
    cpu_requested: float       # vCPUs
    ram_requested_gb: float    # GB
    duration_seconds: int      # expected duration (for synthetic load)
    priority: str = "normal"   # low | normal | high | critical
    job_type: str = "generic"  # generic | ml_training | etl | web_serve


class WorkloadStatus(BaseModel):
    workload_id: str
    status: str
    region: str
    instance_id: str
    submitted_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    cpu_requested: float
    ram_requested_gb: float
    exit_code: Optional[int]
    error: Optional[str]


# ---------------------------------------------------------------------------
# Background task: simulate actual CPU/memory consumption
# ---------------------------------------------------------------------------
def _run_workload(workload_id: str, cpu: float, ram_gb: float, duration: int):
    """
    Simulate workload resource consumption using Python's cpu-bound computation.
    This creates real measurable CPU load visible in CloudWatch.
    """
    _workloads[workload_id]["status"] = "running"
    _workloads[workload_id]["started_at"] = datetime.now(timezone.utc).isoformat()
    logger.info("Starting workload %s — %.1f vCPU, %.1f GB, %ds", workload_id, cpu, ram_gb, duration)

    start = time.time()
    # Create real memory pressure (allocate ram_gb worth of bytes)
    mem_buffer = bytearray(int(min(ram_gb, 0.5) * 1024 * 1024 * 1024))  # cap at 0.5 GB for safety

    # CPU-bound loop for duration seconds
    end_time = start + duration
    iterations = 0
    while time.time() < end_time:
        # Actual computation — creates real CPU load
        x = sum(i * i for i in range(10000))
        iterations += 1

    del mem_buffer  # release memory

    _workloads[workload_id]["status"] = "completed"
    _workloads[workload_id]["completed_at"] = datetime.now(timezone.utc).isoformat()
    _workloads[workload_id]["exit_code"] = 0
    _workloads[workload_id]["iterations"] = iterations
    logger.info("Workload %s completed in %.1fs, %d iterations", workload_id, time.time() - start, iterations)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    """Health check — returns live instance metadata."""
    cpu_pct = None
    try:
        import resource
        usage = resource.getrusage(resource.RUSAGE_SELF)
        # rough CPU seconds
        cpu_pct = round((usage.ru_utime + usage.ru_stime) / max(time.time() - _startup_epoch, 1) * 100, 2)
    except Exception:
        pass

    return {
        "status": "ok",
        "region": REGION,
        "instance_id": INSTANCE_ID,
        "hostname": HOSTNAME,
        "startup_time": STARTUP_TIME,
        "python_version": platform.python_version(),
        "active_workloads": sum(1 for w in _workloads.values() if w["status"] == "running"),
        "total_workloads": len(_workloads),
        "data_source": "EC2 Instance Metadata Service (IMDSv2)",
    }


@app.post("/workloads", status_code=202)
def submit_workload(req: WorkloadRequest, background_tasks: BackgroundTasks):
    """
    Accept a workload from the central router.
    Runs the workload in a background thread and returns immediately.
    """
    if req.cpu_requested > 2.0:
        raise HTTPException(
            status_code=422,
            detail=f"This t3.micro instance supports max 2.0 vCPU. Requested: {req.cpu_requested}",
        )
    if req.ram_requested_gb > 1.0:
        raise HTTPException(
            status_code=422,
            detail=f"This t3.micro instance supports max 1.0 GB RAM. Requested: {req.ram_requested_gb}",
        )

    # Check if already at capacity
    running = [w for w in _workloads.values() if w["status"] == "running"]
    running_cpu = sum(w["cpu_requested"] for w in running)
    running_ram = sum(w["ram_requested_gb"] for w in running)
    if running_cpu + req.cpu_requested > 2.0:
        raise HTTPException(status_code=503, detail=f"Insufficient CPU: {2.0 - running_cpu:.1f} vCPU free")
    if running_ram + req.ram_requested_gb > 1.0:
        raise HTTPException(status_code=503, detail=f"Insufficient RAM: {1.0 - running_ram:.2f} GB free")

    entry = {
        "workload_id": req.workload_id,
        "name": req.name,
        "status": "pending",
        "region": REGION,
        "instance_id": INSTANCE_ID,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "started_at": None,
        "completed_at": None,
        "cpu_requested": req.cpu_requested,
        "ram_requested_gb": req.ram_requested_gb,
        "duration_seconds": req.duration_seconds,
        "job_type": req.job_type,
        "priority": req.priority,
        "exit_code": None,
        "error": None,
    }
    _workloads[req.workload_id] = entry

    background_tasks.add_task(
        _run_workload,
        req.workload_id,
        req.cpu_requested,
        req.ram_requested_gb,
        req.duration_seconds,
    )

    logger.info("Workload %s accepted for %s/%s", req.workload_id, REGION, INSTANCE_ID)
    return {"accepted": True, "workload_id": req.workload_id, "region": REGION}


@app.get("/workloads")
def list_workloads():
    return {
        "region": REGION,
        "instance_id": INSTANCE_ID,
        "workloads": list(_workloads.values()),
    }


@app.get("/workloads/{workload_id}")
def get_workload(workload_id: str):
    if workload_id not in _workloads:
        raise HTTPException(status_code=404, detail=f"Workload {workload_id} not found")
    return _workloads[workload_id]


@app.get("/capacity")
def get_capacity():
    """Return current resource availability on this instance."""
    running = [w for w in _workloads.values() if w["status"] == "running"]
    used_cpu = sum(w["cpu_requested"] for w in running)
    used_ram = sum(w["ram_requested_gb"] for w in running)
    return {
        "region": REGION,
        "instance_id": INSTANCE_ID,
        "instance_type": "t3.micro",
        "total_vcpu": 2.0,
        "total_ram_gb": 1.0,
        "used_vcpu": used_cpu,
        "used_ram_gb": used_ram,
        "free_vcpu": round(2.0 - used_cpu, 2),
        "free_ram_gb": round(1.0 - used_ram, 2),
        "active_workloads": len(running),
    }


_startup_epoch = time.time()
