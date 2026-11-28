"""
AWS Multi-Region Operational Monitoring & Alerts Layer (Phase 10)
==================================================================
Evaluates live telemetry across ap-south-2, ap-south-1, and eu-central-1:
1. EC2 Hardware & Instance Health (StatusCheckFailed)
2. T3 CPU Burst Credit Balance (throttling prevention)
3. High CPU Utilization (capacity warnings)
4. Cost Explorer Daily Spend & Burn Rate Thresholds
5. Grid Carbon Intensity Dispatches (ESG advisories)

Alert Severities:
- CRITICAL: Service impairment or immediate throttling risk
- WARNING: Approaching threshold or cost/carbon escalation
- INFO: Informational status advisory
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from app.aws.cloudwatch import get_all_metrics, TARGET_INSTANCES
from app.aws.billing import get_burn_rate_metrics
from app.aws.carbon import get_all_regional_intensities

logger = logging.getLogger(__name__)

# Default Thresholds
DEFAULT_CPU_CREDIT_CRITICAL = 20.0     # Under 20 credits = immediate throttling danger
DEFAULT_CPU_CREDIT_WARNING = 50.0      # Under 50 credits = warning
DEFAULT_CPU_UTIL_CRITICAL = 85.0       # > 85% sustained = critical
DEFAULT_CPU_UTIL_WARNING = 70.0        # > 70% sustained = warning
DEFAULT_DAILY_BUDGET_USD = 1.00        # > $1.00/day = spend alert
DEFAULT_CARBON_HIGH_THRESHOLD = 500.0  # > 500 gCO2e/kWh = high carbon grid advisory


class Alert(BaseModel):
    alert_id: str
    severity: str  # CRITICAL, WARNING, INFO
    category: str  # INFRASTRUCTURE, PERFORMANCE, FINANCIAL, SUSTAINABILITY
    region: str
    region_name: str
    instance_id: Optional[str] = None
    title: str
    message: str
    current_value: Any
    threshold: Any
    timestamp: str
    recommended_action: str


class AlertEvaluationResult(BaseModel):
    timestamp: str
    fleet_health: str  # HEALTHY, DEGRADED, CRITICAL
    total_alerts: int
    critical_count: int
    warning_count: int
    info_count: int
    alerts: List[Alert]
    thresholds_applied: Dict[str, Any]


def evaluate_operational_alerts(
    cpu_credit_crit: float = DEFAULT_CPU_CREDIT_CRITICAL,
    cpu_credit_warn: float = DEFAULT_CPU_CREDIT_WARNING,
    cpu_util_crit: float = DEFAULT_CPU_UTIL_CRITICAL,
    cpu_util_warn: float = DEFAULT_CPU_UTIL_WARNING,
    daily_budget_usd: float = DEFAULT_DAILY_BUDGET_USD,
    carbon_high_threshold: float = DEFAULT_CARBON_HIGH_THRESHOLD,
) -> Dict[str, Any]:
    """
    Evaluate operational telemetry across all 3 AWS regions against configured thresholds.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    alerts: List[Dict[str, Any]] = []

    # 1. Evaluate CloudWatch Metrics (CPU, Credits, Status Checks)
    try:
        cw_metrics = get_all_metrics()
        for m in cw_metrics:
            reg = m.region
            loc = m.location
            iid = m.instance_id

            # 1a. Hardware / System Status Checks
            if m.status_check_failed is not None and m.status_check_failed > 0:
                alerts.append({
                    "alert_id": f"sc-fail-{reg}",
                    "severity": "CRITICAL",
                    "category": "INFRASTRUCTURE",
                    "region": reg,
                    "region_name": loc,
                    "instance_id": iid,
                    "title": f"Status Check Failed in {loc}",
                    "message": f"Instance {iid} in {reg} failed CloudWatch status check. Host or OS degraded.",
                    "current_value": m.status_check_failed,
                    "threshold": 0,
                    "timestamp": now_iso,
                    "recommended_action": "Check EC2 system console logs; failover workloads to secondary region."
                })

            # 1b. T3 CPU Burst Credit Balance
            if m.cpu_credit_balance is not None:
                bal = float(m.cpu_credit_balance)
                if bal < cpu_credit_crit:
                    alerts.append({
                        "alert_id": f"cpu-cred-crit-{reg}",
                        "severity": "CRITICAL",
                        "category": "PERFORMANCE",
                        "region": reg,
                        "region_name": loc,
                        "instance_id": iid,
                        "title": f"CPU Credit Exhaustion Danger in {loc}",
                        "message": f"Credit balance is {bal:.1f} credits (below critical threshold of {cpu_credit_crit}). Throttling imminent.",
                        "current_value": round(bal, 1),
                        "threshold": cpu_credit_crit,
                        "timestamp": now_iso,
                        "recommended_action": "Throttle background workload iterations or route jobs to alternate region."
                    })
                elif bal < cpu_credit_warn:
                    alerts.append({
                        "alert_id": f"cpu-cred-warn-{reg}",
                        "severity": "WARNING",
                        "category": "PERFORMANCE",
                        "region": reg,
                        "region_name": loc,
                        "instance_id": iid,
                        "title": f"Low CPU Credit Balance in {loc}",
                        "message": f"Credit balance is {bal:.1f} credits (below warning threshold of {cpu_credit_warn}).",
                        "current_value": round(bal, 1),
                        "threshold": cpu_credit_warn,
                        "timestamp": now_iso,
                        "recommended_action": "Monitor burst demand; allow worker to accumulate credits during idle periods."
                    })

            # 1c. High CPU Utilization
            if m.cpu_utilization_avg_pct is not None:
                cpu = float(m.cpu_utilization_avg_pct)
                if cpu >= cpu_util_crit:
                    alerts.append({
                        "alert_id": f"cpu-util-crit-{reg}",
                        "severity": "CRITICAL",
                        "category": "CAPACITY",
                        "region": reg,
                        "region_name": loc,
                        "instance_id": iid,
                        "title": f"Critical CPU Utilization in {loc}",
                        "message": f"CPU utilization is {cpu:.1f}% (exceeds critical threshold of {cpu_util_crit}%).",
                        "current_value": round(cpu, 2),
                        "threshold": cpu_util_crit,
                        "timestamp": now_iso,
                        "recommended_action": "Trigger scale-out recommendation or load shed non-critical workloads."
                    })
                elif cpu >= cpu_util_warn:
                    alerts.append({
                        "alert_id": f"cpu-util-warn-{reg}",
                        "severity": "WARNING",
                        "category": "CAPACITY",
                        "region": reg,
                        "region_name": loc,
                        "instance_id": iid,
                        "title": f"Elevated CPU Utilization in {loc}",
                        "message": f"CPU utilization is {cpu:.1f}% (exceeds warning threshold of {cpu_util_warn}%).",
                        "current_value": round(cpu, 2),
                        "threshold": cpu_util_warn,
                        "timestamp": now_iso,
                        "recommended_action": "Check active workload allocations and inspect worker task queues."
                    })

    except Exception as exc:
        logger.error(f"Error evaluating CloudWatch alerts: {exc}")

    # 2. Evaluate Financial Burn Rate Alerts
    try:
        burn = get_burn_rate_metrics()
        daily_usd = burn.get("projected_daily_cost_usd", 0.0)
        hourly_usd = burn.get("hourly_burn_rate_usd", 0.0)

        if daily_usd > daily_budget_usd:
            alerts.append({
                "alert_id": "budget-exceeded-daily",
                "severity": "WARNING",
                "category": "FINANCIAL",
                "region": "global",
                "region_name": "Multi-Region Fleet",
                "instance_id": None,
                "title": "Daily Spend Exceeds Budget Target",
                "message": f"Projected daily fleet spend is ${daily_usd:.4f} USD (budget threshold: ${daily_budget_usd:.2f} USD).",
                "current_value": daily_usd,
                "threshold": daily_budget_usd,
                "timestamp": now_iso,
                "recommended_action": "Review running workloads and evaluate t3.micro spot/reserved discount coverage."
            })
    except Exception as exc:
        logger.error(f"Error evaluating financial alerts: {exc}")

    # 3. Evaluate Sustainability & Grid Carbon Advisories
    try:
        intensities = get_all_regional_intensities()
        for r_code, r_data in intensities.get("regions", {}).items():
            lbm = r_data.get("lbm_factor_gco2_per_kwh", 0.0)
            if lbm >= carbon_high_threshold:
                alerts.append({
                    "alert_id": f"carbon-high-{r_code}",
                    "severity": "INFO",
                    "category": "SUSTAINABILITY",
                    "region": r_code,
                    "region_name": r_data.get("region_name", r_code),
                    "instance_id": None,
                    "title": f"High Carbon Grid Intensity Advisory ({r_data.get('region_name')})",
                    "message": (
                        f"Current grid carbon intensity is {lbm:.1f} gCO2e/kWh in {r_data.get('region_name')}. "
                        f"Routing delay-tolerant workloads to Frankfurt saves ~56% carbon."
                    ),
                    "current_value": lbm,
                    "threshold": carbon_high_threshold,
                    "timestamp": now_iso,
                    "recommended_action": "Apply carbon-minimized optimization strategy to route workloads to eu-central-1."
                })
    except Exception as exc:
        logger.error(f"Error evaluating carbon alerts: {exc}")

    crit_count = sum(1 for a in alerts if a["severity"] == "CRITICAL")
    warn_count = sum(1 for a in alerts if a["severity"] == "WARNING")
    info_count = sum(1 for a in alerts if a["severity"] == "INFO")

    overall_health = "HEALTHY"
    if crit_count > 0:
        overall_health = "CRITICAL"
    elif warn_count > 0:
        overall_health = "DEGRADED"

    return {
        "timestamp": now_iso,
        "fleet_health": overall_health,
        "total_alerts": len(alerts),
        "critical_count": crit_count,
        "warning_count": warn_count,
        "info_count": info_count,
        "alerts": alerts,
        "thresholds_applied": {
            "cpu_credit_critical": cpu_credit_crit,
            "cpu_credit_warning": cpu_credit_warn,
            "cpu_utilization_critical": cpu_util_crit,
            "cpu_utilization_warning": cpu_util_warn,
            "daily_budget_usd": daily_budget_usd,
            "carbon_high_threshold_gco2_per_kwh": carbon_high_threshold,
        }
    }
