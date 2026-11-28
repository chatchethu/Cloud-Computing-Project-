"""
Phase 30% Milestone Schemas
===========================
Defines the ad-hoc workload evaluation for the 30% milestone dashboard.
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Any

class MilestoneWorkloadRequest(BaseModel):
    cpu_required: int = Field(4, ge=1)
    ram_required: int = Field(8, ge=1)
    storage_required: int = Field(100, ge=0)
    runtime_hours: float = Field(2.0, gt=0)
    priority: str = Field("High")
    sla_latency_ms: int = Field(100, ge=0)

class MilestoneCandidateResponse(BaseModel):
    server_id: str
    server_name: str
    region: str
    cpu_capacity: int
    ram_capacity: int
    
    # High level summaries for the table
    total_cost_inr: float
    total_energy_kwh: float
    total_carbon_kg: float
    
    # Detailed breakdowns for the panel
    cost_breakdown: Dict[str, Any]
    energy_breakdown: Dict[str, Any]
    carbon_breakdown: Dict[str, Any]

class MilestoneDemoResponse(BaseModel):
    workload: MilestoneWorkloadRequest
    candidates: List[MilestoneCandidateResponse]
