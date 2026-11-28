"""
Models package — re-exports all ORM classes.
Import order matters: models referenced by FK must be imported before
models that reference them so SQLAlchemy can resolve relationships.
"""

# ── Core reference tables ─────────────────────────────────────────────────────
from app.models.server import Server, ServerStatus
from app.models.workload import Workload, WorkloadStatus

# ── Time-series / telemetry ───────────────────────────────────────────────────
from app.models.server_telemetry import ServerTelemetry
from app.models.server_metric import ServerMetric
from app.models.electricity_price import ElectricityPrice
from app.models.carbon_intensity import CarbonIntensity

# ── Allocation and decisions ──────────────────────────────────────────────────
from app.models.workload_allocation import WorkloadAllocation, AllocationStatus

# ── Energy and carbon accounting ─────────────────────────────────────────────
from app.models.energy_measurement import EnergyMeasurement, MeasurementType
from app.models.carbon_calculation import CarbonCalculation

# ── Optimization history ──────────────────────────────────────────────────────
from app.models.optimization_run import OptimizationRun, AlgorithmType

# ── Cost / Pricing (Phase 5) ──────────────────────────────────────────────────
from app.models.pricing import PricingAssumption, CostEstimate, CostEstimateStatus

# ── Energy Estimates (Phase 6) ────────────────────────────────────────────────
from app.models.energy_estimate import EnergyEstimate, EnergyEstimateSource

# ── Carbon Estimates (Phase 7) ────────────────────────────────────────────────
from app.models.carbon_estimate import CarbonEstimate, CarbonIntensitySource

__all__ = [
    # Servers
    "Server", "ServerStatus",
    "ServerTelemetry",
    "ServerMetric",
    # Workloads
    "Workload", "WorkloadStatus",
    "WorkloadAllocation", "AllocationStatus",
    # Environmental
    "ElectricityPrice",
    "CarbonIntensity",
    # Measurements
    "EnergyMeasurement", "MeasurementType",
    "CarbonCalculation",
    # Optimization
    "OptimizationRun", "AlgorithmType",
    # Cost / Pricing
    "PricingAssumption", "CostEstimate", "CostEstimateStatus",
    # Energy Estimates
    "EnergyEstimate", "EnergyEstimateSource",
    # Carbon Estimates
    "CarbonEstimate", "CarbonIntensitySource",
]

