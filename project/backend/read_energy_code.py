import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -n -A 70 "def estimate_workload_energy" /home/ec2-user/cloud-sustainability-project/sustainability_engine.py')
print(res['stdout'])

res2 = run_ssm('ap-south-2', 'cat /home/ec2-user/cloud-sustainability-project/test_workload_energy.py | head -n 60')
print("=== TEST_WORKLOAD_ENERGY.PY ===")
print(res2['stdout'])
