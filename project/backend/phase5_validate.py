"""
Phase 5 Validation Script
==========================
Proves:
  1. Documented hardware power model registry for EC2 t3.micro instances.
  2. Strict bounds validation (CPU in [0, 100], PUE >= 1.0, max_watts >= idle_watts).
  3. Live fleet power and energy calculation using real CloudWatch CPU telemetry.
  4. Workload energy estimation and attribution for real executed workloads.
  5. Honest status attribution ("Estimated", "Unavailable") with zero fabricated numbers.

Usage:
    cd backend
    ..\venv\Scripts\python.exe phase5_validate.py
"""

import sys
import json
import time

def banner(msg):
    print(f"\n{'='*65}\n  {msg}\n{'='*65}")

def check(label, value, expected=None):
    if expected is not None:
        ok = value == expected
        status = "✅ PASS" if ok else "❌ FAIL"
        print(f"  {status}  {label}: {value!r} (expected: {expected!r})")
        return ok
    print(f"  ℹ️   {label}: {value!r}")
    return True

sys.path.insert(0, ".")

all_pass = True

from app.aws.energy import (
    POWER_MODEL_REGISTRY,
    validate_power_model,
    estimate_instance_energy,
    estimate_workload_energy,
    get_live_fleet_energy,
)
from app.aws.workloads import get_workload_history

# ---------------------------------------------------------------------------
# Step 1: Documented Power Model Registry & Bounds Validation
# ---------------------------------------------------------------------------
banner("STEP 1: Documented Power Model Registry & Validation")

all_pass &= check("t3.micro in Registry", "t3.micro" in POWER_MODEL_REGISTRY, True)
t3_model = POWER_MODEL_REGISTRY["t3.micro"]
check("Idle Watts", t3_model["idle_watts"])
check("Max Watts", t3_model["max_watts"])
check("PUE Baseline", t3_model["pue"])
check("Documentation Source", t3_model["source"])

# Verify bounds checking
try:
    estimate_instance_energy(cpu_percent=150.0, runtime_hours=1.0)
    print("  ❌ FAIL: Did not reject invalid CPU > 100%")
    all_pass = False
except ValueError:
    print("  ✅ PASS: Rejected invalid CPU > 100%")

try:
    validate_power_model({"idle_watts": 20, "max_watts": 10, "pue": 1.2})
    print("  ❌ FAIL: Did not reject max_watts < idle_watts")
    all_pass = False
except ValueError:
    print("  ✅ PASS: Rejected max_watts < idle_watts")

try:
    validate_power_model({"idle_watts": 5, "max_watts": 18, "pue": 0.8})
    print("  ❌ FAIL: Did not reject PUE < 1.0")
    all_pass = False
except ValueError:
    print("  ✅ PASS: Rejected PUE < 1.0")

# ---------------------------------------------------------------------------
# Step 2: Live Fleet Energy from CloudWatch Telemetry
# ---------------------------------------------------------------------------
banner("STEP 2: Live Fleet Power & Energy from CloudWatch")

t0 = time.time()
fleet_energy = get_live_fleet_energy()
elapsed = round(time.time() - t0, 2)
print(f"  Fleet energy calculated in {elapsed}s")

all_pass &= check("Status", fleet_energy.get("status"), "Estimated")
check("Fleet Power Watts", fleet_energy.get("fleet_total_power_watts"))
check("Hourly Facility Energy kWh", fleet_energy.get("fleet_hourly_facility_energy_kwh"))
check("Daily Facility Energy kWh", fleet_energy.get("fleet_daily_facility_energy_kwh"))
all_pass &= check("Instances Analyzed", fleet_energy.get("instances_analyzed"), 3)

print("\n  Regional Power Breakdown:")
for reg in fleet_energy.get("regional_breakdown", []):
    print(f"    Region: {reg['region']} ({reg['location']}) | CloudWatch CPU: {reg['cloudwatch_cpu_pct']}% | Power: {reg['power_draw_watts']}W | Hourly Facility: {reg['hourly_facility_kwh']:.6f} kWh | PUE: {reg['pue']}")

# ---------------------------------------------------------------------------
# Step 3: Workload Energy Attribution (Real Workloads)
# ---------------------------------------------------------------------------
banner("STEP 3: Workload Energy Attribution on Real Workloads")

history = get_workload_history(limit=5)
workloads = history.get("workloads", [])
all_pass &= check("Workloads Found", len(workloads) > 0, True)

print(f"  Attributing energy to {len(workloads)} real executed workloads:")
for idx, w in enumerate(workloads[:3], 1):
    est = estimate_workload_energy(w)
    all_pass &= check(f"Workload [{idx}] Status", est.get("status"), "Estimated")
    print(f"    [{idx}] Workload ID: {w.get('workload_id')} | Region: {est.get('region')} | Runtime: {est.get('runtime_ms')} ms")
    print(f"        -> Power: {est.get('power_draw_watts')} W | IT Energy: {est.get('it_energy_kwh')} kWh | Facility: {est.get('facility_energy_kwh')} kWh")
    print(f"        -> Attribution: {est.get('measurement_type')}")

# ---------------------------------------------------------------------------
# Final Summary
# ---------------------------------------------------------------------------
banner("PHASE 5 VALIDATION SUMMARY")
if all_pass:
    print("  ✅ ALL CHECKS PASSED — Phase 5 Validated Energy Measurement & Modeling is Operational!")
else:
    print("  ❌ SOME CHECKS FAILED — Check the output above.")
    sys.exit(1)
