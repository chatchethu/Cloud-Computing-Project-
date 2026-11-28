"""Test suite for the multi-objective optimization engine."""

import pytest
from app.optimization.engine import (
    MultiObjectiveOptimizer, WorkloadInput, ServerInput, WEIGHT_PROFILES
)
from app.optimization.baselines import (
    StaticRoundRobinBaseline, CostOnlyBaseline,
    EnergyAwareBaseline, CarbonAwareBaseline, run_all_baselines
)


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_workloads():
    return [
        WorkloadInput(
            id="wl-1", name="Batch ETL Job",
            cpu_required=4, ram_required=8, storage_required=100,
            network_required=0.1, runtime_hours=2.0,
            priority=5, sla_level="Medium", workload_type="Batch",
        ),
        WorkloadInput(
            id="wl-2", name="Critical Analytics",
            cpu_required=8, ram_required=16, storage_required=200,
            network_required=0.5, runtime_hours=1.0,
            priority=9, sla_level="Critical", workload_type="Interactive",
        ),
        WorkloadInput(
            id="wl-3", name="Low-Priority Backup",
            cpu_required=2, ram_required=4, storage_required=500,
            network_required=0.2, runtime_hours=4.0,
            priority=2, sla_level="Low", workload_type="Batch",
        ),
    ]


@pytest.fixture
def sample_servers():
    return [
        ServerInput(
            id="sv-1", name="AWS Mumbai",
            provider="AWS", region="ap-south-1",
            instance_type="c7i.xlarge",
            cpu_capacity=32, ram_capacity=64,
            storage_capacity=1000, network_capacity=10,
            cpu_utilization=20, ram_utilization=30,
            idle_power=100, max_power=400, pue=1.4,
            cost_per_hour=0.17, electricity_price=0.08,
            carbon_intensity=708.0,
        ),
        ServerInput(
            id="sv-2", name="GCP Belgium",
            provider="GCP", region="europe-west1",
            instance_type="n2-standard-4",
            cpu_capacity=16, ram_capacity=32,
            storage_capacity=500, network_capacity=5,
            cpu_utilization=10, ram_utilization=20,
            idle_power=80, max_power=300, pue=1.1,
            cost_per_hour=0.19, electricity_price=0.15,
            carbon_intensity=76.0,
        ),
    ]


# ─── Engine Tests ──────────────────────────────────────────────────────────────

class TestMultiObjectiveOptimizer:

    def test_balanced_produces_allocations(self, sample_workloads, sample_servers):
        opt = MultiObjectiveOptimizer(strategy="Balanced")
        result = opt.optimize(sample_workloads, sample_servers, run_id="test-1")
        assert result.status == "Completed"
        assert len(result.allocations) == len(sample_workloads)

    def test_all_workloads_assigned(self, sample_workloads, sample_servers):
        opt = MultiObjectiveOptimizer(strategy="Balanced")
        result = opt.optimize(sample_workloads, sample_servers, run_id="test-2")
        assigned_ids = {a.workload_id for a in result.allocations}
        expected_ids = {w.id for w in sample_workloads}
        assert assigned_ids == expected_ids

    def test_aggregates_are_positive(self, sample_workloads, sample_servers):
        opt = MultiObjectiveOptimizer(strategy="Balanced")
        result = opt.optimize(sample_workloads, sample_servers, run_id="test-3")
        assert result.total_cost_usd >= 0
        assert result.total_energy_kwh >= 0
        assert result.total_carbon_gco2e >= 0

    def test_carbon_minimized_lower_carbon_than_cost_only(self, sample_workloads, sample_servers):
        carbon_opt = MultiObjectiveOptimizer(strategy="CarbonMinimized")
        cost_opt = MultiObjectiveOptimizer(strategy="CostOptimized")
        r_carbon = carbon_opt.optimize(sample_workloads, sample_servers, run_id="c1")
        r_cost = cost_opt.optimize(sample_workloads, sample_servers, run_id="c2")
        # Carbon-minimized should allocate more to low-carbon region (GCP Belgium)
        # In this fixture setup GCP Belgium has CI=76 vs AWS Mumbai CI=708
        assert r_carbon.total_carbon_gco2e <= r_cost.total_carbon_gco2e * 1.1  # allow 10% margin

    def test_capacity_constraints_respected(self, sample_workloads, sample_servers):
        # Server with very small capacity should cause infeasible allocations
        tiny_server = [ServerInput(
            id="tiny", name="Tiny", provider="Private", region="default",
            instance_type=None, cpu_capacity=1, ram_capacity=1,
            storage_capacity=10, network_capacity=1,
            cpu_utilization=0, ram_utilization=0,
            idle_power=50, max_power=100, pue=1.5,
            cost_per_hour=0.01, electricity_price=0.05,
            carbon_intensity=None,
        )]
        opt = MultiObjectiveOptimizer(strategy="Balanced")
        result = opt.optimize(sample_workloads, tiny_server, run_id="tiny-test")
        infeasible = [a for a in result.allocations if not a.feasible]
        assert len(infeasible) > 0, "Expected infeasible allocations with tiny server"

    def test_solve_time_recorded(self, sample_workloads, sample_servers):
        opt = MultiObjectiveOptimizer(strategy="Balanced")
        result = opt.optimize(sample_workloads, sample_servers, run_id="t-time")
        assert result.solve_time_ms >= 0


class TestBaselines:

    def test_all_baselines_run(self, sample_workloads, sample_servers):
        results = run_all_baselines(sample_workloads, sample_servers)
        assert set(results.keys()) == {
            "Static", "CostOnly", "EnergyAware", "CarbonAware", "MultiObjective"
        }

    def test_all_baselines_complete(self, sample_workloads, sample_servers):
        results = run_all_baselines(sample_workloads, sample_servers)
        for name, r in results.items():
            assert r.status == "Completed", f"{name} did not complete"

    def test_static_assigns_all(self, sample_workloads, sample_servers):
        b = StaticRoundRobinBaseline()
        result = b.optimize(sample_workloads, sample_servers)
        assert len(result.allocations) == len(sample_workloads)
