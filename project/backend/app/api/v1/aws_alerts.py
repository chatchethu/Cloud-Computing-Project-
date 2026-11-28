"""
AWS Operational Alerts API Router (Phase 10)
============================================
Endpoints for multi-region operational alerts:
- Infrastructure status checks & reachability
- T3 CPU burst credit throttling warnings
- High CPU utilization thresholds
- Financial budget and burn rate alerts
- Grid carbon intensity advisories
"""

from typing import Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.aws.alerts import (
    evaluate_operational_alerts,
    AlertEvaluationResult,
    DEFAULT_CPU_CREDIT_CRITICAL,
    DEFAULT_CPU_CREDIT_WARNING,
    DEFAULT_CPU_UTIL_CRITICAL,
    DEFAULT_CPU_UTIL_WARNING,
    DEFAULT_DAILY_BUDGET_USD,
    DEFAULT_CARBON_HIGH_THRESHOLD,
)

router = APIRouter(prefix="/aws/alerts", tags=["AWS Operational Alerts (Phase 10)"])


class AlertThresholdsRequest(BaseModel):
    cpu_credit_critical: float = Field(default=DEFAULT_CPU_CREDIT_CRITICAL, ge=0.0)
    cpu_credit_warning: float = Field(default=DEFAULT_CPU_CREDIT_WARNING, ge=0.0)
    cpu_utilization_critical: float = Field(default=DEFAULT_CPU_UTIL_CRITICAL, ge=0.0, le=100.0)
    cpu_utilization_warning: float = Field(default=DEFAULT_CPU_UTIL_WARNING, ge=0.0, le=100.0)
    daily_budget_usd: float = Field(default=DEFAULT_DAILY_BUDGET_USD, ge=0.0)
    carbon_high_threshold: float = Field(default=DEFAULT_CARBON_HIGH_THRESHOLD, ge=0.0)


@router.get("/", response_model=AlertEvaluationResult)
def get_operational_alerts(
    cpu_credit_crit: float = Query(DEFAULT_CPU_CREDIT_CRITICAL, description="Critical CPU credit threshold"),
    cpu_credit_warn: float = Query(DEFAULT_CPU_CREDIT_WARNING, description="Warning CPU credit threshold"),
    cpu_util_crit: float = Query(DEFAULT_CPU_UTIL_CRITICAL, description="Critical CPU utilization % threshold"),
    cpu_util_warn: float = Query(DEFAULT_CPU_UTIL_WARNING, description="Warning CPU utilization % threshold"),
    daily_budget_usd: float = Query(DEFAULT_DAILY_BUDGET_USD, description="Daily budget limit in USD"),
    carbon_high_threshold: float = Query(DEFAULT_CARBON_HIGH_THRESHOLD, description="High carbon intensity threshold"),
):
    """
    Evaluate operational telemetry and return active alerts across the 3 AWS regions.
    """
    return evaluate_operational_alerts(
        cpu_credit_crit=cpu_credit_crit,
        cpu_credit_warn=cpu_credit_warn,
        cpu_util_crit=cpu_util_crit,
        cpu_util_warn=cpu_util_warn,
        daily_budget_usd=daily_budget_usd,
        carbon_high_threshold=carbon_high_threshold,
    )


@router.get("/summary")
def get_alerts_summary():
    """
    Return compact operational health status for UI header/dashboard badges.
    """
    res = evaluate_operational_alerts()
    return {
        "timestamp": res["timestamp"],
        "fleet_health": res["fleet_health"],
        "total_alerts": res["total_alerts"],
        "critical_count": res["critical_count"],
        "warning_count": res["warning_count"],
        "info_count": res["info_count"],
        "badge_color": "red" if res["critical_count"] > 0 else "yellow" if res["warning_count"] > 0 else "green",
    }


@router.post("/evaluate", response_model=AlertEvaluationResult)
def post_evaluate_alerts(req: AlertThresholdsRequest):
    """
    Evaluate alerts using custom configured thresholds.
    """
    return evaluate_operational_alerts(
        cpu_credit_crit=req.cpu_credit_critical,
        cpu_credit_warn=req.cpu_credit_warning,
        cpu_util_crit=req.cpu_utilization_critical,
        cpu_util_warn=req.cpu_utilization_warning,
        daily_budget_usd=req.daily_budget_usd,
        carbon_high_threshold=req.carbon_high_threshold,
    )
