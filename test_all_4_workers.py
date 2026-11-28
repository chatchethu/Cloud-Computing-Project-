import sys, os
sys.path.insert(0, os.path.abspath('project/backend'))
import json
from app.aws.workloads import execute_workload_on_worker

for reg in ["ap-south-2", "ap-south-1", "eu-central-1", "ap-northeast-1"]:
    print(f"\n--- Testing real execution on {reg} ---")
    try:
        res = execute_workload_on_worker(reg, iterations=50000, traffic_type="live_test")
        print(f"Node: {res['location']} ({res['instance_id']})")
        print(f"Worker Processing Time: {res['worker_processing_ms']} ms")
        print(f"Checksum: {res['result_checksum']}")
        print(f"Worker Timestamp: {res['worker_timestamp']}")
        print(f"Transport: {res['transport']}")
    except Exception as e:
        print(f"Failed on {reg}: {e}")
