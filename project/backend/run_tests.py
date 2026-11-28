"""
Standalone test runner for core optimizer modules.
No SQLAlchemy, FastAPI, or pydantic required.
Tests: energy model, carbon calculator, cost calculator, optimization engine, baselines.
"""
import sys
import os
import traceback

# Add backend root to path
sys.path.insert(0, os.path.dirname(__file__))

PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"

results = []

def run_test(name, fn):
    try:
        fn()
        print(f"  {PASS}  {name}")
        results.append((name, True, None))
    except Exception as e:
        print(f"  {FAIL}  {name}")
        print(f"         {type(e).__name__}: {e}")
        results.append((name, False, traceback.format_exc()))


# ─── Energy Model Tests ────────────────────────────────────────────────────────
from app.energy.model import compute_power, compute_energy, estimate_workload_utilization

print("\n── Energy Model ─────────────────────────────────────────")

def t_power_idle():
    assert compute_power(100, 400, 0) == 100.0
run_test("power at 0% = idle_power", t_power_idle)

def t_power_max():
    assert compute_power(100, 400, 100) == 400.0
run_test("power at 100% = max_power", t_power_max)

def t_power_mid():
    assert compute_power(100, 400, 50) == 250.0
run_test("power at 50% = midpoint (250W)", t_power_mid)

def t_power_clamp_low():
    assert compute_power(100, 400, -20) == 100.0
run_test("power clamped at 0% min", t_power_clamp_low)

def t_power_clamp_high():
    assert compute_power(100, 400, 150) == 400.0
run_test("power clamped at 100% max", t_power_clamp_high)

def t_energy_positive():
    r = compute_energy(100, 400, 50, 1.0, pue=1.5)
    assert r.energy_kwh > 0 and r.pue_adjusted_kwh > r.energy_kwh
run_test("energy kWh positive, PUE > raw", t_energy_positive)

def t_energy_pue_scaling():
    r1 = compute_energy(100, 400, 50, 1.0, pue=1.0)
    r2 = compute_energy(100, 400, 50, 1.0, pue=2.0)
    assert abs(r2.pue_adjusted_kwh - r1.pue_adjusted_kwh * 2.0) < 1e-9
run_test("PUE doubles the adjusted energy", t_energy_pue_scaling)

def t_energy_duration():
    r1 = compute_energy(100, 400, 50, 1.0, pue=1.0)
    r2 = compute_energy(100, 400, 50, 2.0, pue=1.0)
    assert abs(r2.energy_kwh - r1.energy_kwh * 2.0) < 1e-9
run_test("energy scales linearly with duration", t_energy_duration)

def t_util_increases():
    new_u = estimate_workload_utilization(4, 32, current_utilization_percent=20)
    assert new_u > 20
run_test("utilization increases after workload placement", t_util_increases)

def t_util_cap():
    new_u = estimate_workload_utilization(1000, 32, current_utilization_percent=90)
    assert new_u == 100.0
run_test("utilization capped at 100%", t_util_cap)


# ─── Carbon Calculator Tests ───────────────────────────────────────────────────
from app.carbon.calculator import (
    get_carbon_intensity, compute_carbon_emissions,
    carbon_savings_vs_baseline, rank_regions_by_carbon,
    STATIC_CARBON_INTENSITY
)

print("\n── Carbon Calculator ────────────────────────────────────")

def t_mumbai_high():
    ci = get_carbon_intensity("ap-south-1")
    assert ci > 500
run_test("ap-south-1 (India) intensity > 500 gCO₂e/kWh", t_mumbai_high)

def t_belgium_low():
    ci = get_carbon_intensity("europe-west1")
    assert ci < 100
run_test("europe-west1 (Belgium) intensity < 100 gCO₂e/kWh", t_belgium_low)

def t_canada_lowest():
    ci = get_carbon_intensity("ca-central-1")
    assert ci < 30
run_test("ca-central-1 (Canada QC) intensity < 30 gCO₂e/kWh", t_canada_lowest)

def t_live_overrides():
    ci = get_carbon_intensity("ap-south-1", live_intensity=42.0)
    assert ci == 42.0
run_test("live intensity overrides static fallback", t_live_overrides)

def t_unknown_region_default():
    ci = get_carbon_intensity("totally-unknown-region")
    assert ci == STATIC_CARBON_INTENSITY["default"]
run_test("unknown region returns global default", t_unknown_region_default)

def t_emissions_proportional():
    e1 = compute_carbon_emissions(1.0, "ap-south-1")
    e2 = compute_carbon_emissions(2.0, "ap-south-1")
    assert abs(e2 - e1 * 2.0) < 1e-6
run_test("emissions proportional to energy", t_emissions_proportional)

def t_rank_ascending():
    ranked = rank_regions_by_carbon(["ap-south-1", "europe-west1", "ca-central-1"])
    vals = [r["carbon_intensity_gco2_kwh"] for r in ranked]
    assert vals == sorted(vals)
run_test("rank_regions returns ascending order", t_rank_ascending)

def t_savings_50pct():
    s = carbon_savings_vs_baseline(500.0, 1000.0)
    assert s["absolute_savings_gco2e"] == 500.0
    assert s["percentage_reduction"] == 50.0
run_test("50% carbon savings calculated correctly", t_savings_50pct)


# ─── Cost Calculator Tests ─────────────────────────────────────────────────────
from app.cost.calculator import compute_allocation_cost, select_best_instance

print("\n── Cost Calculator ──────────────────────────────────────")

def t_cost_positive():
    r = compute_allocation_cost(0.17, 2.0, instance_count=1)
    assert r["total_cost_usd"] > 0
run_test("allocation cost positive", t_cost_positive)

def t_cost_scales_with_count():
    r1 = compute_allocation_cost(0.17, 2.0, instance_count=1)
    r2 = compute_allocation_cost(0.17, 2.0, instance_count=2)
    assert abs(r2["total_cost_usd"] - r1["total_cost_usd"] * 2) < 1e-9
run_test("cost scales linearly with instance count", t_cost_scales_with_count)

def t_inr_conversion():
    r = compute_allocation_cost(1.0, 1.0, 1)
    assert r["total_cost_inr"] > r["total_cost_usd"]
run_test("INR conversion > USD cost", t_inr_conversion)

def t_instance_selection():
    r = select_best_instance(4, 8)
    assert r is not None
    assert r["cpu"] >= 4 and r["ram"] >= 8
run_test("select_best_instance satisfies requirements", t_instance_selection)

def t_no_oversized_selection():
    r = select_best_instance(4, 8)
    all_r = select_best_instance(16, 64)
    # Small req should not pick largest instance
    if r and all_r:
        assert r["price_usd_hr"] <= all_r["price_usd_hr"]
run_test("cheapest fitting instance selected", t_no_oversized_selection)


# ─── Optimization Engine Tests ─────────────────────────────────────────────────
from app.optimization.engine import (
    MultiObjectiveOptimizer, WorkloadInput, ServerInput, WEIGHT_PROFILES
)
from app.optimization.baselines import (
    StaticRoundRobinBaseline, CostOnlyBaseline,
    EnergyAwareBaseline, CarbonAwareBaseline, run_all_baselines
)

print("\n── Optimization Engine ──────────────────────────────────")

def make_workloads():
    return [
        WorkloadInput("wl-1", "Batch ETL", 4, 8, 100, 0.1, 2.0, 5, "Medium", "Batch"),
        WorkloadInput("wl-2", "Critical SVC", 8, 16, 200, 0.5, 1.0, 9, "Critical", "Interactive"),
        WorkloadInput("wl-3", "Low Backup", 2, 4, 500, 0.2, 4.0, 2, "Low", "Batch"),
    ]

def make_servers():
    return [
        ServerInput("sv-1", "AWS Mumbai", "AWS", "ap-south-1", "c7i.xlarge",
                    32, 64, 1000, 10, 20, 30, 100, 400, 1.4, 0.17, 0.08, 708.0),
        ServerInput("sv-2", "GCP Belgium", "GCP", "europe-west1", "n2-standard-4",
                    16, 32, 500, 5, 10, 20, 80, 300, 1.1, 0.19, 0.15, 76.0),
    ]

def t_balanced_completes():
    opt = MultiObjectiveOptimizer(strategy="Balanced")
    r = opt.optimize(make_workloads(), make_servers(), run_id="t1")
    assert r.status == "Completed"
run_test("Balanced strategy completes", t_balanced_completes)

def t_all_workloads_assigned():
    opt = MultiObjectiveOptimizer(strategy="Balanced")
    r = opt.optimize(make_workloads(), make_servers(), run_id="t2")
    assigned = {a.workload_id for a in r.allocations}
    assert assigned == {"wl-1", "wl-2", "wl-3"}
run_test("all 3 workloads get allocation decisions", t_all_workloads_assigned)

def t_aggregates_nonnegative():
    opt = MultiObjectiveOptimizer(strategy="Balanced")
    r = opt.optimize(make_workloads(), make_servers(), run_id="t3")
    assert r.total_cost_usd >= 0
    assert r.total_energy_kwh >= 0
    assert r.total_carbon_gco2e >= 0
run_test("aggregate cost/energy/carbon non-negative", t_aggregates_nonnegative)

def t_all_weight_profiles():
    for profile in WEIGHT_PROFILES:
        opt = MultiObjectiveOptimizer(strategy=profile)
        r = opt.optimize(make_workloads(), make_servers(), run_id=f"t-{profile}")
        assert r.status == "Completed", f"Profile {profile} failed"
run_test("all 5 weight profiles complete successfully", t_all_weight_profiles)

def t_capacity_infeasible():
    tiny = [ServerInput("tiny", "Tiny", "Private", "default", None,
                        1, 1, 10, 1, 0, 0, 50, 100, 1.5, 0.01, 0.05, None)]
    opt = MultiObjectiveOptimizer(strategy="Balanced")
    r = opt.optimize(make_workloads(), tiny, run_id="t-tiny")
    infeasible = [a for a in r.allocations if not a.feasible]
    assert len(infeasible) > 0
run_test("capacity constraints detected (infeasible on tiny server)", t_capacity_infeasible)

def t_solve_time_recorded():
    opt = MultiObjectiveOptimizer(strategy="Balanced")
    r = opt.optimize(make_workloads(), make_servers(), run_id="t-time")
    assert r.solve_time_ms >= 0
run_test("solve time is recorded", t_solve_time_recorded)

def t_carbon_min_lower_than_cost_only():
    r_carbon = MultiObjectiveOptimizer("CarbonMinimized").optimize(make_workloads(), make_servers(), "c1")
    r_cost = MultiObjectiveOptimizer("CostOptimized").optimize(make_workloads(), make_servers(), "c2")
    # Belgium (CI=76) vs Mumbai (CI=708) — carbon optimizer should prefer Belgium
    assert r_carbon.total_carbon_gco2e <= r_cost.total_carbon_gco2e * 1.1
run_test("CarbonMinimized ≤ CostOptimized carbon (within 10%)", t_carbon_min_lower_than_cost_only)

def t_custom_weights():
    opt = MultiObjectiveOptimizer(strategy="Custom",
                                   weight_cost=1.0, weight_energy=0.0,
                                   weight_carbon=0.0, weight_sla=0.0)
    r = opt.optimize(make_workloads(), make_servers(), "custom")
    assert r.status == "Completed"
run_test("Custom weight configuration completes", t_custom_weights)


print("\n── Baselines ────────────────────────────────────────────")

def t_static_assigns_all():
    b = StaticRoundRobinBaseline()
    r = b.optimize(make_workloads(), make_servers())
    assert len(r.allocations) == 3
run_test("StaticRoundRobin assigns all 3 workloads", t_static_assigns_all)

def t_all_baselines_complete():
    results = run_all_baselines(make_workloads(), make_servers())
    expected = {"Static", "CostOnly", "EnergyAware", "CarbonAware", "MultiObjective"}
    assert set(results.keys()) == expected
    for name, r in results.items():
        assert r.status == "Completed", f"{name} not completed"
run_test("all 5 baselines (Static/Cost/Energy/Carbon/Multi) complete", t_all_baselines_complete)

def t_baselines_produce_metrics():
    results = run_all_baselines(make_workloads(), make_servers())
    for name, r in results.items():
        assert r.total_cost_usd >= 0, f"{name}: cost negative"
        assert r.total_energy_kwh >= 0, f"{name}: energy negative"
        assert r.total_carbon_gco2e >= 0, f"{name}: carbon negative"
run_test("all baselines produce non-negative aggregate metrics", t_baselines_produce_metrics)


# ─── Prediction Module Tests ───────────────────────────────────────────────────
from app.prediction.demand_forecaster import forecast_carbon_intensity

print("\n── Prediction / Demand Forecaster ───────────────────────")

def t_forecast_length():
    r = forecast_carbon_intensity([300, 280, 260, 240, 220], horizon_hours=24)
    assert len(r.predicted_carbon_intensity) == 24
run_test("forecast returns correct horizon length", t_forecast_length)

def t_forecast_low_windows():
    # All-low input should produce many low-carbon windows
    r = forecast_carbon_intensity([50] * 48, horizon_hours=24, low_carbon_threshold=200)
    assert len(r.low_carbon_windows) > 0
run_test("low-carbon windows detected with low CI history", t_forecast_low_windows)

def t_forecast_confidence_bounds():
    r = forecast_carbon_intensity([300, 280, 260], horizon_hours=12)
    for i in range(12):
        assert r.confidence_low[i] <= r.predicted_carbon_intensity[i] <= r.confidence_high[i]
run_test("confidence bounds straddle predicted values", t_forecast_confidence_bounds)


# ─── Summary ─────────────────────────────────────────────────────────────────
passed = sum(1 for _, ok, _ in results if ok)
failed = sum(1 for _, ok, _ in results if not ok)

print(f"\n{'='*55}")
print(f"  RESULTS: {passed} passed, {failed} failed  (total {len(results)})")
print(f"{'='*55}")

if failed > 0:
    print("\nFailed tests:")
    for name, ok, tb in results:
        if not ok:
            print(f"\n  ✗ {name}")
            print(tb)
    sys.exit(1)
else:
    print("  ✓ All tests passed!")
