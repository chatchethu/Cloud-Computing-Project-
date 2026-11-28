"""
Phase 10 Validation Script: Monitoring and Operational Alerts
============================================================
Validates multi-region operational alerting against real live telemetry:
1. Status check failures (EC2 host/instance degradation)
2. CPU Burst Credit balance depletion (T3 throttling alert)
3. High CPU utilization warnings & critical thresholds
4. Daily Cost Explorer budget threshold alerts
5. Grid carbon intensity advisories (CEA 708 gCO2e/kWh vs threshold)
6. FastAPI endpoints: GET /, GET /summary, POST /evaluate
"""

import sys
import os
import json

backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

from fastapi.testclient import TestClient
from app.main import app
from app.aws.alerts import (
    evaluate_operational_alerts,
    DEFAULT_CPU_CREDIT_CRITICAL,
    DEFAULT_CPU_CREDIT_WARNING,
    DEFAULT_CPU_UTIL_CRITICAL,
    DEFAULT_CPU_UTIL_WARNING,
    DEFAULT_DAILY_BUDGET_USD,
    DEFAULT_CARBON_HIGH_THRESHOLD,
)

client = TestClient(app)

def run_phase10_validation():
    print("=" * 70)
    print("GREENCLOUD OS — PHASE 10: MONITORING & OPERATIONAL ALERTS VALIDATION")
    print("=" * 70)

    # -------------------------------------------------------------
    # Test 1: Real-World Baseline Evaluation
    # -------------------------------------------------------------
    print("\n[TEST 1] Running operational alert evaluation with default thresholds...")
    baseline = evaluate_operational_alerts()
    
    print(f"  Fleet Health Status: {baseline['fleet_health']}")
    print(f"  Total Alerts:        {baseline['total_alerts']}")
    print(f"  Critical Alerts:     {baseline['critical_count']}")
    print(f"  Warning Alerts:      {baseline['warning_count']}")
    print(f"  Info Alerts:         {baseline['info_count']}")
    
    assert "timestamp" in baseline, "Missing timestamp"
    assert baseline["fleet_health"] in ["HEALTHY", "DEGRADED", "CRITICAL"], "Invalid fleet health"
    assert isinstance(baseline["alerts"], list), "Alerts must be a list"
    
    print("\n  Active Alerts Detected:")
    for a in baseline["alerts"]:
        print(f"    - [{a['severity']}] [{a['category']}] ({a['region']}) {a['title']}")
        print(f"      Message: {a['message']}")
        print(f"      Current: {a['current_value']} | Threshold: {a['threshold']}")
        print(f"      Action:  {a['recommended_action']}")

    # Indian grid carbon intensity (708 gCO2/kWh) is expected to trigger INFO advisories
    carbon_alerts = [a for a in baseline["alerts"] if a["category"] == "SUSTAINABILITY"]
    print(f"\n  Sustainability Carbon Advisories Triggered: {len(carbon_alerts)}")
    assert len(carbon_alerts) >= 2, "Expected CEA carbon advisories for ap-south-1 and ap-south-2 (> 500 gCO2e/kWh)"
    for ca in carbon_alerts:
        assert ca["current_value"] == 708.0, f"Expected 708.0 gCO2/kWh for CEA, got {ca['current_value']}"
    print("  ✓ Carbon intensity ESG advisories verified from CEA v19 official grid data.")

    # -------------------------------------------------------------
    # Test 2: Threshold Sensitivity & Alert Escalation
    # -------------------------------------------------------------
    print("\n[TEST 2] Testing threshold sensitivity and alert escalation logic...")
    
    # Force WARNING by setting CPU util warning threshold very low (0.01%)
    sensitive_eval = evaluate_operational_alerts(cpu_util_warn=0.01)
    cpu_warns = [a for a in sensitive_eval["alerts"] if a["category"] == "CAPACITY"]
    print(f"  Alerts triggered with cpu_util_warn=0.01%: {len(cpu_warns)} capacity alerts")
    assert len(cpu_warns) > 0, "Expected capacity warnings when threshold set to 0.01%"
    assert sensitive_eval["fleet_health"] in ["DEGRADED", "CRITICAL"], "Fleet health must degrade under warnings"
    print("  ✓ Capacity utilization threshold triggering verified.")

    # Force CRITICAL by setting CPU credit critical threshold unrealistically high (99999.0)
    crit_eval = evaluate_operational_alerts(cpu_credit_crit=99999.0)
    credit_crits = [a for a in crit_eval["alerts"] if a["category"] == "PERFORMANCE" and a["severity"] == "CRITICAL"]
    print(f"  Critical credit alerts triggered with cpu_credit_crit=99999.0: {len(credit_crits)}")
    assert len(credit_crits) >= 3, "Expected 3 critical credit alerts across 3 t3.micro instances"
    assert crit_eval["fleet_health"] == "CRITICAL", "Fleet health must be CRITICAL when critical alerts exist"
    print("  ✓ CPU credit critical exhaustion triggering verified.")

    # -------------------------------------------------------------
    # Test 3: FastAPI Endpoints Integration
    # -------------------------------------------------------------
    print("\n[TEST 3] Testing FastAPI Alert Endpoints...")
    
    # Endpoint 1: GET /api/v1/aws/alerts/
    resp_get = client.get("/api/v1/aws/alerts/")
    assert resp_get.status_code == 200, f"GET /api/v1/aws/alerts/ failed: {resp_get.status_code}"
    data_get = resp_get.json()
    assert "alerts" in data_get
    assert "fleet_health" in data_get
    print(f"  ✓ GET /api/v1/aws/alerts/ -> HTTP 200 (Total: {data_get['total_alerts']} alerts, Fleet Health: {data_get['fleet_health']})")

    # Endpoint 2: GET /api/v1/aws/alerts/summary
    resp_sum = client.get("/api/v1/aws/alerts/summary")
    assert resp_sum.status_code == 200, f"GET /api/v1/aws/alerts/summary failed: {resp_sum.status_code}"
    data_sum = resp_sum.json()
    assert "badge_color" in data_sum
    assert data_sum["badge_color"] in ["red", "yellow", "green"]
    print(f"  ✓ GET /api/v1/aws/alerts/summary -> HTTP 200 (Badge: {data_sum['badge_color']}, Critical: {data_sum['critical_count']}, Warning: {data_sum['warning_count']})")

    # Endpoint 3: POST /api/v1/aws/alerts/evaluate
    custom_body = {
        "cpu_credit_critical": 10.0,
        "cpu_credit_warning": 25.0,
        "cpu_utilization_critical": 90.0,
        "cpu_utilization_warning": 75.0,
        "daily_budget_usd": 5.0,
        "carbon_high_threshold": 400.0
    }
    resp_post = client.post("/api/v1/aws/alerts/evaluate", json=custom_body)
    assert resp_post.status_code == 200, f"POST /api/v1/aws/alerts/evaluate failed: {resp_post.status_code}"
    data_post = resp_post.json()
    assert data_post["thresholds_applied"]["daily_budget_usd"] == 5.0
    print(f"  ✓ POST /api/v1/aws/alerts/evaluate -> HTTP 200 with custom thresholds successfully applied.")

    print("\n" + "=" * 70)
    print("PHASE 10 VALIDATION PASSED: ALL MONITORING & OPERATIONAL ALERT CHECKS SUCCEEDED")
    print("=" * 70)

if __name__ == "__main__":
    run_phase10_validation()
