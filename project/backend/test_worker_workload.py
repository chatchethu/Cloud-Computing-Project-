import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

for region in ["ap-south-2", "ap-south-1", "eu-central-1"]:
    print(f"\n--- Testing workload execution on {region} ---")
    cmd = 'curl -s -X POST http://127.0.0.1:8000/work -H "Content-Type: application/json" -d \'{"iterations": 100000, "traffic_type": "project_test"}\''
    res = run_ssm(region, cmd)
    print(f"Status: {res['status']}")
    print(f"Output: {res['stdout']}")
