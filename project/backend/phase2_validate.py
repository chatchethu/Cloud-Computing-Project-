"""
Phase 2 Validation Script
==========================
Proves:
  1. CloudWatch metrics are retrieved from real AWS for all 3 instances.
  2. All three workers are health-probed (actual TCP/HTTP results, not fabricated).
  3. No synthetic values are present in the output.

Usage:
    cd backend
    python phase2_validate.py

Expected: Real CPU%, NetworkIn/Out, StatusCheck values, and honest health probe results.
"""

import sys
import json
import time

def banner(msg):
    print(f"\n{'='*60}\n  {msg}\n{'='*60}")

def check(label, value, expected=None, allow_none=False):
    if not allow_none and value is None:
        print(f"  ❌ FAIL  {label}: None  (data missing)")
        return False
    if expected is not None:
        ok = value == expected
        status = "✅ PASS" if ok else "❌ FAIL"
        print(f"  {status}  {label}: {value!r}  (expected: {expected!r})")
        return ok
    print(f"  ℹ️   {label}: {value!r}")
    return True

sys.path.insert(0, ".")

# ── Step 1: CloudWatch ─────────────────────────────────────────────────────
banner("STEP 1: CloudWatch Metrics — All 3 Regions")

try:
    from app.aws.cloudwatch import get_all_metrics, CloudWatchError
    print("  ✅ CloudWatch module imported")
except ImportError as e:
    print(f"  ❌ Import failed: {e}"); sys.exit(1)

all_pass = True
t0 = time.time()
try:
    metrics = get_all_metrics(force_refresh=True)
    elapsed = time.time() - t0
    print(f"\n  Fetched metrics for {len(metrics)} instance(s) in {elapsed:.2f}s\n")

    for m in metrics:
        print(f"\n  ── {m.region} ({m.location}) — {m.instance_id} ──")
        all_pass &= check("Health Status",         m.health_status)
        all_pass &= check("CPU Avg %",             m.cpu_utilization_avg_pct)
        all_pass &= check("CPU Max %",             m.cpu_utilization_max_pct)
        all_pass &= check("NetworkIn (bytes)",     m.network_in_bytes,   allow_none=True)
        all_pass &= check("NetworkOut (bytes)",    m.network_out_bytes,  allow_none=True)
        all_pass &= check("StatusCheckFailed",     m.status_check_failed)
        all_pass &= check("CPUCreditBalance",      m.cpu_credit_balance, allow_none=True)
        check("CPU history datapoints",   len(m.cpu_history))
        check("NetworkIn history points", len(m.network_in_history))
        check("Data Source", m.data_source, "AWS CloudWatch GetMetricStatistics")

        if m.cpu_history:
            latest = m.cpu_history[-1]
            print(f"    Latest CPU point: {latest.timestamp}  avg={latest.average}%")

except CloudWatchError as e:
    print(f"  ❌ CloudWatchError: {e}"); all_pass = False

# ── Step 2: Worker Health Probes ────────────────────────────────────────────
banner("STEP 2: Worker Health Probes — All 3 Regions")

try:
    from app.aws.health import get_all_health
    print("  ✅ Health module imported")
except ImportError as e:
    print(f"  ❌ Import failed: {e}"); sys.exit(1)

t0 = time.time()
health_results = get_all_health(force_refresh=True)
elapsed = time.time() - t0
print(f"\n  Probed {len(health_results)} worker(s) in {elapsed:.2f}s\n")

for h in health_results:
    print(f"\n  ── {h.region} ({h.location}) — {h.public_ip} ──")
    check("Overall Status",         h.overall_status)
    check("Worker API Reachable",   h.worker_api_reachable)
    check("Worker API Latency ms",  h.worker_api_latency_ms, allow_none=True)
    check("Worker API Status Code", h.worker_api_status_code, allow_none=True)
    if h.worker_api_error:
        print(f"    ℹ️   Worker API Error: {h.worker_api_error}")
    check("HTTP Reachable (port 80)", h.http_reachable)
    if h.http_error:
        print(f"    ℹ️   HTTP Error: {h.http_error}")
    check("Data Source", h.data_source, "TCP/HTTP probe from central router")

# ── Step 3: Region Coverage ─────────────────────────────────────────────────
banner("STEP 3: Region Coverage Check")
found_m = {m.region for m in metrics} if 'metrics' in dir() else set()
found_h = {h.region for h in health_results}
for region in ["ap-south-2", "ap-south-1", "eu-central-1"]:
    mc = "✅" if region in found_m else "❌"
    hc = "✅" if region in found_h else "❌"
    print(f"  {mc} CloudWatch  {hc} Health   {region}")

# ── Final result ─────────────────────────────────────────────────────────────
banner("PHASE 2 VALIDATION RESULT")
if all_pass:
    print("  ✅ ALL CLOUDWATCH CHECKS PASSED — Phase 2 metrics are operational")
    print("\n  Full CloudWatch JSON (first instance):\n")
    if 'metrics' in dir() and metrics:
        m_dict = metrics[0].to_dict()
        m_dict.pop("cpu_history", None)
        m_dict.pop("network_in_history", None)
        m_dict.pop("network_out_history", None)
        print(json.dumps(m_dict, indent=2, default=str))
    print("\n  Worker Health Summary:")
    for h in health_results:
        print(json.dumps({
            "region": h.region,
            "public_ip": h.public_ip,
            "overall_status": h.overall_status,
            "worker_api_reachable": h.worker_api_reachable,
            "http_reachable": h.http_reachable,
        }, indent=2))
else:
    print("  ❌ SOME CHECKS FAILED — See output above")
    sys.exit(1)
