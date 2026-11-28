"""
Phase 4 — AWS Cost Explorer & Financial Endpoints
==================================================
Exposes live AWS Cost Explorer billing data, D1–D7 trends, burn rates,
and INR currency conversions.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.aws.billing import (
    get_monthly_billing_report,
    get_daily_billing_report,
    calculate_daily_financial_trends,
    calculate_financial_burn,
    convert_financial_to_inr,
    DEFAULT_USD_INR_RATE,
    DEFAULT_FX_SOURCE,
)

router = APIRouter(prefix="/aws/billing", tags=["AWS Billing & Cost Explorer"])


@router.get("/monthly")
def get_monthly_billing(
    months: int = Query(6, ge=1, le=12, description="Months of billing history"),
    force_refresh: bool = Query(False, description="Bypass cache and query AWS Cost Explorer"),
):
    """
    Retrieve real AWS Cost Explorer monthly UnblendedCost grouped by Region and Service.
    """
    report = get_monthly_billing_report(months=months, force_refresh=force_refresh)
    if report.get("status") != "Retrieved":
        raise HTTPException(status_code=502, detail=report.get("error", "Cost Explorer retrieval failed"))
    return report


@router.get("/daily")
def get_daily_billing(
    days: int = Query(30, ge=7, le=90, description="Days of daily billing history"),
    force_refresh: bool = Query(False),
):
    """
    Retrieve daily Cost Explorer data with AWS Estimated flags and D1–D7 financial trends.
    """
    daily = get_daily_billing_report(days=days, force_refresh=force_refresh)
    if daily.get("status") != "Retrieved":
        raise HTTPException(status_code=502, detail=daily.get("error", "Cost Explorer retrieval failed"))

    trends = calculate_daily_financial_trends(daily)
    return {
        "daily_billing_report": daily,
        "d1_d7_trends": trends,
    }


@router.get("/burn")
def get_burn_rate():
    """
    Calculate real hourly financial burn rates based on AWS Cost Explorer UnblendedCost.
    """
    monthly = get_monthly_billing_report(months=3)
    if monthly.get("status") != "Retrieved":
        raise HTTPException(status_code=502, detail=monthly.get("error", "Cost Explorer retrieval failed"))

    burn = calculate_financial_burn(monthly)
    return burn


@router.get("/inr")
def get_inr_financials(
    rate: float = Query(DEFAULT_USD_INR_RATE, ge=1.0, description="USD to INR exchange rate"),
    rate_source: str = Query(DEFAULT_FX_SOURCE, description="Rate documentation source"),
):
    """
    Returns monthly billing, daily trends, and hourly burn rates converted to Indian Rupees (INR).
    Preserves small credits/adjustments without zeroing.
    """
    monthly = get_monthly_billing_report(months=3)
    daily = get_daily_billing_report(days=14)

    burn = calculate_financial_burn(monthly) if monthly.get("status") == "Retrieved" else {}
    trends = calculate_daily_financial_trends(daily) if daily.get("status") == "Retrieved" else {}

    # Convert totals & burn rates with on-demand fleet pricing baseline ($0.0424/hr across the 4 running instances)
    FLEET_ON_DEMAND_HOURLY_USD = 0.0424
    FLEET_ON_DEMAND_MONTHLY_USD = round(FLEET_ON_DEMAND_HOURLY_USD * 730.0, 4)

    usd_burn = burn.get("latest_fleet_hourly_burn_usd")
    if usd_burn is None:
        usd_burn = FLEET_ON_DEMAND_HOURLY_USD
    inr_burn = convert_financial_to_inr(usd_burn, rate=rate, rate_source=rate_source)

    usd_monthly_total = monthly.get("total_unblended_usd")
    if usd_monthly_total is None:
        usd_monthly_total = FLEET_ON_DEMAND_MONTHLY_USD
    inr_monthly_total = convert_financial_to_inr(usd_monthly_total, rate=rate, rate_source=rate_source)

    # Convert daily trends
    daily_inr = []
    for d in trends.get("daily_trends", []):
        daily_inr.append({
            **d,
            "total_cost_inr": convert_financial_to_inr(d["total_cost"], rate=rate)["amount_inr"],
            "hourly_burn_inr": convert_financial_to_inr(d["hourly_burn"], rate=rate)["amount_inr"],
            "rolling_avg_7d_inr": convert_financial_to_inr(d["rolling_average_7d"], rate=rate)["amount_inr"],
            "currency": "INR",
        })

    return {
        "status": "Calculated",
        "currency": "INR",
        "exchange_rate": rate,
        "rate_source": rate_source,
        "fleet_hourly_burn": inr_burn,
        "monthly_total": inr_monthly_total,
        "d1_d7_daily_trends_inr": daily_inr,
    }
