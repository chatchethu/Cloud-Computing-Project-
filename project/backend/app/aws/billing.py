"""
Phase 4 — AWS Cost Explorer & D1–D7 Financial Functionality
=============================================================
Provides real AWS Cost Explorer billing data, regional cost alignment,
D1–D7 financial metrics, rolling averages, hourly burn rates, and INR conversion.

Design decisions:
  - Uses read-only AWS Cost Explorer (ce:GetCostAndUsage) in us-east-1.
  - Groups costs by DIMENSION: REGION and SERVICE.
  - Never fabricates missing or zero costs; preserves small negative adjustments/credits.
  - Implements D1–D7 daily aggregation with 7-day rolling average.
  - Converts USD to INR with documented rate source and precision preservation.
  - Caches Cost Explorer responses for 300 seconds to prevent excess AWS API charges.
"""

import time
import logging
import math
from datetime import date, timedelta
from typing import Optional, Dict, Any, List
from decimal import Decimal

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 300  # 5-minute cache

# In-memory cache
_cache: Dict[str, tuple[Any, float]] = {}

# Default USD to INR fallback rate with documented metadata
DEFAULT_USD_INR_RATE = 84.25
DEFAULT_FX_SOURCE = "RBI Reference Rate (Indicative)"


_CE_AUTH_EXPIRED_UNTIL = 0.0

def _get_ce_client():
    """Return boto3 client for AWS Cost Explorer (Cost Explorer endpoint is us-east-1)."""
    global _CE_AUTH_EXPIRED_UNTIL
    if time.time() < _CE_AUTH_EXPIRED_UNTIL:
        raise RuntimeError("AWS CE credentials expired (cached)")
    import boto3
    return boto3.client("ce", region_name="us-east-1")


def _parse_amount(value: Any) -> Optional[float]:
    """Parse amount preserving small adjustments and negative numbers."""
    if value is None:
        return None
    try:
        f = float(value)
        return f if math.isfinite(f) else None
    except (ValueError, TypeError):
        return None


def get_monthly_billing_report(months: int = 6, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Retrieve real monthly UnblendedCost from AWS Cost Explorer grouped by REGION and SERVICE.
    Cost Explorer end dates are exclusive (first of current month).
    """
    cache_key = f"monthly_{months}"
    now_ts = time.time()
    if not force_refresh and cache_key in _cache:
        val, ts = _cache[cache_key]
        if now_ts - ts < CACHE_TTL_SECONDS:
            return val

    today = date.today()
    end_date = today.replace(day=1)
    
    # Calculate start date as N months back
    month_start = end_date
    for _ in range(max(1, months)):
        month_start = (month_start - timedelta(days=1)).replace(day=1)
    start_date = month_start

    client = _get_ce_client()

    def fetch_grouped(group_key: str):
        rows = []
        next_token = None
        while True:
            req = {
                "TimePeriod": {
                    "Start": start_date.isoformat(),
                    "End": end_date.isoformat(),
                },
                "Granularity": "MONTHLY",
                "Metrics": ["UnblendedCost"],
                "GroupBy": [{"Type": "DIMENSION", "Key": group_key}],
            }
            if next_token:
                req["NextPageToken"] = next_token

            resp = client.get_cost_and_usage(**req)
            for period in resp.get("ResultsByTime", []):
                p_start = period.get("TimePeriod", {}).get("Start")
                p_end = period.get("TimePeriod", {}).get("End")
                estimated = period.get("Estimated", False)
                for g in period.get("Groups", []):
                    keys = g.get("Keys", [])
                    key_val = keys[0] if keys else "unknown"
                    cost_info = g.get("Metrics", {}).get("UnblendedCost", {})
                    rows.append({
                        "Period_start": p_start,
                        "Period_end": p_end,
                        "Group": key_val,
                        "Amount": _parse_amount(cost_info.get("Amount")),
                        "Unit": cost_info.get("Unit", "USD"),
                        "Estimated": estimated,
                    })

            next_token = resp.get("NextPageToken")
            if not next_token:
                break
        return rows

    try:
        region_rows = fetch_grouped("REGION")
        service_rows = fetch_grouped("SERVICE")
        
        # Calculate totals
        total_unblended = sum(r["Amount"] for r in region_rows if r["Amount"] is not None)

        report = {
            "status": "Retrieved",
            "granularity": "MONTHLY",
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "source": "AWS Cost Explorer (GetCostAndUsage)",
            "metric": "UnblendedCost",
            "total_unblended_usd": total_unblended,
            "region_breakdown": region_rows,
            "service_breakdown": service_rows,
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        _cache[cache_key] = (report, now_ts)
        return report
    except Exception as exc:
        logger.error("Failed to fetch monthly billing from Cost Explorer: %s", exc)
        return {
            "status": "Unavailable",
            "error": str(exc),
            "granularity": "MONTHLY",
            "region_breakdown": [],
            "service_breakdown": [],
        }


def get_daily_billing_report(days: int = 30, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Retrieve real daily AWS UnblendedCost grouped by REGION.
    Retains the Estimated flag from AWS as recent daily values can be adjusted.
    """
    cache_key = f"daily_{days}"
    now_ts = time.time()
    if not force_refresh and cache_key in _cache:
        val, ts = _cache[cache_key]
        if now_ts - ts < CACHE_TTL_SECONDS:
            return val

    today = date.today()
    end_date = today
    start_date = end_date - timedelta(days=days)

    client = _get_ce_client()
    rows = []
    next_token = None

    try:
        while True:
            req = {
                "TimePeriod": {
                    "Start": start_date.isoformat(),
                    "End": end_date.isoformat(),
                },
                "Granularity": "DAILY",
                "Metrics": ["UnblendedCost"],
                "GroupBy": [{"Type": "DIMENSION", "Key": "REGION"}],
            }
            if next_token:
                req["NextPageToken"] = next_token

            resp = client.get_cost_and_usage(**req)
            for period in resp.get("ResultsByTime", []):
                p_start = period.get("TimePeriod", {}).get("Start")
                p_end = period.get("TimePeriod", {}).get("End")
                estimated = period.get("Estimated", False)
                for g in period.get("Groups", []):
                    keys = g.get("Keys", [])
                    key_val = keys[0] if keys else "unknown"
                    cost_info = g.get("Metrics", {}).get("UnblendedCost", {})
                    rows.append({
                        "Period_start": p_start,
                        "Period_end": p_end,
                        "Group": key_val,
                        "Amount": _parse_amount(cost_info.get("Amount")),
                        "Unit": cost_info.get("Unit", "USD"),
                        "Estimated": estimated,
                    })

            next_token = resp.get("NextPageToken")
            if not next_token:
                break

        report = {
            "status": "Retrieved",
            "granularity": "DAILY",
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "source": "AWS Cost Explorer (GetCostAndUsage)",
            "metric": "UnblendedCost",
            "region_breakdown": rows,
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        _cache[cache_key] = (report, now_ts)
        return report
    except Exception as exc:
        logger.error("Failed to fetch daily billing from Cost Explorer: %s", exc)
        return {
            "status": "Unavailable",
            "error": str(exc),
            "granularity": "DAILY",
            "region_breakdown": [],
        }


def calculate_daily_financial_trends(daily_report: Dict[str, Any]) -> Dict[str, Any]:
    """
    Implements D1–D7 financial functionality:
      - Groups daily costs across all regions (including global / unallocated).
      - Computes daily total cost.
      - Computes average hourly burn rate per day (daily_total / 24).
      - Computes 7-day rolling average daily cost (D1–D7 trend indicator).
      - Retains AWS billing status (Finalized, Estimated, Mixed).
    """
    if daily_report.get("status") != "Retrieved":
        return {
            "status": "Unavailable",
            "currency": None,
            "daily_trends": [],
            "source": "AWS Cost Explorer",
        }

    rows = daily_report.get("region_breakdown", [])
    if not rows:
        return {
            "status": "Unavailable",
            "reason": "No daily rows returned",
            "currency": "USD",
            "daily_trends": [],
        }

    from collections import defaultdict
    by_day = defaultdict(list)
    for r in rows:
        day = r.get("Period_start")
        if day:
            by_day[day].append(r)

    daily_trends = []
    previous_totals = []

    for day in sorted(by_day.keys()):
        items = by_day[day]
        flags = {item.get("Estimated") for item in items}
        
        amounts = [item["Amount"] for item in items if item["Amount"] is not None]
        day_total = sum(amounts) if amounts else 0.0

        if flags == {False}:
            b_status = "Finalized"
        elif flags == {True}:
            b_status = "Estimated"
        else:
            b_status = "Mixed"

        previous_totals.append(day_total)

        # 7-day rolling window for D1-D7 trend
        window = previous_totals[-7:]
        rolling_avg_7d = sum(window) / len(window) if window else 0.0

        hourly_burn = day_total / 24.0

        daily_trends.append({
            "date": day,
            "total_cost": day_total,
            "hourly_burn": hourly_burn,
            "rolling_average_7d": rolling_avg_7d,
            "currency": "USD",
            "billing_status": b_status,
            "regions_recorded": len(items),
        })

    return {
        "status": "Calculated",
        "currency": "USD",
        "trend_days_count": len(daily_trends),
        "latest_daily_total": daily_trends[-1]["total_cost"] if daily_trends else None,
        "latest_hourly_burn": daily_trends[-1]["hourly_burn"] if daily_trends else None,
        "latest_rolling_7d": daily_trends[-1]["rolling_average_7d"] if daily_trends else None,
        "daily_trends": daily_trends,
    }


def calculate_financial_burn(monthly_report: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate historical average hourly AWS spend per region and service.
    This is based on actual monthly UnblendedCost rows.
    """
    if monthly_report.get("status") != "Retrieved":
        return {
            "status": "Unavailable",
            "regional_burn": [],
            "service_burn": [],
        }

    def calc_rows(rows: List[Dict[str, Any]]):
        res = []
        for r in rows:
            amount = r.get("Amount")
            start = r.get("Period_start")
            end = r.get("Period_end")
            if amount is not None and start and end:
                try:
                    d_start = date.fromisoformat(start)
                    d_end = date.fromisoformat(end)
                    hours = max(1.0, (d_end - d_start).total_seconds() / 3600.0)
                    hourly = amount / hours
                    monthly_forecast = hourly * 730.0  # standard monthly hours
                    res.append({
                        "group": r.get("Group"),
                        "period_start": start,
                        "period_end": end,
                        "amount_usd": amount,
                        "hourly_burn_usd": hourly,
                        "monthly_forecast_usd": monthly_forecast,
                        "status": "Calculated",
                    })
                except Exception:
                    pass
        return res

    regional = calc_rows(monthly_report.get("region_breakdown", []))
    services = calc_rows(monthly_report.get("service_breakdown", []))

    # Overall latest monthly hourly burn
    latest_periods = sorted(list({r["period_start"] for r in regional}))
    latest_burn = None
    if latest_periods:
        latest_p = latest_periods[-1]
        latest_rows = [r for r in regional if r["period_start"] == latest_p]
        latest_burn = sum(r["hourly_burn_usd"] for r in latest_rows)

    return {
        "status": "Calculated",
        "latest_fleet_hourly_burn_usd": latest_burn,
        "regional_burn": regional,
        "service_burn": services,
    }


def convert_financial_to_inr(
    usd_amount: Optional[float],
    rate: float = DEFAULT_USD_INR_RATE,
    rate_source: str = DEFAULT_FX_SOURCE,
) -> Dict[str, Any]:
    """
    Convert a USD amount to INR preserving small negative adjustments without zeroing.
    """
    if usd_amount is None:
        return {
            "status": "Unavailable",
            "amount_usd": None,
            "amount_inr": None,
            "exchange_rate": rate,
            "rate_source": rate_source,
        }

    amount_inr = round(usd_amount * rate, 4)
    return {
        "status": "Calculated",
        "amount_usd": usd_amount,
        "amount_inr": amount_inr,
        "exchange_rate": rate,
        "rate_source": rate_source,
        "rate_date": date.today().isoformat(),
    }


def get_burn_rate_metrics() -> Dict[str, Any]:
    """
    Convenience function returning the latest fleet hourly burn rate and projected daily cost.
    """
    try:
        monthly_rep = get_monthly_billing_report(months=1)
        burn = calculate_financial_burn(monthly_rep)
        hourly = burn.get("latest_fleet_hourly_burn_usd") or 0.0
        daily = hourly * 24.0
        return {
            "status": burn.get("status", "Unavailable"),
            "hourly_burn_rate_usd": round(hourly, 6),
            "projected_daily_cost_usd": round(daily, 4),
            "regional_burn": burn.get("regional_burn", []),
        }
    except Exception as exc:
        logger.error(f"Error calculating burn rate metrics: {exc}")
        return {
            "status": "Error",
            "hourly_burn_rate_usd": 0.0,
            "projected_daily_cost_usd": 0.0,
            "regional_burn": [],
        }

