"""Pydantic schemas for all Phase 3 database tables."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime, timezone


# ══════════════════════════════════════════════════════════════════════════════
# SERVERS
# ══════════════════════════════════════════════════════════════════════════════

class ServerBase(BaseModel):
    server_name: str = Field(..., min_length=1, max_length=255)
    region: str = Field(..., description="e.g. ap-south-1, westeurope")
    cpu_capacity: float = Field(..., gt=0, description="vCores")
    ram_capacity: float = Field(..., gt=0, description="GB")
    storage_capacity: float = Field(..., gt=0, description="GB")
    network_capacity: float = Field(..., gt=0, description="Gbps")
    idle_power: float = Field(..., gt=0, description="Watts at 0% load")
    max_power: float = Field(..., gt=0, description="Watts at 100% load")
    pue: float = Field(default=1.5, ge=1.0, description="Power Usage Effectiveness")

    @field_validator("max_power")
    @classmethod
    def max_must_exceed_idle(cls, v, info):
        idle = info.data.get("idle_power")
        if idle and v <= idle:
            raise ValueError("max_power must be greater than idle_power")
        return v


class ServerCreate(ServerBase):
    pass


class ServerUpdate(BaseModel):
    status: Optional[str] = None
    pue: Optional[float] = Field(None, ge=1.0)
    idle_power: Optional[float] = Field(None, gt=0)
    max_power: Optional[float] = Field(None, gt=0)


class ServerResponse(ServerBase):
    id: str
    status: str
    created_at: str
    updated_at: str
    model_config = {"from_attributes": True}


class ServerListResponse(BaseModel):
    total: int
    items: List[ServerResponse]


# ══════════════════════════════════════════════════════════════════════════════
# SERVER TELEMETRY
# ══════════════════════════════════════════════════════════════════════════════

class TelemetryCreate(BaseModel):
    server_id: str
    timestamp: str
    cpu_utilization: float = Field(..., ge=0, le=100)
    ram_utilization: float = Field(..., ge=0, le=100)
    network_utilization: float = Field(..., ge=0, le=100)
    power_watts: float = Field(..., ge=0)
    temperature: Optional[float] = Field(None, description="°C")


class TelemetryResponse(TelemetryCreate):
    id: str
    model_config = {"from_attributes": True}


class TelemetryListResponse(BaseModel):
    total: int
    items: List[TelemetryResponse]


# ══════════════════════════════════════════════════════════════════════════════
# WORKLOADS
# ══════════════════════════════════════════════════════════════════════════════

class WorkloadBase(BaseModel):
    workload_name: str = Field(..., min_length=1, max_length=255)
    cpu_required: float = Field(..., gt=0, description="vCores")
    ram_required: float = Field(..., gt=0, description="GB")
    storage_required: float = Field(..., gt=0, description="GB")
    network_required: float = Field(..., gt=0, description="Gbps")
    runtime_minutes: float = Field(..., gt=0, description="Estimated runtime in minutes")
    priority: int = Field(default=5, ge=1, le=10)
    sla_latency_ms: float = Field(
        ..., gt=0,
        description=(
            "Maximum acceptable latency in milliseconds. "
            "Suggested: Critical=100, High=500, Medium=2000, Low=10000"
        )
    )
    deadline: Optional[str] = Field(None, description="ISO 8601 UTC deadline")


class WorkloadCreate(WorkloadBase):
    pass


class WorkloadUpdate(BaseModel):
    workload_name: Optional[str] = None
    priority: Optional[int] = Field(None, ge=1, le=10)
    sla_latency_ms: Optional[float] = Field(None, gt=0)
    deadline: Optional[str] = None
    status: Optional[str] = None


class WorkloadResponse(WorkloadBase):
    id: str
    status: str
    created_at: str
    updated_at: str
    model_config = {"from_attributes": True}


class WorkloadListResponse(BaseModel):
    total: int
    items: List[WorkloadResponse]


# ══════════════════════════════════════════════════════════════════════════════
# WORKLOAD ALLOCATIONS
# ══════════════════════════════════════════════════════════════════════════════

class AllocationCreate(BaseModel):
    workload_id: str
    server_id: str
    allocation_time: str
    objective_value: float = Field(..., description="Composite F(x) score, lower=better")


class AllocationUpdate(BaseModel):
    status: Optional[str] = None


class AllocationResponse(AllocationCreate):
    id: str
    status: str
    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# ELECTRICITY PRICES
# ══════════════════════════════════════════════════════════════════════════════

class ElectricityPriceCreate(BaseModel):
    region: str
    timestamp: str
    price_per_kwh: float = Field(..., gt=0, description="Price per kWh")
    currency: str = Field(default="USD", max_length=10)
    source: str = Field(default="static", max_length=100)


class ElectricityPriceResponse(ElectricityPriceCreate):
    id: str
    model_config = {"from_attributes": True}


class ElectricityPriceListResponse(BaseModel):
    total: int
    items: List[ElectricityPriceResponse]


# ══════════════════════════════════════════════════════════════════════════════
# CARBON INTENSITY
# ══════════════════════════════════════════════════════════════════════════════

class CarbonIntensityCreate(BaseModel):
    region: str
    timestamp: str
    carbon_gco2_per_kwh: float = Field(..., ge=0, description="gCO₂e per kWh")
    source: str = Field(default="static", max_length=100)


class CarbonIntensityResponse(CarbonIntensityCreate):
    id: str
    model_config = {"from_attributes": True}


class CarbonIntensityListResponse(BaseModel):
    total: int
    items: List[CarbonIntensityResponse]


# ══════════════════════════════════════════════════════════════════════════════
# ENERGY MEASUREMENTS
# ══════════════════════════════════════════════════════════════════════════════

class EnergyMeasurementCreate(BaseModel):
    server_id: str
    workload_id: str
    timestamp: str
    power_watts: float = Field(..., ge=0, description="Watts, PUE-adjusted")
    runtime_hours: float = Field(..., gt=0, description="Hours")
    energy_kwh: float = Field(..., ge=0, description="Total energy (kWh)")
    measurement_type: str = Field(
        ..., description="'estimated' (pre-allocation model) or 'measured' (post-execution sensor)"
    )

    @field_validator("measurement_type")
    @classmethod
    def valid_type(cls, v):
        if v not in ("estimated", "measured"):
            raise ValueError("measurement_type must be 'estimated' or 'measured'")
        return v

    @field_validator("energy_kwh")
    @classmethod
    def energy_matches_power_time(cls, v, info):
        """Soft validation: energy_kwh ≈ power_watts × runtime_hours / 1000 (±20%)"""
        pw = info.data.get("power_watts")
        rt = info.data.get("runtime_hours")
        if pw and rt:
            expected = (pw * rt) / 1000.0
            if expected > 0 and abs(v - expected) / expected > 0.2:
                raise ValueError(
                    f"energy_kwh={v:.4f} deviates >20% from "
                    f"power_watts×runtime_hours/1000={expected:.4f}"
                )
        return v


class EnergyMeasurementResponse(EnergyMeasurementCreate):
    id: str
    model_config = {"from_attributes": True}


class EnergyMeasurementListResponse(BaseModel):
    total: int
    items: List[EnergyMeasurementResponse]


# ══════════════════════════════════════════════════════════════════════════════
# CARBON CALCULATIONS
# ══════════════════════════════════════════════════════════════════════════════

class CarbonCalculationCreate(BaseModel):
    workload_id: str
    energy_kwh: float = Field(..., ge=0)
    carbon_intensity: float = Field(..., ge=0, description="gCO₂e/kWh at calculation time")
    carbon_kg: float = Field(..., ge=0, description="kg CO₂e = energy_kwh × carbon_intensity / 1000")
    region: str
    timestamp: str
    source: str = Field(default="static")

    @field_validator("carbon_kg")
    @classmethod
    def carbon_matches_formula(cls, v, info):
        e = info.data.get("energy_kwh")
        ci = info.data.get("carbon_intensity")
        if e and ci:
            expected = (e * ci) / 1000.0
            if expected > 0 and abs(v - expected) / expected > 0.01:
                raise ValueError(
                    f"carbon_kg={v:.6f} does not match formula "
                    f"energy_kwh×carbon_intensity/1000={expected:.6f} (tolerance 1%)"
                )
        return v


class CarbonCalculationResponse(CarbonCalculationCreate):
    id: str
    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# OPTIMIZATION RUNS
# ══════════════════════════════════════════════════════════════════════════════

class OptimizationRunCreate(BaseModel):
    workload_id: str
    algorithm: str = Field(default="greedy_weighted_sum")
    cost_weight: float = Field(..., ge=0.0, le=1.0, description="w_c")
    energy_weight: float = Field(..., ge=0.0, le=1.0, description="w_e")
    carbon_weight: float = Field(..., ge=0.0, le=1.0, description="w_co2")
    sla_weight: float = Field(..., ge=0.0, le=1.0, description="w_s")
    objective_value: float = Field(..., description="Best composite score found")
    runtime_ms: float = Field(..., ge=0, description="Solver wall-clock time (ms)")

    @field_validator("sla_weight")
    @classmethod
    def weights_sum_to_one(cls, v, info):
        total = sum(filter(None, [
            info.data.get("cost_weight", 0),
            info.data.get("energy_weight", 0),
            info.data.get("carbon_weight", 0),
            v,
        ]))
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total:.4f}")
        return v


class OptimizationRunResponse(OptimizationRunCreate):
    id: str
    created_at: str
    updated_at: str
    model_config = {"from_attributes": True}


class OptimizationRunListResponse(BaseModel):
    total: int
    items: List[OptimizationRunResponse]
