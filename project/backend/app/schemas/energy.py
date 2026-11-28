"""
Phase 6 — Pydantic Schemas for Energy Engine
=============================================
Defines the API contract for POST /api/v1/energy/estimate and related endpoints.
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List


# ══════════════════════════════════════════════════════════════════════════════
# POST /energy/estimate — Request
# ══════════════════════════════════════════════════════════════════════════════

class EnergyEstimateRequest(BaseModel):
    """
    Request body for POST /api/v1/energy/estimate

    Two input modes:
      Mode A — Explicit power:
          Provide power_w directly (e.g. 210 W from spec sheet or sensor)
          → IT energy = power_w × runtime_hours / 1000

      Mode B — Model-computed power (default):
          Provide idle_power_w + max_power_w + utilization_percent
          → power_w = P_idle + (P_max - P_idle) × u/100
          → IT energy = power_w × runtime_hours / 1000

      If server_id is given, the server's idle_power, max_power, pue, and
      region are loaded from the DB (can be overridden by explicit fields).
    """
    # Server linkage (optional)
    server_id: Optional[str] = Field(
        None,
        description="Server ID to load idle_power, max_power, pue, region from DB"
    )
    workload_id: Optional[str] = Field(
        None,
        description="Workload ID to link this estimate to"
    )

    # Mode A: explicit power (bypass P(u) model)
    power_w: Optional[float] = Field(
        None, ge=0,
        description="Explicit power draw in Watts. If given, skips P(u) calculation."
    )

    # Mode B: P(u) model inputs
    idle_power_w: Optional[float] = Field(
        None, gt=0,
        description="P_idle — server power at 0% load (Watts)"
    )
    max_power_w: Optional[float] = Field(
        None, gt=0,
        description="P_max — server power at 100% load (Watts)"
    )
    utilization_percent: Optional[float] = Field(
        None, ge=0, le=100,
        description="CPU utilization u ∈ [0, 100]"
    )
    cpu_required: Optional[float] = Field(
        None, gt=0,
        description=(
            "vCores required. If utilization_percent is not given, "
            "utilization is estimated as cpu_required / server_cpu_capacity × 100"
        )
    )

    # Shared
    runtime_hours: float = Field(
        ..., gt=0,
        description="Workload duration in hours"
    )
    pue: Optional[float] = Field(
        None, ge=1.0,
        description="PUE override. If not given, server's PUE or regional default is used."
    )
    region: str = Field(
        default="default",
        description="Cloud region (determines default PUE if pue not given)"
    )
    save: bool = Field(
        default=True,
        description="Persist estimate to energy_estimates table"
    )

    @field_validator("runtime_hours")
    @classmethod
    def reasonable_runtime(cls, v):
        if v > 8760:
            raise ValueError("runtime_hours exceeds 8760 (1 year)")
        return v

    model_config = {"json_schema_extra": {
        "examples": [
            {
                "description": "Spec example: P=210W, 2h, PUE=1.4",
                "power_w": 210,
                "runtime_hours": 2,
                "pue": 1.4,
            },
            {
                "description": "P(u) model: 50% load on a 120/300W server",
                "idle_power_w": 120,
                "max_power_w": 300,
                "utilization_percent": 50,
                "runtime_hours": 2,
                "pue": 1.4,
            },
            {
                "description": "From server ID",
                "server_id": "...",
                "cpu_required": 4,
                "runtime_hours": 2,
            }
        ]
    }}


# ══════════════════════════════════════════════════════════════════════════════
# POST /energy/estimate — Response (exact Phase 6 spec format + breakdown)
# ══════════════════════════════════════════════════════════════════════════════

class PowerModelDetail(BaseModel):
    formula: str
    idle_power_w: float
    max_power_w: float
    utilization_pct: float
    utilization_fraction: float
    computed_power_w: float
    formula_expanded: str


class EnergyModelDetail(BaseModel):
    it_formula: str
    it_formula_expanded: str
    facility_formula: str
    facility_formula_expanded: str
    runtime_hours: float


class EnergyEstimateResponse(BaseModel):
    """
    Response for POST /api/v1/energy/estimate.
    The top four fields are the exact Phase 6 spec format.
    """
    estimate_id: Optional[str] = Field(None, description="DB record ID if saved=True")

    # ── Spec-mandated fields ───────────────────────────────────────────────────
    it_energy_kwh:       float = Field(..., description="IT equipment energy (kWh)")
    pue:                 float = Field(..., description="PUE applied")
    facility_energy_kwh: float = Field(..., description="Facility energy including overhead (kWh)")
    estimated:           bool  = Field(..., description="True = model prediction")

    # ── Extended breakdown ─────────────────────────────────────────────────────
    power_model:  PowerModelDetail
    energy_model: EnergyModelDetail
    region:       str
    source:       str

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# GET /energy/pue-comparison
# ══════════════════════════════════════════════════════════════════════════════

class PUEComparisonRow(BaseModel):
    pue:                 float
    it_energy_kwh:       float
    facility_energy_kwh: float
    overhead_kwh:        float
    overhead_pct:        float


class PUEComparisonResponse(BaseModel):
    it_energy_kwh:       float
    best_pue:            float
    worst_pue:           float
    max_savings_kwh:     float
    max_savings_pct:     float
    scenarios:           List[PUEComparisonRow]


# ══════════════════════════════════════════════════════════════════════════════
# GET /energy/fleet
# ══════════════════════════════════════════════════════════════════════════════

class FleetEnergyServerRow(BaseModel):
    server_name:         str
    region:              str
    it_energy_kwh:       float
    facility_energy_kwh: float
    pue:                 float


class FleetEnergyResponse(BaseModel):
    total_it_kwh:       float
    total_facility_kwh: float
    server_count:       int
    utilization_pct:    float
    runtime_hours:      float
    per_server:         List[FleetEnergyServerRow]


# ══════════════════════════════════════════════════════════════════════════════
# GET /energy/estimates (history)
# ══════════════════════════════════════════════════════════════════════════════

class EnergyEstimateRecord(BaseModel):
    id:                  str
    server_id:           Optional[str]
    workload_id:         Optional[str]
    idle_power_w:        float
    max_power_w:         float
    utilization_percent: float
    power_w:             float
    runtime_hours:       float
    region:              str
    it_energy_kwh:       float
    pue:                 float
    facility_energy_kwh: float
    estimated:           bool
    source:              str
    created_at:          str

    model_config = {"from_attributes": True}


class EnergyEstimateListResponse(BaseModel):
    total: int
    items: List[EnergyEstimateRecord]
