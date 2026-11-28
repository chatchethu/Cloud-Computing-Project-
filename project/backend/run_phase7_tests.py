"""
Phase 7 — Test Suite: Carbon Intelligence Engine
==================================================
Tests for:
  1. Exact Phase 7 spec: 0.588 kWh × 320 gCO2e/kWh = 188.16 gCO2e
  2. Static regional lookup (India = 708, Belgium = 76)
  3. Regional comparison ranking (Cleanest → Dirtiest)
  4. Carbon savings calculator (India → Belgium)
  5. Temporal Optimizer (find_best_window) — Diurnal swing logic

Run from backend/:
    python run_phase7_tests.py
"""

import sys, os, math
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

from app.carbon.intelligence import CarbonIntelligence, PROJECT_REGIONS
ci = CarbonIntelligence()

# ══════════════════════════════════════════════════════════════════════════════
# 1. Exact Spec Example
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Phase 7 Spec Example: Energy=0.588, Intensity=320 ───")

def t_spec_carbon_formula():
    """
    Phase 7 spec:
    Energy = 0.588 kWh
    Carbon intensity = 320 gCO2e/kWh
    CO2e = 0.588 * 320 = 188.16 gCO2e (0.18816 kgCO2e)
    """
    r = ci.calculate(energy_kwh=0.588, carbon_intensity_gco2_kwh=320)
    assert abs(r.carbon_gco2 - 188.16) < 1e-4, f"Expected 188.16, got {r.carbon_gco2}"
    assert abs(r.carbon_kg - 0.18816) < 1e-6, f"Expected 0.18816, got {r.carbon_kg}"
run_test("spec example: 0.588 kWh × 320 gCO2e/kWh = 188.16 gCO2e", t_spec_carbon_formula)


# ══════════════════════════════════════════════════════════════════════════════
# 2. Regional Lookups
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Regional intensity mappings ────────────────────────")

def t_india_vs_belgium():
    # ap-south-1 = 708, europe-west1 = 76
    r_ind = ci.calculate_for_region(1.0, "ap-south-1")
    r_bel = ci.calculate_for_region(1.0, "europe-west1")
    assert r_ind.carbon_gco2 == 708.0
    assert r_bel.carbon_gco2 == 76.0
run_test("calculate_for_region retrieves exact static values (India=708, Belgium=76)", t_india_vs_belgium)


# ══════════════════════════════════════════════════════════════════════════════
# 3. Spatial Optimization (RQ4)
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Spatial Optimization / Savings (RQ4) ────────────────")

def t_compare_regions():
    rows = ci.compare_regions(1.0)
    assert len(rows) == len(PROJECT_REGIONS), "Should evaluate all 5 regions"
    # Cleanest first (Canada 19, Belgium 76)
    assert rows[0].region == "ca-central-1"
    assert rows[1].region == "europe-west1"
    # Dirtiest last (India 708)
    assert rows[-1].region == "ap-south-1"
run_test("compare_regions ranks cleanest to dirtiest correctly", t_compare_regions)

def t_carbon_savings():
    sav = ci.carbon_savings(1.0, "ap-south-1", "europe-west1")
    assert sav["from_carbon_gco2"] == 708.0
    assert sav["to_carbon_gco2"] == 76.0
    assert sav["saving_gco2"] == 632.0
    assert abs(sav["saving_pct"] - 89.27) < 0.1  # 632/708 ~ 89.27%
run_test("carbon_savings quantifies India → Belgium switch (89% reduction)", t_carbon_savings)


# ══════════════════════════════════════════════════════════════════════════════
# 4. Temporal Optimization (RQ2) - Radovanovic et al.
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Temporal Optimization (RQ2) ─────────────────────────")

def t_find_best_window():
    win = ci.find_best_window(1.0, "eu-central-1")
    assert len(win.hourly_profile) == 24
    # With Sinusoidal model, lowest is at hr=4, highest at hr=16
    assert win.best_hour == 4.0
    assert win.worst_hour == 16.0
    assert win.best_carbon_gco2 < win.worst_carbon_gco2
    assert win.temporal_saving_gco2 > 0
run_test("find_best_window analytical model (trough at 4 AM, peak at 4 PM)", t_find_best_window)

def t_optimal_placement():
    opt = ci.optimal_placement(1.0)
    assert opt["optimal_region"] == "ca-central-1" # Cleanest region
    assert opt["optimal_hour"] == 4.0              # Cleanest hour in that region
    assert opt["worst_region"] == "ap-south-1"
    assert opt["worst_hour"] == 16.0
run_test("optimal_placement evaluates 120 combos to find global min/max", t_optimal_placement)


# ── Summary ────────────────────────────────────────────────────────────────────
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
print(f"\n{'='*55}")
print(f"  RESULTS: {passed} passed, {failed} failed  (total {len(results)})")
print(f"{'='*55}")

if failed:
    sys.exit(1)
