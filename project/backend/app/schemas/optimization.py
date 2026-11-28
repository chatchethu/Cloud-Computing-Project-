from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class OptimizationRequest(BaseModel):
    """Request body to trigger an optimization run."""
    workload_ids: Optional[List[str]] = Field(
        None, description="Specific workload IDs to optimize. If None, all PENDING workloads are used."
    )
    strategy: str = Field(default="Balanced",
                           description="Balanced | CostOptimized | CarbonMinimized | SLACritical | Custom")
    # Custom weights (only used when strategy == Custom)
    weight_cost: float = Field(default=0.25, ge=0.0, le=1.0)
    weight_energy: float = Field(default=0.25, ge=0.0, le=1.0)
    weight_carbon: float = Field(default=0.25, ge=0.0, le=1.0)
    weight_sla: float = Field(default=0.25, ge=0.0, le=1.0)


class AllocationResult(BaseModel):
    """Single allocation recommendation for one workload."""
    workload_id: str
    workload_name: str
    server_id: Optional[str] = None
    server_name: Optional[str] = None
    provider: str
    region: str
    instance_type: Optional[str]
    instance_count: int
    estimated_cost_usd: float
    estimated_energy_kwh: float
    estimated_carbon_gco2e: float
    latency_ms: float = 0.0
    objective_score: float
    sla_risk: str
    allocation_reason: Optional[str] = None


class OptimizationResponse(BaseModel):
    """Full response from an optimization run."""
    run_id: str
    strategy: str
    status: str
    solve_time_ms: Optional[float]
    workload_count: int
    total_cost_usd: float
    total_energy_kwh: float
    total_carbon_gco2e: float
    avg_latency_ms: float = 0.0
    sla_violations: int
    allocations: List[AllocationResult]
    pareto_solutions: Optional[list] = None
    baselines: Optional[Dict[str, Any]] = None


class OptimizationRunResponse(BaseModel):
    id: str
    strategy: str
    status: str
    weight_cost: float
    weight_energy: float
    weight_carbon: float
    weight_sla: float
    solve_time_ms: Optional[float]
    workload_count: int
    total_cost_usd: Optional[float]
    total_energy_kwh: Optional[float]
    total_carbon_gco2e: Optional[float]
    sla_violations: int
    created_at: str

    model_config = {"from_attributes": True}
