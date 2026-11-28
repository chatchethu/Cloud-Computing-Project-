"""
Phase 3 Validation Script
==========================
Proves:
  1. Real workload execution on Hyderabad (ap-south-2, i-07cd48c11a85f8c78).
  2. Real workload execution on Mumbai (ap-south-1, i-01f1e67c6e1719f60).
  3. Real workload execution on Frankfurt (eu-central-1, i-05d29a9481e8a30c4).
  4. Workload routing via Central Router (ap-south-2).
  5. Workload history persistence (SQLite on-disk history).

Usage:
    cd backend
    python phase3_validate.py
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

# ---------------------------------------------------------------------------
# Step 1: Real Workload Execution on All Three Regions
# ---------------------------------------------------------------------------
banner("STEP 1: Execute Real Workloads on All 3 Regional Workers")

from app.aws.workloads import execute_workload_on_worker, route_workload_via_router, get_workload_history

regions = [
    ("ap-south-2",  "Hyderabad", "i-07cd48c11a85f8c78"),
    ("ap-south-1",  "Mumbai",    "i-01f1e67c6e1719f60"),
    ("eu-central-1","Frankfurt", "i-05d29a9481e8a30c4"),
]

worker_results = []
for region, location, expected_instance_id in regions:
    print(f"\n  ── Triggering workload on {region} ({location}) ──")
    try:
        t0 = time.time()
        res = execute_workload_on_worker(region, iterations=150000, traffic_type="project_test")
        dur = round(time.time() - t0, 2)
        print(f"  Execution finished in {dur}s")

        all_pass &= check("Status", res.get("execution_status"), "completed")
        all_pass &= check("Instance ID", res.get("instance_id"), expected_instance_id)
        all_pass &= check("Region", res.get("region"), region)
        check("Completed Iterations", res.get("completed_iterations"))
        check("Worker Processing (ms)", res.get("worker_processing_ms"))
        check("Checksum", res.get("result_checksum"))
        check("Worker Timestamp", res.get("worker_timestamp"))
        worker_results.append(res)
    except Exception as exc:
        print(f"  ❌ FAIL on {region}: {exc}")
        all_pass = False

# ---------------------------------------------------------------------------
# Step 2: Routing via Central Router (Hyderabad)
# ---------------------------------------------------------------------------
banner("STEP 2: Execute Workload via Central Router (Automatic Decision)")

try:
    route_res = route_workload_via_router(iterations=100000, mode="automatic", traffic_type="project_test")
    all_pass &= check("Router Status", route_res.get("status"), "completed")
    dec = route_res.get("routing_decision", {})
    check("Selected Region", dec.get("selected_region"))
    check("Assigned Instance", dec.get("instance_id"))
    check("Workload ID", route_res.get("workload_id"))
    check("Processing Time (ms)", dec.get("worker_processing_ms"))
except Exception as exc:
    print(f"  ❌ FAIL on Router: {exc}")
    all_pass = False

# ---------------------------------------------------------------------------
# Step 3: Verify Workload History Persistence
# ---------------------------------------------------------------------------
banner("STEP 3: Verify Workload History Persistence (SQLite on Hyderabad)")

try:
    history = get_workload_history(limit=10)
    count = history.get("count", 0)
    records = history.get("workloads", [])
    all_pass &= check("History Records Found", count > 0, True)
    print(f"  Retrieved {len(records)} recent workload executions from workload_history.db:")
    for idx, w in enumerate(records[:3], 1):
        print(f"    [{idx}] ID: {w.get('workload_id')} | Region: {w.get('selected_region')} | Status: {w.get('status')} | Time: {w.get('timestamp')}")
except Exception as exc:
    print(f"  ❌ FAIL fetching history: {exc}")
    all_pass = False

# ---------------------------------------------------------------------------
# Final Result
# ---------------------------------------------------------------------------
banner("PHASE 3 VALIDATION SUMMARY")
if all_pass:
    print("  ✅ ALL CHECKS PASSED — Phase 3 Real Workload Execution & Routing is Operational!")
else:
    print("  ❌ SOME CHECKS FAILED — Check the output above.")
    sys.exit(1)
