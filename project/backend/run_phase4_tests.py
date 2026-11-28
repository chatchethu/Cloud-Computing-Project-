"""
Phase 4 — Power Model & Simulated Data Center Tests
=====================================================
Tests the power model formula, fleet properties, and SimulatedDataCenter.
No DB or external deps required.

Run from backend/:
    python run_phase4_tests.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"
results = []


def run_test(name, fn):
    try:
        fn()
        print(f"  {PASS}  {name}")
        results.append((name, True))
    except AssertionError as e:
        print(f"  {FAIL}  {name}")
        print(f"         → {e}")
        results.append((name, False))
    except Exception as e:
        print(f"  {FAIL}  {name}  [{type(e).__name__}]")
        print(f"         → {e}")
        results.append((name, False))


# ── Imports ────────────────────────────────────────────────────────────────────
from app.simulation.power_model import (
    compute_power, compute_energy, compute_carbon_emissions,
    energy_proportionality_ratio, power_curve,
)
from app.simulation.fleet import SIMULATED_SERVERS
from app.simulation.datacenter import SimulatedDataCenter


# ══════════════════════════════════════════════════════════════════════════════
# 1. Power Model Formula  P(u) = P_idle + (P_max - P_idle) × u
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Power Model: P(u) = P_idle + (P_max - P_idle) × u ───")

def t_example_from_spec():
    """Exact example from the Phase 4 spec: P_idle=120, P_max=300, u=50% → 210 W"""
    r = compute_power(120, 300, 50)
    assert r.server_power_w == 210.0, f"Expected 210.0 W, got {r.server_power_w}"
run_test("spec example: P(50%) = 120 + (300-120)×0.5 = 210 W", t_example_from_spec)

def t_zero_utilization():
    r = compute_power(120, 300, 0)
    assert r.server_power_w == 120.0, f"Expected 120.0, got {r.server_power_w}"
run_test("P(0%) = P_idle = 120 W", t_zero_utilization)

def t_full_utilization():
    r = compute_power(120, 300, 100)
    assert r.server_power_w == 300.0, f"Expected 300.0, got {r.server_power_w}"
run_test("P(100%) = P_max = 300 W", t_full_utilization)

def t_linearity():
    """Power must increase linearly — midpoint at 25% should be 1/4 between idle and max"""
    r25 = compute_power(120, 300, 25)
    expected = 120 + (300 - 120) * 0.25
    assert abs(r25.server_power_w - expected) < 0.001, f"Expected {expected}, got {r25.server_power_w}"
run_test("P(25%) = 120 + 180×0.25 = 165 W (linearity check)", t_linearity)

def t_pue_multiplied():
    r = compute_power(120, 300, 50, pue=1.4)
    assert abs(r.datacenter_power_w - 210 * 1.4) < 0.001, \
        f"Expected {210*1.4}, got {r.datacenter_power_w}"
run_test("PUE=1.4 multiplies server power: 210 × 1.4 = 294 W", t_pue_multiplied)

def t_pue_unity():
    r = compute_power(120, 300, 50, pue=1.0)
    assert r.server_power_w == r.datacenter_power_w, "PUE=1 should give server==datacenter power"
run_test("PUE=1.0 → server_power == datacenter_power", t_pue_unity)

def t_utilization_clamped_low():
    r = compute_power(120, 300, -10)
    assert r.server_power_w == 120.0, "Negative utilization should clamp to idle"
run_test("utilization < 0 clamped to 0% (returns P_idle)", t_utilization_clamped_low)

def t_utilization_clamped_high():
    r = compute_power(120, 300, 150)
    assert r.server_power_w == 300.0, "Utilization > 100 should clamp to max"
run_test("utilization > 100 clamped to 100% (returns P_max)", t_utilization_clamped_high)

def t_energy_scales_with_time():
    e1 = compute_energy(120, 300, 50, 1.0, pue=1.0)
    e2 = compute_energy(120, 300, 50, 2.0, pue=1.0)
    assert abs(e2.raw_energy_kwh - e1.raw_energy_kwh * 2) < 1e-9
run_test("energy scales linearly with runtime (2h = 2× 1h)", t_energy_scales_with_time)

def t_energy_value_correct():
    """210 W × 1 h / 1000 = 0.21 kWh"""
    e = compute_energy(120, 300, 50, 1.0, pue=1.0)
    assert abs(e.raw_energy_kwh - 0.21) < 1e-6, f"Expected 0.21 kWh, got {e.raw_energy_kwh}"
run_test("energy at 50% load for 1h = 0.21 kWh", t_energy_value_correct)

def t_carbon_formula():
    """carbon_kg = (energy_kwh × carbon_intensity) / 1000"""
    carbon = compute_carbon_emissions(1.0, 708.0)
    assert abs(carbon - 0.708) < 1e-6, f"Expected 0.708 kg, got {carbon}"
run_test("1 kWh × 708 gCO₂e/kWh = 0.708 kg CO₂e", t_carbon_formula)

def t_proportionality_ratio():
    """Server with idle=120, max=300 → ratio = 1 - 120/300 = 0.6"""
    r = energy_proportionality_ratio(120, 300)
    assert abs(r - 0.6) < 0.001, f"Expected 0.6, got {r}"
run_test("energy proportionality ratio = 1 - P_idle/P_max = 0.6", t_proportionality_ratio)

def t_power_curve_length():
    curve = power_curve(120, 300, steps=11)
    assert len(curve) == 11, f"Expected 11 points, got {len(curve)}"
run_test("power_curve returns 11 points (0%→100% in 10% steps)", t_power_curve_length)

def t_power_curve_monotonic():
    curve = power_curve(120, 300, steps=11)
    powers = [c["server_power_w"] for c in curve]
    assert powers == sorted(powers), "Power curve must be monotonically increasing"
run_test("power curve is monotonically increasing", t_power_curve_monotonic)

def t_power_curve_endpoints():
    curve = power_curve(120, 300, steps=11)
    assert curve[0]["server_power_w"] == 120.0
    assert curve[-1]["server_power_w"] == 300.0
run_test("power curve: first=P_idle, last=P_max", t_power_curve_endpoints)


# ══════════════════════════════════════════════════════════════════════════════
# 2. Fleet Definition
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Fleet Definition ─────────────────────────────────────")

def t_fleet_count():
    assert len(SIMULATED_SERVERS) == 50, f"Expected 50 servers, got {len(SIMULATED_SERVERS)}"
run_test("fleet has exactly 50 servers", t_fleet_count)

def t_unique_names():
    names = [s["server_name"] for s in SIMULATED_SERVERS]
    assert len(names) == len(set(names)), "Server names must be unique"
run_test("all server names are unique", t_unique_names)

def t_five_regions():
    regions = set(s["region"] for s in SIMULATED_SERVERS)
    expected = {"ap-south-1", "ap-southeast-1", "eu-central-1", "europe-west1", "ca-central-1"}
    assert regions == expected, f"Expected 5 regions, got: {regions}"
run_test("fleet spans exactly 5 regions", t_five_regions)

def t_five_tiers():
    tiers = set(s["tier"] for s in SIMULATED_SERVERS)
    expected = {"Small", "Medium", "Large", "HighMemory", "ComputeOptimized"}
    assert tiers == expected, f"Expected 5 tiers, got: {tiers}"
run_test("fleet has exactly 5 server tiers", t_five_tiers)

def t_tier_counts():
    from collections import Counter
    counts = Counter(s["tier"] for s in SIMULATED_SERVERS)
    assert counts["Small"] == 10,           f"Expected 10 Small, got {counts['Small']}"
    assert counts["Medium"] == 15,          f"Expected 15 Medium, got {counts['Medium']}"
    assert counts["Large"] == 10,           f"Expected 10 Large, got {counts['Large']}"
    assert counts["HighMemory"] == 10,      f"Expected 10 HighMemory, got {counts['HighMemory']}"
    assert counts["ComputeOptimized"] == 5, f"Expected 5 ComputeOptimized, got {counts['ComputeOptimized']}"
run_test("tier counts: S=10, M=15, L=10, HM=10, CO=5", t_tier_counts)

def t_max_gt_idle_all():
    bad = [s["server_name"] for s in SIMULATED_SERVERS if s["max_power"] <= s["idle_power"]]
    assert not bad, f"max_power ≤ idle_power for: {bad}"
run_test("max_power > idle_power for all 50 servers", t_max_gt_idle_all)

def t_pue_valid_all():
    bad = [s["server_name"] for s in SIMULATED_SERVERS if s["pue"] < 1.0]
    assert not bad, f"PUE < 1.0 for: {bad}"
run_test("PUE ≥ 1.0 for all 50 servers", t_pue_valid_all)

def t_compute_optimized_in_low_carbon():
    low_carbon = {"europe-west1", "ca-central-1", "eu-central-1"}
    bad = [s["server_name"] for s in SIMULATED_SERVERS
           if s["tier"] == "ComputeOptimized" and s["region"] not in low_carbon]
    assert not bad, f"ComputeOptimized servers in high-carbon regions: {bad}"
run_test("ComputeOptimized servers placed in low-carbon regions only", t_compute_optimized_in_low_carbon)

def t_capacity_positive():
    for s in SIMULATED_SERVERS:
        for f in ["cpu_capacity", "ram_capacity", "storage_capacity", "network_capacity"]:
            assert s[f] > 0, f"{s['server_name']}.{f} = {s[f]} (should be > 0)"
run_test("all capacity fields positive for all 50 servers", t_capacity_positive)

def t_region_server_counts():
    from collections import Counter
    counts = Counter(s["region"] for s in SIMULATED_SERVERS)
    for region, count in counts.items():
        assert count >= 2, f"Region {region} has only {count} server(s)"
run_test("each region has ≥ 2 servers", t_region_server_counts)


# ══════════════════════════════════════════════════════════════════════════════
# 3. SimulatedDataCenter
# ══════════════════════════════════════════════════════════════════════════════
print("\n── SimulatedDataCenter ──────────────────────────────────")

dc = SimulatedDataCenter(seed=42)

def t_dc_loads_50():
    snap = dc.snapshot()
    assert len(snap) == 50, f"Expected 50 servers, got {len(snap)}"
run_test("SimulatedDataCenter loads 50 servers", t_dc_loads_50)

def t_all_have_power():
    snap = dc.snapshot()
    for sv in snap:
        assert sv["power_watts"] >= sv["idle_power"] * sv["pue"], \
            f"{sv['server_name']}: power {sv['power_watts']} < idle×PUE"
run_test("all servers: power_watts ≥ idle_power × PUE", t_all_have_power)

def t_utilization_realistic():
    snap = dc.snapshot()
    for sv in snap:
        assert 0 <= sv["cpu_utilization"] <= 100, f"{sv['server_name']} CPU%={sv['cpu_utilization']}"
        assert 0 <= sv["ram_utilization"] <= 100
        assert 0 <= sv["network_utilization"] <= 100
run_test("all utilization values in [0, 100]", t_utilization_realistic)

def t_available_servers_filter():
    available = dc.available_servers(cpu_req=4, ram_req=8)
    assert len(available) > 0, "Expected at least some servers to be available"
    for sv in available:
        assert sv.available_cpu >= 4
        assert sv.available_ram >= 8
run_test("available_servers() returns servers meeting requirements", t_available_servers_filter)

def t_no_server_for_huge_req():
    available = dc.available_servers(cpu_req=9999, ram_req=9999)
    assert len(available) == 0, "Should have no servers for impossible requirements"
run_test("available_servers() returns empty for impossible requirements", t_no_server_for_huge_req)

def t_fleet_summary_structure():
    summary = dc.fleet_summary()
    required = ["total_servers", "total_fleet_power_w", "avg_cpu_utilization_pct",
                "weighted_carbon_intensity_gco2_kwh", "by_region", "by_tier"]
    for k in required:
        assert k in summary, f"Missing key in fleet_summary: {k}"
run_test("fleet_summary() returns all required fields", t_fleet_summary_structure)

def t_fleet_power_positive():
    summary = dc.fleet_summary()
    assert summary["total_fleet_power_w"] > 0
run_test("fleet total power > 0 W", t_fleet_power_positive)

def t_fleet_carbon_weighted():
    summary = dc.fleet_summary()
    ci = summary["weighted_carbon_intensity_gco2_kwh"]
    # Should be between lowest (Canada=19) and highest (India=708)
    assert 19 <= ci <= 708, f"Weighted CI={ci} out of expected range"
run_test("weighted carbon intensity within [19, 708] gCO₂e/kWh", t_fleet_carbon_weighted)

def t_get_server_by_name():
    sv = dc.get_server("CO1-BEL-01")
    assert sv is not None, "Expected CO1-BEL-01 to be found"
    assert sv.tier == "ComputeOptimized"
    assert sv.region == "europe-west1"
run_test("get_server('CO1-BEL-01') returns correct server", t_get_server_by_name)

def t_get_server_missing():
    sv = dc.get_server("DOES-NOT-EXIST")
    assert sv is None, "Expected None for missing server"
run_test("get_server() returns None for unknown server", t_get_server_missing)

def t_power_breakdown_sorted():
    rows = dc.power_breakdown()
    powers = [r["power_watts"] for r in rows]
    assert powers == sorted(powers, reverse=True), "Power breakdown must be sorted desc"
run_test("power_breakdown() sorted by power descending", t_power_breakdown_sorted)

def t_telemetry_batch_size():
    batch = dc.generate_telemetry_batch(hours=24, interval_minutes=15)
    # 50 servers × 24h × 4 intervals/h = 4800
    assert len(batch) == 50 * 4 * 24, f"Expected {50*4*24}, got {len(batch)}"
run_test(f"telemetry batch: 50 servers × 96 intervals = 4,800 records", t_telemetry_batch_size)

def t_telemetry_timestamps_ordered():
    batch = dc.generate_telemetry_batch(hours=2, interval_minutes=15)
    sv1 = [r for r in batch if r["server_name"] == "S1-MUM-01"]
    timestamps = [r["timestamp"] for r in sv1]
    assert timestamps == sorted(timestamps), "Timestamps must be in ascending order"
run_test("telemetry timestamps are in ascending order per server", t_telemetry_timestamps_ordered)

def t_tick_changes_utilization():
    dc2 = SimulatedDataCenter(seed=99)
    before = [sv["cpu_utilization"] for sv in dc2.snapshot()]
    dc2.tick(hours=6)
    after = [sv["cpu_utilization"] for sv in dc2.snapshot()]
    assert before != after, "Tick should change utilization"
run_test("tick(6h) changes server utilization values", t_tick_changes_utilization)

def t_servers_by_region():
    mumbai = dc.servers_by_region("ap-south-1")
    assert len(mumbai) > 0, "Expected servers in ap-south-1"
    assert all(sv.region == "ap-south-1" for sv in mumbai)
run_test("servers_by_region('ap-south-1') returns correct servers", t_servers_by_region)

def t_servers_by_tier():
    large = dc.servers_by_tier("Large")
    assert len(large) == 10, f"Expected 10 Large servers, got {len(large)}"
run_test("servers_by_tier('Large') returns exactly 10 servers", t_servers_by_tier)

def t_carbon_savings_between_regions():
    """Belgium servers should emit ~37× less CO₂ than Mumbai servers."""
    dc2 = SimulatedDataCenter(seed=42)
    mumbai = dc2.servers_by_region("ap-south-1")
    belgium = dc2.servers_by_region("europe-west1")
    assert mumbai[0].carbon_intensity == 708.0
    assert belgium[0].carbon_intensity == 76.0
    ratio = mumbai[0].carbon_intensity / belgium[0].carbon_intensity
    assert ratio > 9, f"Expected Mumbai/Belgium CI ratio > 9, got {ratio:.1f}"
run_test("Mumbai carbon intensity > 9× Belgium (demonstrates placement value)", t_carbon_savings_between_regions)


# ── Summary ────────────────────────────────────────────────────────────────────
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)

print(f"\n{'='*55}")
print(f"  RESULTS: {passed} passed, {failed} failed  (total {len(results)})")
print(f"{'='*55}")

if failed:
    print("\nFailed tests:")
    for name, ok in results:
        if not ok:
            print(f"  ✗ {name}")
    sys.exit(1)
else:
    print("  ✓ All Phase 4 tests passed!")
