"""
AWS Carbon & Sustainability API Router (Phase 6)
================================================
Provides endpoints for:
- AWS Sustainability API Scope 2 carbon emissions (LBM & MBM MTCO2e)
- Validated regional grid carbon intensity with timestamps and sources
- Live fleet carbon emission rates (gCO2e/hr & kgCO2e/yr) from CloudWatch
- Workload-level carbon attribution and clean-region routing comparison
"""

from typing import Optional
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field

from app.aws.carbon import (
    get_aws_sustainability_emissions,
    get_regional_carbon_intensity,
    get_all_regional_intensities,
    calculate_carbon_emissions,
    get_live_fleet_carbon,
    attribute_workload_carbon,
    LIVE_REGIONS,
)

router = APIRouter(prefix="/aws/carbon", tags=["AWS Carbon & Sustainability (Phase 6)"])


class WorkloadCarbonRequest(BaseModel):
    instance_type: str = Field(default="t3.micro", description="EC2 instance type")
    region: str = Field(default="ap-south-2", description="AWS Region code")
    duration_ms: float = Field(..., gt=0, description="Execution duration in milliseconds")
    cpu_utilization_pct: float = Field(default=100.0, ge=0.0, le=100.0, description="CPU usage %")
    pue: float = Field(default=1.20, ge=1.0, description="Datacenter PUE")
    workload_id: Optional[str] = Field(default=None, description="Optional workload reference ID")


@router.get("/sustainability-report")
def get_sustainability_report(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
):
    """
    Retrieve official Scope 2 carbon emissions (LBM and MBM) from AWS Sustainability API.
    Values are returned in Metric Tons of CO2 equivalent (MTCO2e).
    """
    return get_aws_sustainability_emissions(start_date=start_date, end_date=end_date)


@router.get("/regional-intensity")
def get_regional_intensity(
    region: Optional[str] = Query(None, description="Region code (e.g. ap-south-2, ap-south-1, eu-central-1)")
):
    """
    Retrieve validated regional grid carbon intensity (gCO2e/kWh) for LBM and MBM.
    Includes timestamps and provenance documentation.
    """
    if region:
        if region not in LIVE_REGIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Region '{region}' not supported. Supported regions: {list(LIVE_REGIONS.keys())}"
            )
        return get_regional_carbon_intensity(region)
    return get_all_regional_intensities()


@router.get("/fleet")
def get_fleet_carbon():
    """
    Retrieve real-time fleet carbon emission rates (gCO2e/hr and kgCO2e/yr)
    for all live AWS instances derived from CloudWatch metrics and SPECpower modeling.
    """
    return get_live_fleet_carbon()


@router.post("/workload-attribution")
def post_workload_attribution(req: WorkloadCarbonRequest):
    """
    Attribute exact Scope 2 carbon emissions (LBM and MBM) to an executed workload.
    """
    if req.region not in LIVE_REGIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Region '{req.region}' not supported. Supported regions: {list(LIVE_REGIONS.keys())}"
        )
    return attribute_workload_carbon(
        instance_type=req.instance_type,
        region=req.region,
        duration_ms=req.duration_ms,
        cpu_utilization_pct=req.cpu_utilization_pct,
        pue=req.pue,
        workload_id=req.workload_id
    )


@router.get("/compare")
def get_regional_comparison():
    """
    Compare carbon intensities across all 3 live regions and calculate
    potential savings from carbon-aware workload routing.
    """
    intensities = get_all_regional_intensities()
    frankfurt_lbm = LIVE_REGIONS["eu-central-1"]["lbm_factor_gco2_per_kwh"]
    india_lbm = LIVE_REGIONS["ap-south-1"]["lbm_factor_gco2_per_kwh"]
    savings_lbm_pct = round(((india_lbm - frankfurt_lbm) / india_lbm) * 100.0, 1)

    return {
        "title": "Multi-Region Carbon Comparison & Routing Analysis",
        "regions": LIVE_REGIONS,
        "cleanest_region": {
            "region": "eu-central-1",
            "name": "Frankfurt, Germany",
            "lbm_factor_gco2_per_kwh": frankfurt_lbm,
            "mbm_factor_gco2_per_kwh": 0.0,
            "savings_vs_india_lbm_pct": savings_lbm_pct,
            "savings_vs_india_mbm_pct": 100.0,
        },
        "routing_recommendation": (
            f"Routing delay-tolerant workloads from India (Hyderabad/Mumbai) to Frankfurt "
            f"achieves a {savings_lbm_pct}% reduction in grid-based carbon emissions (LBM) "
            f"and 100% reduction under market-based accounting (MBM) via AWS European renewable PPAs."
        ),
        "data_sources": {
            "ap-south-2": LIVE_REGIONS["ap-south-2"]["source"],
            "ap-south-1": LIVE_REGIONS["ap-south-1"]["source"],
            "eu-central-1": LIVE_REGIONS["eu-central-1"]["source"],
            "aws_sustainability": "AWS Sustainability API (boto3 sustainability client in us-east-1)"
        }
    }
