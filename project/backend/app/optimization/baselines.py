"""
Baseline Allocation Strategies
=================================
Implements 4 single-objective baselines for experimental comparison:

  B1 — Static (Round-Robin): ignores all objectives
  B2 — Cost-Only: minimizes monetary cost (w_cost=1.0)
  B3 — Energy-Aware: minimizes energy consumption (w_energy=1.0)
  B4 — Carbon-Aware: minimizes carbon emissions (w_carbon=1.0)
"""

from app.optimization.engine import (
    MultiObjectiveOptimizer,
    WorkloadInput,
    ServerInput,
    OptimizationResult,
    AllocationDecision,
)
import time
import logging

logger = logging.getLogger(__name__)


class StaticRoundRobinBaseline:
    """B1: Round-robin allocation — spreads workloads evenly regardless of metrics."""

    def optimize(
        self,
        workloads: list[WorkloadInput],
        servers: list[ServerInput],
        run_id: str = "baseline_static",
    ) -> OptimizationResult:
        start = time.perf_counter()
        allocations = []
        active = [s for s in servers if s.cpu_capacity > 0]
        if not active:
            active = servers

        for i, wl in enumerate(workloads):
            sv = active[i % len(active)]
            cpu_frac = wl.cpu_required / max(0.5, sv.cpu_capacity)
            cost = sv.cost_per_hour * cpu_frac * wl.runtime_hours
            
            # Simplified static energy & carbon calculation
            power_w = (cpu_frac * sv.idle_power) + (cpu_frac * (sv.max_power - sv.idle_power) * 0.5)
            energy_kwh = (power_w * wl.runtime_hours / 1000.0) * sv.pue
            carbon_g = energy_kwh * (sv.carbon_intensity or 500.0) + (cpu_frac * 2.0 * wl.runtime_hours)
            
            origin = MultiObjectiveOptimizer.get_workload_origin(wl.name)
            rtt = MultiObjectiveOptimizer.get_latency_rtt(origin, sv.region)

            allocations.append(AllocationDecision(
                workload_id=wl.id,
                workload_name=wl.name,
                server_id=sv.id,
                server_name=sv.name,
                provider=sv.provider,
                region=sv.region,
                instance_type=sv.instance_type,
                instance_count=1,
                estimated_cost_usd=round(cost, 4),
                estimated_energy_kwh=round(energy_kwh, 4),
                estimated_carbon_gco2e=round(carbon_g, 2),
                latency_ms=round(rtt, 1),
                objective_score=0.5,
                sla_risk="Low" if rtt < 100 else "Medium",
                allocation_reason="Static Round-Robin: circular allocation without metric awareness",
                feasible=True
            ))

        total_cost = round(sum(a.estimated_cost_usd for a in allocations), 4)
        total_energy = round(sum(a.estimated_energy_kwh for a in allocations), 4)
        total_carbon = round(sum(a.estimated_carbon_gco2e for a in allocations), 2)
        avg_lat = round(sum(a.latency_ms for a in allocations) / max(1, len(allocations)), 1)

        return OptimizationResult(
            run_id=run_id,
            strategy="Static",
            solve_time_ms=round((time.perf_counter() - start) * 1000, 2),
            status="Completed",
            total_cost_usd=total_cost,
            total_energy_kwh=total_energy,
            total_carbon_gco2e=total_carbon,
            avg_latency_ms=avg_lat,
            sla_violations=0,
            allocations=allocations,
        )


class CostOnlyBaseline(MultiObjectiveOptimizer):
    """B2: Cost-only allocation (w_cost=1, all others=0)."""
    def __init__(self):
        super().__init__(
            strategy="CostOnly",
            weight_cost=1.0, weight_energy=0.0,
            weight_carbon=0.0, weight_sla=0.0,
        )


class EnergyAwareBaseline(MultiObjectiveOptimizer):
    """B3: Energy-only allocation (w_energy=1, all others=0)."""
    def __init__(self):
        super().__init__(
            strategy="EnergyAware",
            weight_cost=0.0, weight_energy=1.0,
            weight_carbon=0.0, weight_sla=0.0,
        )


class CarbonAwareBaseline(MultiObjectiveOptimizer):
    """B4: Carbon-only allocation (w_carbon=1, all others=0)."""
    def __init__(self):
        super().__init__(
            strategy="CarbonAware",
            weight_cost=0.0, weight_energy=0.0,
            weight_carbon=1.0, weight_sla=0.0,
        )


def run_all_baselines(
    workloads: list[WorkloadInput],
    servers: list[ServerInput],
) -> dict[str, OptimizationResult]:
    """
    Run all 4 baselines for experimental comparison.
    Returns a dict keyed by strategy name.
    """
    results = {}
    strategies = {
        "Static":       StaticRoundRobinBaseline(),
        "CostOnly":     CostOnlyBaseline(),
        "EnergyAware":  EnergyAwareBaseline(),
        "CarbonAware":  CarbonAwareBaseline(),
    }

    for name, optimizer in strategies.items():
        results[name] = optimizer.optimize(workloads, servers, run_id=f"baseline_{name.lower()}")

    return results
