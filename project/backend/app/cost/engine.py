"""
Phase 5 — Cost Engine
======================
Core intelligence module for cost estimation.

Cost formula:
    ComputeCost  = (cpu_cores  × cpu_rate  + ram_gb × ram_rate) × runtime_hours
    StorageCost  = storage_gb  × storage_rate × runtime_hours
    NetworkCost  = network_gb  × network_rate_per_gb

    Total = ComputeCost + StorageCost + NetworkCost

Design principles:
  1. Assumptions are loaded from the database (auditable, versioned)
  2. Every estimate stores a snapshot of inputs + the assumption version used
  3. estimated=True distinguishes model predictions from actual billed costs
  4. Region multipliers adjust for datacenter location cost differences
"""

import json
import uuid
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


# ─── Default Pricing Assumptions (used when DB has no active record) ───────────
DEFAULT_PRICING = {
    "name":                    "Phase5-Default-INR-v1",
    "version":                 "1.0",
    "description":             (
        "Simulation pricing assumptions for Phase 5. "
        "Based on approximate cloud compute costs scaled to INR. "
        "These are model assumptions, not actual provider prices."
    ),
    "currency":                "INR",
    "cpu_rate_per_core_hour":  0.05,    # ₹0.05 per vCPU-hour
    "ram_rate_per_gb_hour":    0.01,    # ₹0.01 per GB-hour
    "storage_rate_per_gb_hour":0.002,   # ₹0.002 per GB-hour
    "network_rate_per_gb":     0.001,   # ₹0.001 per GB transferred
    "region_multipliers": {             # Regional cost adjustment factors
        "ap-south-1":     1.00,         # India: baseline (1×)
        "ap-southeast-1": 1.15,         # Singapore: +15%
        "eu-central-1":   1.30,         # Frankfurt: +30%
        "europe-west1":   1.35,         # Belgium: +35%
        "ca-central-1":   1.10,         # Canada: +10%
        "default":        1.20,         # Unknown regions: +20%
    },
}


# ─── Result Dataclasses ────────────────────────────────────────────────────────

@dataclass
class CostBreakdown:
    """Detailed breakdown of a cost estimate."""
    # Inputs
    cpu_required: float
    ram_required: float
    storage_required: float
    network_required: float
    runtime_hours: float
    region: str

    # Rates used (snapshot for reproducibility)
    cpu_rate: float
    ram_rate: float
    storage_rate: float
    network_rate: float
    region_multiplier: float

    # Cost components (before multiplier)
    raw_compute_cost: float
    raw_storage_cost: float
    raw_network_cost: float

    # Final costs (after multiplier)
    compute_cost: float
    storage_cost: float
    network_cost: float
    total_cost: float
    currency: str

    # Metadata
    estimated: bool = True
    assumption_id: Optional[str] = None
    assumption_version: Optional[str] = None

    def to_api_response(self) -> dict:
        """Format as the API response object."""
        return {
            "compute_cost":         round(self.compute_cost, 4),
            "storage_cost":         round(self.storage_cost, 4),
            "network_cost":         round(self.network_cost, 4),
            "total_cost":           round(self.total_cost, 4),
            "currency":             self.currency,
            "estimated":            self.estimated,
            "region":               self.region,
            "region_multiplier":    self.region_multiplier,
            "breakdown": {
                "compute": {
                    "cpu_cores":       self.cpu_required,
                    "cpu_rate":        self.cpu_rate,
                    "ram_gb":          self.ram_required,
                    "ram_rate":        self.ram_rate,
                    "runtime_hours":   self.runtime_hours,
                    "formula":         (
                        f"({self.cpu_required} cores × ₹{self.cpu_rate}/core-hr"
                        f" + {self.ram_required} GB × ₹{self.ram_rate}/GB-hr)"
                        f" × {self.runtime_hours} h × {self.region_multiplier} (region)"
                    ),
                    "cost":            round(self.compute_cost, 4),
                },
                "storage": {
                    "storage_gb":      self.storage_required,
                    "storage_rate":    self.storage_rate,
                    "runtime_hours":   self.runtime_hours,
                    "formula":         (
                        f"{self.storage_required} GB × ₹{self.storage_rate}/GB-hr"
                        f" × {self.runtime_hours} h × {self.region_multiplier} (region)"
                    ),
                    "cost":            round(self.storage_cost, 4),
                },
                "network": {
                    "network_gb":      self.network_required,
                    "network_rate":    self.network_rate,
                    "formula":         (
                        f"{self.network_required} GB × ₹{self.network_rate}/GB"
                        f" × {self.region_multiplier} (region)"
                    ),
                    "cost":            round(self.network_cost, 4),
                },
            },
            "pricing_assumption": {
                "id":      self.assumption_id,
                "version": self.assumption_version,
            },
        }


# ─── Cost Engine ──────────────────────────────────────────────────────────────

class CostEngine:
    """
    Phase 5 Cost Intelligence Module.

    Usage (with DB):
        engine = CostEngine.from_db(db_session)
        result = engine.estimate(cpu=4, ram=8, storage=100, network=1.0, runtime_hours=2)

    Usage (with defaults, no DB):
        engine = CostEngine.with_defaults()
        result = engine.estimate(cpu=4, ram=8, storage=100, network=1.0, runtime_hours=2)
    """

    def __init__(
        self,
        cpu_rate: float = DEFAULT_PRICING["cpu_rate_per_core_hour"],
        ram_rate: float = DEFAULT_PRICING["ram_rate_per_gb_hour"],
        storage_rate: float = DEFAULT_PRICING["storage_rate_per_gb_hour"],
        network_rate: float = DEFAULT_PRICING["network_rate_per_gb"],
        region_multipliers: Optional[dict] = None,
        currency: str = "INR",
        assumption_id: Optional[str] = None,
        assumption_version: Optional[str] = None,
    ):
        self.cpu_rate = cpu_rate
        self.ram_rate = ram_rate
        self.storage_rate = storage_rate
        self.network_rate = network_rate
        self.region_multipliers = region_multipliers or DEFAULT_PRICING["region_multipliers"]
        self.currency = currency
        self.assumption_id = assumption_id
        self.assumption_version = assumption_version

    @classmethod
    def with_defaults(cls) -> "CostEngine":
        """Create engine with built-in default INR pricing."""
        return cls(
            cpu_rate=DEFAULT_PRICING["cpu_rate_per_core_hour"],
            ram_rate=DEFAULT_PRICING["ram_rate_per_gb_hour"],
            storage_rate=DEFAULT_PRICING["storage_rate_per_gb_hour"],
            network_rate=DEFAULT_PRICING["network_rate_per_gb"],
            region_multipliers=DEFAULT_PRICING["region_multipliers"].copy(),
            currency=DEFAULT_PRICING["currency"],
            assumption_id=None,
            assumption_version=DEFAULT_PRICING["version"],
        )

    @classmethod
    def from_db_record(cls, record) -> "CostEngine":
        """
        Create engine from a PricingAssumption ORM record.

        Args:
            record: PricingAssumption SQLAlchemy model instance
        """
        region_mults = {}
        if record.region_multipliers:
            try:
                region_mults = json.loads(record.region_multipliers)
            except (json.JSONDecodeError, TypeError):
                logger.warning("Failed to parse region_multipliers JSON — using defaults")
                region_mults = DEFAULT_PRICING["region_multipliers"].copy()

        return cls(
            cpu_rate=record.cpu_rate_per_core_hour,
            ram_rate=record.ram_rate_per_gb_hour,
            storage_rate=record.storage_rate_per_gb_hour,
            network_rate=record.network_rate_per_gb,
            region_multipliers=region_mults or DEFAULT_PRICING["region_multipliers"].copy(),
            currency=record.currency,
            assumption_id=record.id,
            assumption_version=record.version,
        )

    # ── Core Calculation ───────────────────────────────────────────────────────

    def estimate(
        self,
        cpu_required: float,
        ram_required: float,
        storage_required: float,
        network_required: float,
        runtime_hours: float,
        region: str = "default",
    ) -> CostBreakdown:
        """
        Calculate estimated cost breakdown.

        Formula:
            ComputeCost  = (cpu × cpu_rate + ram × ram_rate) × runtime_hours
            StorageCost  = storage × storage_rate × runtime_hours
            NetworkCost  = network × network_rate
            Total        = (ComputeCost + StorageCost + NetworkCost) × region_multiplier

        Args:
            cpu_required:     vCores requested
            ram_required:     GB RAM requested
            storage_required: GB storage requested
            network_required: GB data to be transferred
            runtime_hours:    Expected duration in hours
            region:           Cloud region (determines multiplier)

        Returns:
            CostBreakdown with all components and metadata
        """
        if cpu_required < 0 or ram_required < 0 or storage_required < 0 or network_required < 0:
            raise ValueError("All resource quantities must be non-negative")
        if runtime_hours <= 0:
            raise ValueError("runtime_hours must be positive")

        # Get region multiplier (default 1.2 for unknown regions)
        multiplier = self.region_multipliers.get(
            region,
            self.region_multipliers.get("default", 1.2)
        )

        # Raw costs (before region multiplier)
        raw_compute = (
            cpu_required * self.cpu_rate +
            ram_required * self.ram_rate
        ) * runtime_hours

        raw_storage = storage_required * self.storage_rate * runtime_hours

        raw_network = network_required * self.network_rate

        # Apply region multiplier
        compute_cost = raw_compute * multiplier
        storage_cost = raw_storage * multiplier
        network_cost = raw_network * multiplier
        total_cost   = compute_cost + storage_cost + network_cost

        logger.debug(
            f"Cost estimate: CPU={cpu_required}×{self.cpu_rate} "
            f"RAM={ram_required}×{self.ram_rate} "
            f"region={region}({multiplier}×) "
            f"→ total={total_cost:.4f} {self.currency}"
        )

        return CostBreakdown(
            cpu_required=cpu_required,
            ram_required=ram_required,
            storage_required=storage_required,
            network_required=network_required,
            runtime_hours=runtime_hours,
            region=region,
            cpu_rate=self.cpu_rate,
            ram_rate=self.ram_rate,
            storage_rate=self.storage_rate,
            network_rate=self.network_rate,
            region_multiplier=multiplier,
            raw_compute_cost=round(raw_compute, 4),
            raw_storage_cost=round(raw_storage, 4),
            raw_network_cost=round(raw_network, 4),
            compute_cost=round(compute_cost, 4),
            storage_cost=round(storage_cost, 4),
            network_cost=round(network_cost, 4),
            total_cost=round(total_cost, 4),
            currency=self.currency,
            estimated=True,
            assumption_id=self.assumption_id,
            assumption_version=self.assumption_version,
        )

    def estimate_fleet(
        self,
        servers: list[dict],
        cpu_required: float,
        ram_required: float,
        storage_required: float,
        network_required: float,
        runtime_hours: float,
    ) -> list[dict]:
        """
        Estimate cost for placing a workload on every candidate server.
        Returns a list sorted by total_cost ascending.

        Args:
            servers: List of server dicts with 'server_name', 'region'
            (other args same as estimate())

        Returns:
            List of {server_name, region, ...cost breakdown}
        """
        results = []
        for sv in servers:
            region = sv.get("region", "default")
            bd = self.estimate(
                cpu_required, ram_required, storage_required,
                network_required, runtime_hours, region
            )
            results.append({
                "server_name": sv.get("server_name", "unknown"),
                "region": region,
                **bd.to_api_response(),
            })
        return sorted(results, key=lambda x: x["total_cost"])

    def compare_regions(
        self,
        cpu_required: float,
        ram_required: float,
        storage_required: float,
        network_required: float,
        runtime_hours: float,
    ) -> list[dict]:
        """
        Compare estimated cost across all configured regions.
        Returns list sorted by total_cost ascending (cheapest first).
        """
        results = []
        for region in self.region_multipliers:
            if region == "default":
                continue
            bd = self.estimate(
                cpu_required, ram_required, storage_required,
                network_required, runtime_hours, region
            )
            results.append({
                "region": region,
                "total_cost": bd.total_cost,
                "compute_cost": bd.compute_cost,
                "storage_cost": bd.storage_cost,
                "network_cost": bd.network_cost,
                "region_multiplier": bd.region_multiplier,
                "currency": bd.currency,
            })
        return sorted(results, key=lambda x: x["total_cost"])


# ─── DB-aware engine factory ───────────────────────────────────────────────────

def get_active_engine(db) -> CostEngine:
    """
    Load the active PricingAssumption from the DB and return a CostEngine.
    Falls back to defaults if no active assumption exists.

    Args:
        db: SQLAlchemy Session

    Returns:
        CostEngine configured with the active pricing assumption
    """
    from app.models.pricing import PricingAssumption
    record = (
        db.query(PricingAssumption)
        .filter(PricingAssumption.is_active == True)
        .order_by(PricingAssumption.created_at.desc())
        .first()
    )
    if record:
        logger.debug(f"Loaded pricing assumption: {record.name} v{record.version}")
        return CostEngine.from_db_record(record)

    logger.warning("No active pricing assumption in DB — using built-in defaults")
    return CostEngine.with_defaults()


def save_estimate(db, breakdown: CostBreakdown, workload_id: str = None, server_id: str = None):
    """
    Persist a CostBreakdown to the cost_estimates table.

    Args:
        db:          SQLAlchemy Session
        breakdown:   CostBreakdown from engine.estimate()
        workload_id: Optional FK to workloads table
        server_id:   Optional FK to servers table

    Returns:
        CostEstimate ORM instance
    """
    from app.models.pricing import CostEstimate
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()
    record = CostEstimate(
        id=str(uuid.uuid4()),
        pricing_assumption_id=breakdown.assumption_id or "default",
        workload_id=workload_id,
        server_id=server_id,
        cpu_required=breakdown.cpu_required,
        ram_required=breakdown.ram_required,
        storage_required=breakdown.storage_required,
        network_required=breakdown.network_required,
        runtime_hours=breakdown.runtime_hours,
        region=breakdown.region,
        compute_cost=breakdown.compute_cost,
        storage_cost=breakdown.storage_cost,
        network_cost=breakdown.network_cost,
        total_cost=breakdown.total_cost,
        currency=breakdown.currency,
        estimated=breakdown.estimated,
        status="pending",
        created_at=now,
        updated_at=now,
    )
    db.add(record)
    return record
