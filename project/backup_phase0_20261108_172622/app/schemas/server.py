from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ServerBase(BaseModel):
    server_name: str = Field(..., min_length=1, max_length=255)
    region: str = Field(..., description="e.g. ap-south-1")
    cpu_capacity: float = Field(..., gt=0, description="vCores")
    ram_capacity: float = Field(..., gt=0, description="GB")
    storage_capacity: float = Field(..., gt=0, description="GB")
    network_capacity: float = Field(..., gt=0, description="Gbps")
    idle_power: float = Field(..., gt=0, description="Watts at 0% load")
    max_power: float = Field(..., gt=0, description="Watts at 100% load")
    pue: float = Field(default=1.5, ge=1.0, description="Power Usage Effectiveness")


class ServerCreate(ServerBase):
    pass


class ServerUpdate(BaseModel):
    server_name: Optional[str] = None
    region: Optional[str] = None
    cpu_capacity: Optional[float] = None
    ram_capacity: Optional[float] = None
    storage_capacity: Optional[float] = None
    network_capacity: Optional[float] = None
    idle_power: Optional[float] = None
    max_power: Optional[float] = None
    pue: Optional[float] = None
    status: Optional[str] = None


class ServerResponse(ServerBase):
    id: str
    status: str
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class ServerListResponse(BaseModel):
    total: int
    items: List[ServerResponse]
