"""
Phase 6 Validation Script: Live Carbon & Sustainability Integration (LBM & MBM)
=============================================================================
Validates:
1. Direct connection to AWS Sustainability API (boto3 client in us-east-1).
2. Retrieval of actual Scope 2 LBM and MBM emissions data with ModelVersion.
3. Regional grid carbon intensity for all 3 target regions (ap-south-2, ap-south-1, eu-central-1)
   with documented sources and timestamps.
4. Live fleet carbon emission rate calculations derived from CloudWatch CPU metrics.
5. Workload-level carbon attribution with LBM, MBM, and clean-region potential.
6. HTTP API validation via FastAPI TestClient for all Phase 6 routes.
"""

import sys
import os
import json

# Ensure project backend is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.aws.carbon import (
    get_aws_sustainability_emissions,
    get_regional_carbon_intensity,
    get_all_regional_intensities,
    calculate_carbon_emissions,
    get_live_fleet_carbon,
    attribute_workload_carbon,
    LIVE_REGIONS,
)


def run_phase6_validation():
    print("======================================================================")
    print("PHASE 6 VALIDATION: LIVE CARBON & SUSTAINABILITY INTEGRATION (LBM/MBM)")
    print("======================================================================\n")

    # 1. AWS Sustainability API Direct Validation
    print("--- 1. Testing AWS Sustainability API ---")
    aws_report = get_aws_sustainability_emissions(start_date="2026-01-01", end_date="2026-08-01")
    print(f"Status: {aws_report.get('status')}")
    print(f"Source: {aws_report.get('source')}")
    print(f"Records Count: {aws_report.get('records_count')}")

    results = aws_report.get("results", [])
    if results:
        print(f"Sample Record 0: Region={results[0].get('region')}, Model={results[0].get('model_version')}, "
              f"LBM={results[0].get('lbm_emissions')} {results[0].get('lbm_unit')}, "
              f"MBM={results[0].get('mbm_emissions')} {results[0].get('mbm_unit')}")
    for target in aws_report.get("target_region_status", []):
        print(f"  Target Region {target['region']} ({target['name']}): {target['status']}")
    assert aws_report.get("status") == "success", "AWS Sustainability API call failed!"
    print("[PASS] AWS Sustainability API validated.\n")

    # 2. Regional Carbon Intensity (LBM vs MBM)
    print("--- 2. Validating Regional Grid Carbon Intensities ---")
    regional_data = get_all_regional_intensities()
    print(f"Timestamp: {regional_data.get('timestamp')}")
    for reg, data in regional_data.get("regions", {}).items():
        print(f"  {reg} ({data['region_name']}):")
        print(f"    LBM Intensity: {data['lbm_factor_gco2_per_kwh']} gCO2e/kWh (Source: {data['source']})")
        print(f"    MBM Intensity: {data['mbm_factor_gco2_per_kwh']} gCO2e/kWh")
        print(f"    Timestamp: {data['timestamp']}")
        assert data["lbm_factor_gco2_per_kwh"] > 0, f"Invalid LBM intensity for {reg}"
    print(f"Guidance: {regional_data.get('guidance')}")
    print("[PASS] Regional carbon intensities validated.\n")

    # 3. Live Fleet Carbon Emission Rate
    print("--- 3. Testing Live Fleet Carbon Emissions from CloudWatch ---")
    fleet_carbon = get_live_fleet_carbon()
    print(f"Timestamp: {fleet_carbon['timestamp']}")
    print(f"Total Active Instances: {fleet_carbon['fleet_total_instances']}")
    print(f"Total Facility Power: {fleet_carbon['fleet_total_facility_power_watts']} W")
    print(f"Total Hourly Energy: {fleet_carbon['fleet_total_hourly_kwh']} kWh/hr")
    emissions = fleet_carbon["fleet_emissions"]
    print(f"Fleet LBM Emission Rate: {emissions['lbm_rate_gco2e_per_hour']} gCO2e/hr ({emissions['lbm_annual_projection_kgco2e']} kgCO2e/year)")
    print(f"Fleet MBM Emission Rate: {emissions['mbm_rate_gco2e_per_hour']} gCO2e/hr ({emissions['mbm_annual_projection_kgco2e']} kgCO2e/year)")
    for inst in fleet_carbon["instances"]:
        print(f"  {inst['region']} ({inst['region_name']}) {inst['instance_id']}: CPU {inst['cpu_utilization_pct']}% -> "
              f"LBM: {inst['lbm_emission_rate_gco2e_per_hr']} gCO2e/hr, MBM: {inst['mbm_emission_rate_gco2e_per_hr']} gCO2e/hr")
    assert fleet_carbon["fleet_total_instances"] == 3, "Expected 3 live instances!"
    assert emissions["lbm_rate_gco2e_per_hour"] > 0, "Fleet LBM emission rate must be > 0"
    print("[PASS] Live fleet carbon rate validated.\n")

    # 4. Workload Carbon Attribution
    print("--- 4. Attributing Carbon to Real Workloads ---")
    # Test workloads for all 3 regions
    test_cases = [
        {"region": "ap-south-2", "duration_ms": 19.89, "id": "wk-hyd-001"},
        {"region": "ap-south-1", "duration_ms": 20.63, "id": "wk-bom-001"},
        {"region": "eu-central-1", "duration_ms": 20.21, "id": "wk-fra-001"},
    ]
    for tc in test_cases:
        attr = attribute_workload_carbon(
            instance_type="t3.micro",
            region=tc["region"],
            duration_ms=tc["duration_ms"],
            cpu_utilization_pct=100.0,
            pue=1.20,
            workload_id=tc["id"]
        )
        print(f"Workload {tc['id']} on {tc['region']} ({attr['region_name']}):")
        print(f"  Duration: {attr['duration_ms']} ms | Energy: {attr['energy_consumed_wh']} Wh")
        print(f"  LBM: {attr['lbm']['carbon_gco2e']} gCO2e ({attr['lbm']['carbon_kgco2e']} kgCO2e)")
        print(f"  MBM: {attr['mbm']['carbon_gco2e']} gCO2e ({attr['mbm']['carbon_kgco2e']} kgCO2e)")
        if tc["region"] != "eu-central-1":
            opt = attr["optimization_context"]
            print(f"  Potential Clean Placement Savings (vs Frankfurt): {opt['potential_lbm_savings_gco2e']} gCO2e ({opt['potential_lbm_savings_pct']}%)")
    print("[PASS] Workload carbon attribution validated.\n")

    # 5. FastAPI Endpoint Tests
    print("--- 5. Validating FastAPI HTTP Endpoints ---")
    client = TestClient(app)

    # 5a. GET /api/v1/aws/carbon/sustainability-report
    r = client.get("/api/v1/aws/carbon/sustainability-report?start_date=2026-01-01&end_date=2026-08-01")
    assert r.status_code == 200, f"Endpoint failed: {r.status_code} {r.text}"
    report_json = r.json()
    assert report_json["status"] == "success"
    print(f"GET /aws/carbon/sustainability-report -> HTTP 200 (Records: {report_json['records_count']})")

    # 5b. GET /api/v1/aws/carbon/regional-intensity
    r = client.get("/api/v1/aws/carbon/regional-intensity")
    assert r.status_code == 200, f"Endpoint failed: {r.status_code}"
    assert "ap-south-2" in r.json()["regions"]
    print("GET /aws/carbon/regional-intensity -> HTTP 200 (ap-south-2, ap-south-1, eu-central-1 verified)")

    # 5c. GET /api/v1/aws/carbon/fleet
    r = client.get("/api/v1/aws/carbon/fleet")
    assert r.status_code == 200, f"Endpoint failed: {r.status_code}"
    fleet_json = r.json()
    assert fleet_json["fleet_total_instances"] == 3
    print(f"GET /aws/carbon/fleet -> HTTP 200 (Total Power: {fleet_json['fleet_total_facility_power_watts']}W)")

    # 5d. POST /api/v1/aws/carbon/workload-attribution
    payload = {
        "instance_type": "t3.micro",
        "region": "ap-south-2",
        "duration_ms": 150.0,
        "cpu_utilization_pct": 100.0,
        "pue": 1.20,
        "workload_id": "test-val-6"
    }
    r = client.post("/api/v1/aws/carbon/workload-attribution", json=payload)
    assert r.status_code == 200, f"Endpoint failed: {r.status_code}"
    print("POST /aws/carbon/workload-attribution -> HTTP 200")

    # 5e. GET /api/v1/aws/carbon/compare
    r = client.get("/api/v1/aws/carbon/compare")
    assert r.status_code == 200, f"Endpoint failed: {r.status_code}"
    print(f"GET /aws/carbon/compare -> HTTP 200 (Cleanest: {r.json()['cleanest_region']['name']})")

    print("\n======================================================================")
    print("ALL PHASE 6 VALIDATION TESTS PASSED SUCCESSFULLY!")
    print("======================================================================")


if __name__ == "__main__":
    run_phase6_validation()
