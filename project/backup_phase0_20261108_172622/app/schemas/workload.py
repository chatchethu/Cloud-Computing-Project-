from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class WorkloadBase(BaseModel):
    workload_name: str = Field(..., min_length=1, max_length=255)
    cpu_required: float = Field(..., gt=0, description="vCores")
    ram_required: float = Field(..., gt=0, description="GB")
    storage_required: float = Field(..., gt=0, description="GB")
    network_required: float = Field(..., gt=0, description="Gbps")
    runtime_minutes: float = Field(..., gt=0, description="Minutes")
    priority: int = Field(default=5)
    sla_latency_ms: float = Field(default=100.0)
    deadline: Optional[str] = Field(None, description="ISO UTC timestamp")


class WorkloadCreate(WorkloadBase):
    pass


class WorkloadUpdate(BaseModel):
    workload_name: Optional[str] = None
    cpu_required: Optional[float] = None
    ram_required: Optional[float] = None
    storage_required: Optional[float] = None
    network_required: Optional[float] = None
    runtime_minutes: Optional[float] = None
    priority: Optional[int] = None
    sla_latency_ms: Optional[float] = None
    deadline: Optional[str] = None
    status: Optional[str] = None


class WorkloadResponse(WorkloadBase):
    id: str
    status: str
    allocated_server_name: Optional[str] = None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class WorkloadListResponse(BaseModel):
    total: int
    items: List[WorkloadResponse]
