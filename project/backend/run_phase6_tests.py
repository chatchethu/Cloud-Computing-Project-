"""
Phase 6 — Test Suite: Energy Engine
=====================================
Tests for:
  1. Exact spec example: P=210W, 2h, PUE=1.4 → IT=0.42, Facility=0.588
  2. Power model: P(u) = P_idle + (P_max - P_idle) × u
  3. IT energy formula: E = P × t / 1000
  4. Facility energy: F = E × PUE
  5. estimate_from_power() — explicit watt input
  6. estimate() — model-computed
  7. PUE comparison scenarios
  8. Fleet energy aggregation
  9. Error handling (bad inputs)
  10. API response structure

No DB/FastAPI dependencies required.
Run from backend/:
    python run_phase6_tests.py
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
        print(f"  {FAIL}  {name}  [{type(e).__name__}: {e}]")
        results.append((name, False))


from app.energy.engine import EnergyEngine, DEFAULT_PUE_BY_REGION

eng = EnergyEngine(idle_power_w=120, max_power_w=300, default_pue=1.4)


# ══════════════════════════════════════════════════════════════════════════════
# 1. Exact Spec Examples
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Phase 6 Spec Example: P=210W, 2h, PUE=1.4 ───────────")

def t_spec_explicit_power():
    """
    Phase 6 spec example (Mode A):
        Power=210W, Runtime=2h, PUE=1.4
        IT   = 210 × 2 / 1000 = 0.42 kWh
        Fac  = 0.42 × 1.4 = 0.588 kWh
    """
    bd = eng.estimate_from_power(power_w=210, runtime_hours=2, pue=1.4)
    assert abs(bd.it_energy_kwh - 0.42) < 1e-9, \
        f"IT energy: expected 0.42, got {bd.it_energy_kwh}"
    assert abs(bd.facility_energy_kwh - 0.588) < 1e-9, \
        f"Facility energy: expected 0.588, got {bd.facility_energy_kwh}"
run_test("spec example (explicit power): IT=0.42, Facility=0.588 kWh", t_spec_explicit_power)

def t_spec_model_power():
    """
    Phase 6 spec example (Mode B — via P(u) model):
        P_idle=120, P_max=300, u=50% → P = 120 + (300-120)×0.5 = 210W
        IT   = 210 × 2 / 1000 = 0.42 kWh
        Fac  = 0.42 × 1.4 = 0.588 kWh
    """
    bd = eng.estimate(utilization_percent=50, runtime_hours=2, pue=1.4)
    assert abs(bd.power_w - 210.0) < 0.001, \
        f"P(50%) should be 210W, got {bd.power_w}W"
    assert abs(bd.it_energy_kwh - 0.42) < 1e-9, \
        f"IT energy: expected 0.42, got {bd.it_energy_kwh}"
    assert abs(bd.facility_energy_kwh - 0.588) < 1e-9, \
        f"Facility energy: expected 0.588, got {bd.facility_energy_kwh}"
run_test("spec example (P(u) model): same result → IT=0.42, Facility=0.588 kWh", t_spec_model_power)

def t_pue_14():
    bd = eng.estimate(utilization_percent=50, runtime_hours=2, pue=1.4)
    assert bd.pue == 1.4
run_test("pue field matches input (1.4)", t_pue_14)

def t_estimated_flag():
    bd = eng.estimate(utilization_percent=50, runtime_hours=2, pue=1.4)
    assert bd.estimated is True
run_test("estimated=True on all engine outputs", t_estimated_flag)


# ══════════════════════════════════════════════════════════════════════════════
# 2. IT Energy Formula: E = P × t / 1000
# ══════════════════════════════════════════════════════════════════════════════
print("\n── IT Energy: E = P × t / 1000 ─────────────────────────")

def t_it_energy_1kw_1h():
    bd = eng.estimate_from_power(1000, 1.0, pue=1.0)
    assert abs(bd.it_energy_kwh - 1.0) < 1e-9, f"1000W × 1h / 1000 = 1 kWh, got {bd.it_energy_kwh}"
run_test("1000 W × 1h / 1000 = 1.0 kWh", t_it_energy_1kw_1h)

def t_it_energy_100w_10h():
    bd = eng.estimate_from_power(100, 10.0, pue=1.0)
    assert abs(bd.it_energy_kwh - 1.0) < 1e-9, f"100W × 10h / 1000 = 1 kWh, got {bd.it_energy_kwh}"
run_test("100 W × 10h / 1000 = 1.0 kWh", t_it_energy_100w_10h)

def t_it_energy_proportional_to_power():
    bd1 = eng.estimate_from_power(100, 1.0, pue=1.0)
    bd2 = eng.estimate_from_power(200, 1.0, pue=1.0)
    assert abs(bd2.it_energy_kwh - bd1.it_energy_kwh * 2) < 1e-9
run_test("doubling power doubles IT energy", t_it_energy_proportional_to_power)

def t_it_energy_proportional_to_time():
    bd1 = eng.estimate_from_power(200, 1.0, pue=1.0)
    bd2 = eng.estimate_from_power(200, 3.0, pue=1.0)
    assert abs(bd2.it_energy_kwh - bd1.it_energy_kwh * 3) < 1e-9
run_test("tripling runtime triples IT energy", t_it_energy_proportional_to_time)

def t_zero_power():
    bd = eng.estimate_from_power(0, 1.0, pue=1.0)
    assert bd.it_energy_kwh == 0.0
    assert bd.facility_energy_kwh == 0.0
run_test("0W power → 0 kWh", t_zero_power)


# ══════════════════════════════════════════════════════════════════════════════
# 3. Facility Energy: F = IT × PUE
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Facility Energy: F = IT × PUE ────────────────────────")

def t_pue_1_equals_it():
    bd = eng.estimate_from_power(210, 2, pue=1.0)
    assert abs(bd.facility_energy_kwh - bd.it_energy_kwh) < 1e-9, \
        "PUE=1.0 → facility == IT energy"
run_test("PUE=1.0 → facility_energy = it_energy (no overhead)", t_pue_1_equals_it)

def t_pue_scales_facility():
    bd1 = eng.estimate_from_power(210, 2, pue=1.0)
    bd2 = eng.estimate_from_power(210, 2, pue=1.5)
    expected = bd1.it_energy_kwh * 1.5
    assert abs(bd2.facility_energy_kwh - expected) < 1e-9
run_test("facility_energy = it_energy × PUE (verified with PUE=1.5)", t_pue_scales_facility)

def t_pue_overhead():
    """The overhead = (PUE-1) × IT energy — cooling, UPS, lighting."""
    bd = eng.estimate_from_power(210, 2, pue=1.4)
    overhead = bd.facility_energy_kwh - bd.it_energy_kwh
    expected_overhead = bd.it_energy_kwh * (1.4 - 1.0)
    assert abs(overhead - expected_overhead) < 1e-9
run_test("facility overhead = (PUE-1) × IT energy = 0.168 kWh at PUE=1.4", t_pue_overhead)

def t_facility_gt_it_always():
    for pue in [1.0, 1.1, 1.5, 2.0]:
        bd = eng.estimate_from_power(210, 2, pue=pue)
        assert bd.facility_energy_kwh >= bd.it_energy_kwh, f"PUE={pue}: facility < IT"
run_test("facility_energy_kwh ≥ it_energy_kwh for all PUE ≥ 1", t_facility_gt_it_always)


# ══════════════════════════════════════════════════════════════════════════════
# 4. P(u) Model Integration
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Power Model P(u) Integration ─────────────────────────")

def t_idle_utilization():
    bd = eng.estimate(utilization_percent=0, runtime_hours=1, pue=1.0)
    assert abs(bd.power_w - 120.0) < 0.001, f"P(0%) should be P_idle=120W, got {bd.power_w}"
run_test("P(0%) = P_idle = 120 W", t_idle_utilization)

def t_full_utilization():
    bd = eng.estimate(utilization_percent=100, runtime_hours=1, pue=1.0)
    assert abs(bd.power_w - 300.0) < 0.001, f"P(100%) should be P_max=300W, got {bd.power_w}"
run_test("P(100%) = P_max = 300 W", t_full_utilization)

def t_model_and_explicit_agree():
    """Estimate via model at 50% should match explicit 210W."""
    bd_model    = eng.estimate(utilization_percent=50, runtime_hours=2, pue=1.4)
    bd_explicit = eng.estimate_from_power(210, 2, pue=1.4)
    assert abs(bd_model.it_energy_kwh - bd_explicit.it_energy_kwh) < 1e-9
    assert abs(bd_model.facility_energy_kwh - bd_explicit.facility_energy_kwh) < 1e-9
run_test("model(50% util) and explicit(210W) produce identical energy values", t_model_and_explicit_agree)

def t_energy_proportional_to_utilization_monotonic():
    prev = None
    for u in range(0, 101, 10):
        bd = eng.estimate(utilization_percent=u, runtime_hours=1, pue=1.0)
        if prev is not None:
            assert bd.it_energy_kwh >= prev, f"Energy not monotonic at u={u}%"
        prev = bd.it_energy_kwh
run_test("IT energy increases monotonically with utilization (0→100%)", t_energy_proportional_to_utilization_monotonic)


# ══════════════════════════════════════════════════════════════════════════════
# 5. API Response Structure
# ══════════════════════════════════════════════════════════════════════════════
print("\n── API Response Structure ───────────────────────────────")

def t_spec_required_fields():
    bd = eng.estimate(50, 2, pue=1.4)
    resp = bd.to_api_response()
    for field in ["it_energy_kwh", "pue", "facility_energy_kwh", "estimated"]:
        assert field in resp, f"Missing required field: {field}"
run_test("response has all 4 spec-mandated fields", t_spec_required_fields)

def t_extended_breakdown_present():
    bd = eng.estimate(50, 2, pue=1.4)
    resp = bd.to_api_response()
    assert "power_model" in resp and "energy_model" in resp
    assert "formula_expanded" in resp["power_model"]
    assert "it_formula_expanded" in resp["energy_model"]
    assert "facility_formula_expanded" in resp["energy_model"]
run_test("extended breakdown contains formula strings", t_extended_breakdown_present)

def t_formula_strings_mention_values():
    bd = eng.estimate(50, 2, pue=1.4)
    resp = bd.to_api_response()
    assert "210" in resp["power_model"]["formula_expanded"], \
        "formula_expanded should mention computed power 210W"
    assert "0.42" in resp["energy_model"]["it_formula_expanded"], \
        "it_formula_expanded should mention 0.42 kWh"
run_test("formula_expanded strings contain computed values", t_formula_strings_mention_values)


# ══════════════════════════════════════════════════════════════════════════════
# 6. PUE Comparison
# ══════════════════════════════════════════════════════════════════════════════
print("\n── PUE Comparison ───────────────────────────────────────")

def t_pue_comparison_returns_scenarios():
    scenarios = eng.compare_pue_scenarios(50, 2)
    assert len(scenarios) == 10, f"Expected 10 PUE scenarios, got {len(scenarios)}"
run_test("compare_pue_scenarios() returns 10 scenarios (1.0–2.0)", t_pue_comparison_returns_scenarios)

def t_pue_scenarios_sorted():
    scenarios = eng.compare_pue_scenarios(50, 2)
    fac = [s["facility_energy_kwh"] for s in scenarios]
    assert fac == sorted(fac), "PUE scenarios should be sorted by facility energy"
run_test("PUE scenarios sorted by facility_energy_kwh ascending", t_pue_scenarios_sorted)

def t_pue_1_scenario_it_equals_facility():
    scenarios = eng.compare_pue_scenarios(50, 2)
    pue1 = next(s for s in scenarios if s["pue"] == 1.0)
    assert abs(pue1["facility_energy_kwh"] - pue1["it_energy_kwh"]) < 1e-9
run_test("PUE=1.0 scenario: facility = IT (zero overhead)", t_pue_1_scenario_it_equals_facility)

def t_regional_pue_defaults():
    assert DEFAULT_PUE_BY_REGION["europe-west1"] == 1.10
    assert DEFAULT_PUE_BY_REGION["ca-central-1"] == 1.20
    assert DEFAULT_PUE_BY_REGION["ap-south-1"]   == 1.45
run_test("regional PUE defaults correct (Belgium=1.10, Canada=1.20, India=1.45)", t_regional_pue_defaults)


# ══════════════════════════════════════════════════════════════════════════════
# 7. Fleet Energy
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Fleet Energy ─────────────────────────────────────────")

SERVERS = [
    {"server_name": "S1", "idle_power": 80, "max_power": 200, "pue": 1.1, "region": "europe-west1"},
    {"server_name": "S2", "idle_power": 120, "max_power": 300, "pue": 1.45,"region": "ap-south-1"},
    {"server_name": "S3", "idle_power": 200, "max_power": 500, "pue": 1.20,"region": "ca-central-1"},
]

def t_fleet_total_equals_sum():
    result = eng.fleet_energy(SERVERS, 50, 2)
    per_server_total = sum(sv["facility_energy_kwh"] for sv in result["per_server"])
    assert abs(result["total_facility_kwh"] - per_server_total) < 1e-9
run_test("fleet total_facility_kwh = sum of per-server values", t_fleet_total_equals_sum)

def t_fleet_count():
    result = eng.fleet_energy(SERVERS, 50, 2)
    assert result["server_count"] == len(SERVERS)
run_test("fleet server_count matches input list length", t_fleet_count)

def t_fleet_high_utilization_gt_low():
    low  = eng.fleet_energy(SERVERS, 10, 1)
    high = eng.fleet_energy(SERVERS, 90, 1)
    assert high["total_facility_kwh"] > low["total_facility_kwh"]
run_test("90% utilization fleet uses more energy than 10% fleet", t_fleet_high_utilization_gt_low)


# ══════════════════════════════════════════════════════════════════════════════
# 8. Error Handling
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Error Handling ───────────────────────────────────────")

def t_negative_utilization_raises():
    """Engine raises on invalid input — API layer clamps before calling engine."""
    raised = False
    try:
        eng.estimate(utilization_percent=-10, runtime_hours=1)
    except ValueError:
        raised = True
    assert raised, "Negative utilization should raise ValueError"
run_test("negative utilization raises ValueError (engine validates inputs)", t_negative_utilization_raises)

def t_utilization_over_100_raises():
    raised = False
    try:
        eng.estimate(utilization_percent=150, runtime_hours=1)
    except ValueError:
        raised = True
    assert raised, "Utilization > 100 should raise ValueError"
run_test("utilization > 100 raises ValueError (engine validates inputs)", t_utilization_over_100_raises)

def t_zero_runtime_raises():
    raised = False
    try:
        eng.estimate(50, 0)
    except ValueError:
        raised = True
    assert raised
run_test("runtime_hours=0 raises ValueError", t_zero_runtime_raises)

def t_pue_below_1_raises():
    raised = False
    try:
        eng.estimate(50, 1, pue=0.9)
    except ValueError:
        raised = True
    assert raised
run_test("PUE < 1.0 raises ValueError", t_pue_below_1_raises)

def t_max_le_idle_raises():
    raised = False
    try:
        bad_eng = EnergyEngine(idle_power_w=300, max_power_w=300)
        bad_eng.estimate(50, 1)
    except ValueError:
        raised = True
    assert raised
run_test("max_power_w ≤ idle_power_w raises ValueError", t_max_le_idle_raises)

def t_from_server_classmethod():
    class MockServer:
        idle_power = 120
        max_power  = 300
        pue        = 1.4
        region     = "europe-west1"
    engine2 = EnergyEngine.from_server(MockServer())
    bd = engine2.estimate(50, 2)
    assert abs(bd.it_energy_kwh - 0.42) < 1e-9
run_test("EnergyEngine.from_server() correctly loads server attributes", t_from_server_classmethod)

def t_for_region_classmethod():
    engine2 = EnergyEngine.for_region("europe-west1")
    assert engine2.default_pue == 1.10
run_test("EnergyEngine.for_region('europe-west1') → PUE=1.10", t_for_region_classmethod)

def t_source_is_power_model():
    bd = eng.estimate(50, 2)
    assert bd.source == "power_model"
run_test("source='power_model' on all engine estimates", t_source_is_power_model)


# ── Summary ────────────────────────────────────────────────────────────────────
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)

print(f"\n{'='*55}")
print(f"  RESULTS: {passed} passed, {failed} failed  (total {len(results)})")
print(f"{'='*55}")

if failed:
    for name, ok in results:
        if not ok: print(f"  ✗ {name}")
    sys.exit(1)
else:
    print("  ✓ All Phase 6 tests passed!")
