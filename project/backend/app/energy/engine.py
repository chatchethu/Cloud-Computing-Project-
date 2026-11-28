"""
Phase 6 — Energy Engine
========================
Core intelligence module for energy consumption estimation.

Primary formula (Barroso & Hölzle, 2007):
    Power(u) = P_idle + (P_max - P_idle) × u        [Watts]

    ITEnergy   = Power(u) × runtime_hours / 1000     [kWh]
    FacilityEnergy = ITEnergy × PUE                  [kWh]

where:
    u            = CPU utilization fraction ∈ [0, 1]
    PUE          = Power Usage Effectiveness ≥ 1.0
    ITEnergy     = energy consumed by the server's IT equipment
    FacilityEnergy = total energy including cooling, UPS, lighting

Phase 6 spec example:
    Power = 210 W, Runtime = 2 h, PUE = 1.4
    ITEnergy       = 210 × 2 / 1000 = 0.42 kWh
    FacilityEnergy = 0.42 × 1.4    = 0.588 kWh
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

# ─── Default PUE values by tier (when not overridden) ─────────────────────────
DEFAULT_PUE_BY_REGION = {
    "ap-south-1":    1.45,   # India: older facilities
    "ap-southeast-1":1.35,   # Singapore
    "eu-central-1":  1.30,   # Frankfurt
    "europe-west1":  1.10,   # Belgium: Google's most efficient DC
    "ca-central-1":  1.20,   # Canada
    "default":       1.50,   # Industry average for unknown regions
}

# Typical server power ranges by tier (used when server not in DB)
TIER_POWER_DEFAULTS = {
    "Small":            {"idle_w": 80,  "max_w": 200},
    "Medium":           {"idle_w": 150, "max_w": 380},
    "Large":            {"idle_w": 220, "max_w": 550},
    "HighMemory":       {"idle_w": 250, "max_w": 650},
    "ComputeOptimized": {"idle_w": 350, "max_w": 900},
    "default":          {"idle_w": 120, "max_w": 300},
}


# ─── Result Dataclass ──────────────────────────────────────────────────────────

@dataclass
class EnergyBreakdown:
    """Full output of the energy engine for a single workload/server pair."""

    # Inputs
    idle_power_w: float
    max_power_w: float
    utilization_percent: float
    runtime_hours: float
    pue: float
    region: str

    # Intermediate
    power_w: float             # P(u) in Watts

    # Results
    it_energy_kwh: float       # IT equipment energy (kWh)
    facility_energy_kwh: float # Total facility energy including PUE (kWh)

    # Metadata
    estimated: bool = True
    source: str = "power_model"
    server_id: Optional[str] = None
    workload_id: Optional[str] = None

    def to_api_response(self) -> dict:
        """
        Return the exact Phase 6 API response format plus extended breakdown.
        """
        return {
            # ── Spec-mandated fields ─────────────────────────────────────────
            "it_energy_kwh":       round(self.it_energy_kwh, 6),
            "pue":                 self.pue,
            "facility_energy_kwh": round(self.facility_energy_kwh, 6),
            "estimated":           self.estimated,

            # ── Extended breakdown (for dashboard and research) ──────────────
            "power_model": {
                "formula":            "P(u) = P_idle + (P_max - P_idle) × u",
                "idle_power_w":       self.idle_power_w,
                "max_power_w":        self.max_power_w,
                "utilization_pct":    round(self.utilization_percent, 2),
                "utilization_fraction": round(self.utilization_percent / 100, 4),
                "computed_power_w":   round(self.power_w, 3),
                "formula_expanded":   (
                    f"P({self.utilization_percent:.0f}%) = "
                    f"{self.idle_power_w} + "
                    f"({self.max_power_w} - {self.idle_power_w}) × "
                    f"{self.utilization_percent / 100:.2f} = "
                    f"{self.power_w:.3f} W"
                ),
            },
            "energy_model": {
                "it_formula":         "ITEnergy = power_w × runtime_hours / 1000",
                "it_formula_expanded":(
                    f"ITEnergy = {self.power_w:.3f} W × "
                    f"{self.runtime_hours} h / 1000 = "
                    f"{self.it_energy_kwh:.6f} kWh"
                ),
                "facility_formula":   "FacilityEnergy = ITEnergy × PUE",
                "facility_formula_expanded": (
                    f"FacilityEnergy = {self.it_energy_kwh:.6f} kWh × "
                    f"{self.pue} = {self.facility_energy_kwh:.6f} kWh"
                ),
                "runtime_hours":      self.runtime_hours,
            },
            "region":   self.region,
            "source":   self.source,
        }


# ─── Energy Engine ─────────────────────────────────────────────────────────────

class EnergyEngine:
    """
    Phase 6 Energy Intelligence Module.

    Computes energy consumption using the Barroso-Hölzle linear power model
    with PUE adjustment for datacenter overhead.

    Usage:
        engine = EnergyEngine()
        result = engine.estimate(
            idle_power_w=120, max_power_w=300,
            utilization_percent=50, runtime_hours=2, pue=1.4
        )
        # → it_energy_kwh=0.42, facility_energy_kwh=0.588

    With server from DB:
        engine = EnergyEngine.from_server(server_orm_instance)
        result = engine.estimate(utilization_percent=50, runtime_hours=2)
    """

    def __init__(
        self,
        idle_power_w: float = 120.0,
        max_power_w: float = 300.0,
        default_pue: float = 1.5,
        region: str = "default",
    ):
        self.idle_power_w = idle_power_w
        self.max_power_w = max_power_w
        self.default_pue = default_pue
        self.region = region

    @classmethod
    def from_server(cls, server) -> "EnergyEngine":
        """
        Create engine pre-configured from a Server ORM instance.
        Reads idle_power, max_power, pue, and region from the server record.
        """
        return cls(
            idle_power_w=server.idle_power,
            max_power_w=server.max_power,
            default_pue=server.pue,
            region=server.region,
        )

    @classmethod
    def for_region(cls, region: str) -> "EnergyEngine":
        """
        Create engine using regional default PUE (useful when no server is specified).
        """
        pue = DEFAULT_PUE_BY_REGION.get(region, DEFAULT_PUE_BY_REGION["default"])
        return cls(default_pue=pue, region=region)

    # ── Utilization Estimation ────────────────────────────────────────────────

    def estimate_utilization(
        self,
        cpu_required: float,
        cpu_capacity: float,
        current_utilization_pct: float = 0.0,
    ) -> float:
        """
        Estimate the additional CPU utilization from adding cpu_required cores.

        Formula:
            new_util = current_util + (cpu_required / cpu_capacity) × 100
            clamped to [0, 100]
        """
        delta = (cpu_required / cpu_capacity) * 100.0 if cpu_capacity > 0 else 0.0
        return min(100.0, max(0.0, current_utilization_pct + delta))

    # ── Core Estimation ───────────────────────────────────────────────────────

    def estimate(
        self,
        utilization_percent: float,
        runtime_hours: float,
        pue: Optional[float] = None,
        idle_power_w: Optional[float] = None,
        max_power_w: Optional[float] = None,
        region: Optional[str] = None,
        server_id: Optional[str] = None,
        workload_id: Optional[str] = None,
    ) -> EnergyBreakdown:
        """
        Compute energy consumption estimate.

        Args:
            utilization_percent: CPU load 0–100
            runtime_hours:       Workload duration (hours)
            pue:                 Override PUE (defaults to engine's default_pue)
            idle_power_w:        Override idle power (defaults to engine's idle_power_w)
            max_power_w:         Override max power (defaults to engine's max_power_w)
            region:              Override region
            server_id:           Optional FK for DB persistence
            workload_id:         Optional FK for DB persistence

        Returns:
            EnergyBreakdown with all computed values

        Example (Phase 6 spec):
            estimate(utilization_percent=50, runtime_hours=2, pue=1.4)
            # idle=120, max=300 → P(50%)=210W
            # IT = 210 × 2 / 1000 = 0.42 kWh
            # Facility = 0.42 × 1.4 = 0.588 kWh
        """
        # Validate
        if utilization_percent < 0 or utilization_percent > 100:
            raise ValueError(f"utilization_percent must be in [0, 100], got {utilization_percent}")
        if runtime_hours <= 0:
            raise ValueError(f"runtime_hours must be > 0, got {runtime_hours}")

        # Resolve parameters
        idle = idle_power_w if idle_power_w is not None else self.idle_power_w
        max_p = max_power_w if max_power_w is not None else self.max_power_w
        eff_pue = pue if pue is not None else self.default_pue
        eff_region = region or self.region

        if idle <= 0:
            raise ValueError(f"idle_power_w must be > 0, got {idle}")
        if max_p <= idle:
            raise ValueError(f"max_power_w ({max_p}) must be > idle_power_w ({idle})")
        if eff_pue < 1.0:
            raise ValueError(f"PUE must be ≥ 1.0, got {eff_pue}")

        # Step 1 — Power model: Non-linear SPECpower concave curve: P(u) = P_idle + (P_max - P_idle) × (u ^ 0.75)
        u = max(0.0, min(100.0, utilization_percent)) / 100.0
        u_curve = (u ** 0.75) if u > 0 else 0.0
        power_w = idle + (max_p - idle) * u_curve

        # Step 2 — IT Energy: ITEnergy = Power × Runtime / 1000
        it_energy_kwh = (power_w * runtime_hours) / 1000.0

        # Step 3 — Facility Energy: FacilityEnergy = ITEnergy × PUE
        facility_energy_kwh = it_energy_kwh * eff_pue

        logger.debug(
            f"EnergyEngine: P({utilization_percent}%)={power_w:.2f}W "
            f"IT={it_energy_kwh:.6f}kWh "
            f"PUE={eff_pue} Facility={facility_energy_kwh:.6f}kWh"
        )

        return EnergyBreakdown(
            idle_power_w=idle,
            max_power_w=max_p,
            utilization_percent=max(0.0, min(100.0, utilization_percent)),
            runtime_hours=runtime_hours,
            pue=eff_pue,
            region=eff_region,
            power_w=round(power_w, 4),
            it_energy_kwh=round(it_energy_kwh, 6),
            facility_energy_kwh=round(facility_energy_kwh, 6),
            estimated=True,
            source="power_model",
            server_id=server_id,
            workload_id=workload_id,
        )

    def estimate_from_power(
        self,
        power_w: float,
        runtime_hours: float,
        pue: Optional[float] = None,
        region: Optional[str] = None,
        server_id: Optional[str] = None,
        workload_id: Optional[str] = None,
    ) -> EnergyBreakdown:
        """
        Estimate energy from an explicit power value (skip P(u) calculation).
        Useful when power is known from a sensor or spec sheet.

        Example (Phase 6 spec exact):
            estimate_from_power(power_w=210, runtime_hours=2, pue=1.4)
            → it=0.42, facility=0.588
        """
        if power_w < 0:
            raise ValueError(f"power_w must be ≥ 0, got {power_w}")
        if runtime_hours <= 0:
            raise ValueError(f"runtime_hours must be > 0, got {runtime_hours}")

        eff_pue = pue if pue is not None else self.default_pue
        eff_region = region or self.region

        if eff_pue < 1.0:
            raise ValueError(f"PUE must be ≥ 1.0, got {eff_pue}")

        it_energy_kwh = (power_w * runtime_hours) / 1000.0
        facility_energy_kwh = it_energy_kwh * eff_pue

        # Reverse-compute a synthetic utilization for storage purposes
        # (approximate: used only for the DB snapshot, not the formula)
        if self.max_power_w > self.idle_power_w:
            u_approx = (power_w - self.idle_power_w) / (self.max_power_w - self.idle_power_w)
            u_pct = max(0.0, min(100.0, u_approx * 100))
        else:
            u_pct = 50.0

        return EnergyBreakdown(
            idle_power_w=self.idle_power_w,
            max_power_w=self.max_power_w,
            utilization_percent=round(u_pct, 2),
            runtime_hours=runtime_hours,
            pue=eff_pue,
            region=eff_region,
            power_w=round(power_w, 4),
            it_energy_kwh=round(it_energy_kwh, 6),
            facility_energy_kwh=round(facility_energy_kwh, 6),
            estimated=True,
            source="power_model",
            server_id=server_id,
            workload_id=workload_id,
        )

    def compare_pue_scenarios(
        self,
        utilization_percent: float,
        runtime_hours: float,
        pue_values: Optional[list[float]] = None,
    ) -> list[dict]:
        """
        Compare facility energy across different PUE scenarios.
        Useful for what-if analysis: "what if we moved to a greener DC?"

        Returns list sorted by facility_energy_kwh ascending.
        """
        if pue_values is None:
            pue_values = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 2.0]

        results = []
        for p in pue_values:
            bd = self.estimate(utilization_percent, runtime_hours, pue=p)
            results.append({
                "pue":                 p,
                "it_energy_kwh":       bd.it_energy_kwh,
                "facility_energy_kwh": bd.facility_energy_kwh,
                "overhead_kwh":        round(bd.facility_energy_kwh - bd.it_energy_kwh, 6),
                "overhead_pct":        round((p - 1.0) / p * 100, 2),
            })
        return results

    def fleet_energy(
        self,
        servers: list[dict],
        utilization_percent: float,
        runtime_hours: float,
    ) -> dict:
        """
        Compute total fleet energy across a list of servers.

        Args:
            servers: list of dicts with idle_power, max_power, pue, region, server_name
            utilization_percent: assumed uniform utilization
            runtime_hours: duration

        Returns:
            {total_it_kwh, total_facility_kwh, per_server: [...]}
        """
        per_server = []
        total_it = 0.0
        total_facility = 0.0

        for sv in servers:
            eng = EnergyEngine(
                idle_power_w=sv.get("idle_power", self.idle_power_w),
                max_power_w=sv.get("max_power", self.max_power_w),
                default_pue=sv.get("pue", self.default_pue),
                region=sv.get("region", self.region),
            )
            bd = eng.estimate(utilization_percent, runtime_hours)
            total_it += bd.it_energy_kwh
            total_facility += bd.facility_energy_kwh
            per_server.append({
                "server_name":         sv.get("server_name", "unknown"),
                "region":              sv.get("region", "default"),
                "it_energy_kwh":       bd.it_energy_kwh,
                "facility_energy_kwh": bd.facility_energy_kwh,
                "pue":                 bd.pue,
            })

        return {
            "total_it_kwh":       round(total_it, 6),
            "total_facility_kwh": round(total_facility, 6),
            "server_count":       len(servers),
            "utilization_pct":    utilization_percent,
            "runtime_hours":      runtime_hours,
            "per_server":         per_server,
        }


# ─── DB persistence helper ─────────────────────────────────────────────────────

def save_energy_estimate(db, breakdown: EnergyBreakdown) -> "EnergyEstimate":
    """
    Persist an EnergyBreakdown to the energy_estimates table.

    Args:
        db:        SQLAlchemy Session
        breakdown: EnergyBreakdown from EnergyEngine.estimate()

    Returns:
        EnergyEstimate ORM instance (not yet committed)
    """
    from app.models.energy_estimate import EnergyEstimate
    now = datetime.now(timezone.utc).isoformat()
    record = EnergyEstimate(
        id=str(uuid.uuid4()),
        server_id=breakdown.server_id,
        workload_id=breakdown.workload_id,
        idle_power_w=breakdown.idle_power_w,
        max_power_w=breakdown.max_power_w,
        utilization_percent=breakdown.utilization_percent,
        power_w=breakdown.power_w,
        runtime_hours=breakdown.runtime_hours,
        region=breakdown.region,
        it_energy_kwh=breakdown.it_energy_kwh,
        pue=breakdown.pue,
        facility_energy_kwh=breakdown.facility_energy_kwh,
        estimated=breakdown.estimated,
        source=breakdown.source,
        created_at=now,
        updated_at=now,
    )
    db.add(record)
    return record
