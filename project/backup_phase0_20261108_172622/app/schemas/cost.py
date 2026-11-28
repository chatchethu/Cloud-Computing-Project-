"""
Phase 5 — Pydantic Schemas for Cost Engine
============================================
Defines the exact API contract for POST /api/v1/cost/estimate and related endpoints.
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List


# ══════════════════════════════════════════════════════════════════════════════
# POST /cost/estimate — Request
# ══════════════════════════════════════════════════════════════════════════════

class CostEstimateRequest(BaseModel):
    """
    Request body for POST /api/v1/cost/estimate

    server_id is optional — if provided, the server's region is used
    for the region multiplier. If omitted, the explicit `region` field
    is used (or 'default' if neither is given).
    """
    server_id: Optional[str] = Field(
        None,
        description="Optional server ID. If given, server region is used automatically."
    )
    cpu_required: float = Field(
        ..., gt=0, description="Number of vCPU cores required"
    )
    ram_required: float = Field(
        ..., gt=0, description="GB of RAM required"
    )
    storage_required: float = Field(
        ..., ge=0, description="GB of storage required"
    )
    network_required: float = Field(
        default=0.0, ge=0,
        description="GB of data expected to be transferred (egress + ingress)"
    )
    runtime_hours: float = Field(
        ..., gt=0, description="Expected workload duration in hours"
    )
    region: str = Field(
        default="default",
        description=(
            "Cloud region for pricing multiplier. "
            "Overridden by server_id region if both are given. "
            "Options: ap-south-1 | ap-southeast-1 | eu-central-1 | europe-west1 | ca-central-1"
        )
    )
    workload_id: Optional[str] = Field(
        None,
        description="Optional workload ID to link this estimate to an existing workload"
    )
    save: bool = Field(
        default=True,
        description="Whether to persist this estimate to the cost_estimates table"
    )

    @field_validator("runtime_hours")
    @classmethod
    def runtime_reasonable(cls, v):
        if v > 8760:  # 1 year
            raise ValueError("runtime_hours exceeds 8760 (1 year) — did you mean runtime_minutes?")
        return v

    model_config = {"json_schema_extra": {
        "examples": [{
            "server_id": None,
            "cpu_required": 4,
            "ram_required": 8,
            "storage_required": 100,
            "network_required": 1.0,
            "runtime_hours": 2,
            "region": "ap-south-1",
        }]
    }}


# ══════════════════════════════════════════════════════════════════════════════
# POST /cost/estimate — Response
# ══════════════════════════════════════════════════════════════════════════════

class CostComponent(BaseModel):
    formula: str
    cost: float


class CostBreakdownDetail(BaseModel):
    compute: CostComponent
    storage: CostComponent
    network: CostComponent


class PricingAssumptionRef(BaseModel):
    id: Optional[str]
    version: Optional[str]


class CostEstimateResponse(BaseModel):
    """
    Response for POST /api/v1/cost/estimate
    Matches the exact format specified in the Phase 5 roadmap.
    """
    estimate_id: Optional[str] = Field(None, description="DB record ID if saved=True")
    compute_cost: float = Field(..., description="₹ for CPU + RAM over runtime")
    storage_cost: float = Field(..., description="₹ for storage over runtime")
    network_cost: float = Field(..., description="₹ for data transfer")
    total_cost: float = Field(..., description="Total cost in currency")
    currency: str = Field(..., description="ISO 4217 currency: INR or USD")
    estimated: bool = Field(..., description="True = model prediction, False = actual billed")
    region: str
    region_multiplier: float = Field(..., description="Cost adjustment factor for this region")
    breakdown: CostBreakdownDetail
    pricing_assumption: PricingAssumptionRef

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# GET /cost/compare-regions
# ══════════════════════════════════════════════════════════════════════════════

class RegionCompareRequest(BaseModel):
    cpu_required: float = Field(..., gt=0)
    ram_required: float = Field(..., gt=0)
    storage_required: float = Field(..., ge=0)
    network_required: float = Field(default=0.0, ge=0)
    runtime_hours: float = Field(..., gt=0)


class RegionCostRow(BaseModel):
    region: str
    total_cost: float
    compute_cost: float
    storage_cost: float
    network_cost: float
    region_multiplier: float
    currency: str


class RegionCompareResponse(BaseModel):
    cheapest_region: str
    most_expensive_region: str
    savings_if_cheapest: float
    results: List[RegionCostRow]


# ══════════════════════════════════════════════════════════════════════════════
# GET /cost/assumptions
# ══════════════════════════════════════════════════════════════════════════════

class PricingAssumptionResponse(BaseModel):
    id: str
    name: str
    version: str
    description: Optional[str]
    currency: str
    is_active: bool
    cpu_rate_per_core_hour: float
    ram_rate_per_gb_hour: float
    storage_rate_per_gb_hour: float
    network_rate_per_gb: float
    region_multipliers: Optional[str]
    created_at: str
    updated_at: str
    model_config = {"from_attributes": True}


class PricingAssumptionCreate(BaseModel):
    name: str = Field(..., min_length=1)
    version: str = Field(default="1.0")
    description: Optional[str] = None
    currency: str = Field(default="INR")
    cpu_rate_per_core_hour: float = Field(..., gt=0)
    ram_rate_per_gb_hour: float = Field(..., gt=0)
    storage_rate_per_gb_hour: float = Field(..., gt=0)
    network_rate_per_gb: float = Field(..., gt=0)
    region_multipliers: Optional[str] = Field(
        None, description="JSON string of {region: multiplier}"
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /cost/estimates (history)
# ══════════════════════════════════════════════════════════════════════════════

class CostEstimateRecord(BaseModel):
    id: str
    workload_id: Optional[str]
    server_id: Optional[str]
    region: str
    cpu_required: float
    ram_required: float
    storage_required: float
    network_required: float
    runtime_hours: float
    compute_cost: float
    storage_cost: float
    network_cost: float
    total_cost: float
    currency: str
    estimated: bool
    status: str
    created_at: str
    model_config = {"from_attributes": True}


class CostEstimateListResponse(BaseModel):
    total: int
    items: List[CostEstimateRecord]
