"""
Baseline Allocation Strategies
=================================
Implements 4 single-objective baselines for experimental comparison (RQ5):

  B1 — Static (Round-Robin): ignores all objectives
  B2 — Cost-Only: minimizes monetary cost
  B3 — Energy-Aware: minimizes energy consumption
  B4 — Carbon-Aware: minimizes carbon emissions

Each baseline uses the same MultiObjectiveOptimizer engine but with
extreme weight settings that effectively collapse to a single objective.
"""

from app.optimization.engine import (
    MultiObjectiveOptimizer,
    WorkloadInput,
    ServerInput,
    OptimizationResult,
    AllocationDecision,
)
from app.energy.model import compute_energy
from app.carbon.calculator import compute_carbon_emissions
from app.cost.calculator import compute_allocation_cost
import time
import logging

logger = logging.getLogger(__name__)


class StaticRoundRobinBaseline:
    """B1: Round-robin allocation — ignores all objectives, for fairness baseline."""

    def optimize(
        self,
        workloads: list[WorkloadInput],
        servers: list[ServerInput],
        run_id: str = "baseline_static",
    ) -> OptimizationResult:
        start = time.perf_counter()
        allocations = []
        active = [s for s in servers if s.cpu_capacity > 0]

        for i, wl in enumerate(workloads):
            sv = active[i % len(active)]
            e = compute_energy(sv.idle_power, sv.max_power, 50.0, wl.runtime_hours, sv.pue)
            carbon = compute_carbon_emissions(e.pue_adjusted_kwh, sv.region, sv.carbon_intensity)
            cost = compute_allocation_cost(sv.cost_per_hour, wl.runtime_hours)
            allocations.append(AllocationDecision(
                workload_id=wl.id, workload_name=wl.name,
                server_id=sv.id, provider=sv.provider, region=sv.region,
                instance_type=sv.instance_type, instance_count=1,
                estimated_cost_usd=cost["total_cost_usd"],
                estimated_energy_kwh=e.pue_adjusted_kwh,
                estimated_carbon_gco2e=carbon,
                objective_score=0.5, sla_risk="Medium",
            ))

        return OptimizationResult(
            run_id=run_id, strategy="Static",
            solve_time_ms=(time.perf_counter() - start) * 1000,
            status="Completed", allocations=allocations,
            total_cost_usd=sum(a.estimated_cost_usd for a in allocations),
            total_energy_kwh=sum(a.estimated_energy_kwh for a in allocations),
            total_carbon_gco2e=sum(a.estimated_carbon_gco2e for a in allocations),
        )


class CostOnlyBaseline(MultiObjectiveOptimizer):
    """B2: Cost-only allocation (w_cost=1, all others=0)."""
    def __init__(self):
        super().__init__(
            strategy="Custom",
            weight_cost=1.0, weight_energy=0.0,
            weight_carbon=0.0, weight_sla=0.0,
        )
        self.strategy = "CostOnly"


class EnergyAwareBaseline(MultiObjectiveOptimizer):
    """B3: Energy-only allocation (w_energy=1, all others=0)."""
    def __init__(self):
        super().__init__(
            strategy="Custom",
            weight_cost=0.0, weight_energy=1.0,
            weight_carbon=0.0, weight_sla=0.0,
        )
        self.strategy = "EnergyAware"


class CarbonAwareBaseline(MultiObjectiveOptimizer):
    """B4: Carbon-only allocation (w_carbon=1, all others=0)."""
    def __init__(self):
        super().__init__(
            strategy="Custom",
            weight_cost=0.0, weight_energy=0.0,
            weight_carbon=1.0, weight_sla=0.0,
        )
        self.strategy = "CarbonAware"


def run_all_baselines(
    workloads: list[WorkloadInput],
    servers: list[ServerInput],
) -> dict[str, OptimizationResult]:
    """
    Run all 4 baselines and the multi-objective optimizer for comparison.
    Returns a dict keyed by strategy name.
    """
    from app.optimization.engine import MultiObjectiveOptimizer as MO

    results = {}
    strategies = {
        "Static":       StaticRoundRobinBaseline(),
        "CostOnly":     CostOnlyBaseline(),
        "EnergyAware":  EnergyAwareBaseline(),
        "CarbonAware":  CarbonAwareBaseline(),
        "MultiObjective": MO(strategy="Balanced"),
    }

    for name, optimizer in strategies.items():
        logger.info(f"Running baseline: {name}")
        results[name] = optimizer.optimize(workloads, servers, run_id=f"baseline_{name.lower()}")

    return results
