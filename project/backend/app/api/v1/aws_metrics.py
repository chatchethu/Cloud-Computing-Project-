"""
Phase 2 — CloudWatch + Worker Health API endpoints
====================================================
Exposes live CloudWatch metrics and worker health probes for the three
GreenCloud OS target regions.

All data is sourced from AWS CloudWatch and direct HTTP probes.
No synthetic values are injected.  Unavailable data is null, never fabricated.
"""

from fastapi import APIRouter, HTTPException, Query

from app.aws.cloudwatch import (
    get_all_metrics, get_metrics, invalidate_cache as cw_invalidate,
    CloudWatchError, TARGET_INSTANCES,
)
from app.aws.health import (
    get_all_health, get_health, invalidate_cache as health_invalidate,
    HealthCheckError,
)

router = APIRouter(prefix="/aws", tags=["AWS Infrastructure"])


# ── CloudWatch Metrics ─────────────────────────────────────────────────────

@router.get("/metrics")
def get_ec2_metrics(
    force_refresh: bool = Query(False, description="Bypass cache and query CloudWatch"),
):
    """
    Return live CloudWatch metrics for all three target EC2 instances.

    Metrics: CPUUtilization, NetworkIn, NetworkOut, StatusCheckFailed,
             CPUCreditBalance, CPUCreditUsage (last 1 hour, 5-min periods).

    Data source: AWS CloudWatch GetMetricStatistics
    Cache TTL: 60 seconds
    """
    try:
        metrics = get_all_metrics(force_refresh=force_refresh)
        return {
            "data_source": "AWS CloudWatch GetMetricStatistics",
            "namespace": "AWS/EC2",
            "period_seconds": 300,
            "history_hours": 1,
            "regions_queried": list(TARGET_INSTANCES.keys()),
            "instances": [m.to_dict() for m in metrics],
        }
    except CloudWatchError as exc:
        raise HTTPException(status_code=502, detail=f"CloudWatch error: {exc}")


@router.get("/metrics/{region}")
def get_ec2_metrics_by_region(
    region: str,
    force_refresh: bool = Query(False),
):
    """
    Return live CloudWatch metrics for a single target region.

    Valid regions: ap-south-2, ap-south-1, eu-central-1
    """
    if region not in TARGET_INSTANCES:
        raise HTTPException(
            status_code=400,
            detail=f"Region '{region}' is not managed. Valid: {list(TARGET_INSTANCES.keys())}",
        )
    try:
        m = get_metrics(region, force_refresh=force_refresh)
        if m is None:
            raise HTTPException(status_code=404, detail=f"No metrics available for {region}")
        return {
            "data_source": "AWS CloudWatch GetMetricStatistics",
            "instance": m.to_dict(),
        }
    except CloudWatchError as exc:
        raise HTTPException(status_code=502, detail=f"CloudWatch error: {exc}")


@router.post("/metrics/refresh")
def refresh_cloudwatch():
    """Force CloudWatch cache invalidation and return fresh metrics."""
    cw_invalidate()
    try:
        metrics = get_all_metrics(force_refresh=True)
        return {
            "message": "CloudWatch cache refreshed",
            "instances": [m.to_dict() for m in metrics],
        }
    except CloudWatchError as exc:
        raise HTTPException(status_code=502, detail=f"CloudWatch error: {exc}")


# ── Worker Health ──────────────────────────────────────────────────────────

@router.get("/health")
def get_worker_health(
    force_refresh: bool = Query(False, description="Force new health probe"),
):
    """
    Run HTTP health probes against all three regional worker instances.

    Probes:
      - Port 8000 → GreenCloud worker API (/health endpoint)
      - Port 80   → TCP reachability

    Returns actual probe results — if the worker API is not running on an instance,
    overall_status will be 'api_down', never 'online'.

    Cache TTL: 30 seconds
    """
    try:
        health = get_all_health(force_refresh=force_refresh)
        online = sum(1 for h in health if h.overall_status == "online")
        return {
            "data_source": "TCP/HTTP probe from central router",
            "summary": {
                "total": len(health),
                "online": online,
                "api_down": sum(1 for h in health if h.overall_status == "api_down"),
                "unreachable": sum(1 for h in health if h.overall_status == "unreachable"),
                "unknown": sum(1 for h in health if h.overall_status == "unknown"),
            },
            "workers": [h.to_dict() for h in health],
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Health probe error: {exc}")


@router.get("/health/{region}")
def get_worker_health_by_region(region: str, force_refresh: bool = Query(False)):
    """Return health probe result for a single regional worker."""
    if region not in TARGET_INSTANCES:
        raise HTTPException(
            status_code=400,
            detail=f"Region '{region}' is not managed. Valid: {list(TARGET_INSTANCES.keys())}",
        )
    h = get_health(region, force_refresh=force_refresh)
    if h is None:
        raise HTTPException(status_code=404, detail=f"No health data for {region}")
    return {"worker": h.to_dict()}
