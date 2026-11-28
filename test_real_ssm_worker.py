import sys, os
sys.path.insert(0, os.path.abspath('project/backend'))
import json
from app.aws.workloads import execute_workload_on_worker

for reg in ["ap-south-2", "ap-south-1", "eu-central-1", "ap-northeast-1"]:
    print(f"=== Testing real execution on {reg} ===")
    try:
        res = execute_workload_on_worker(reg, iterations=100000, traffic_type="live_verification")
        print("Success on", reg)
        print(json.dumps(res, indent=2))
        break
    except Exception as e:
        print(f"Failed on {reg}: {e}")
