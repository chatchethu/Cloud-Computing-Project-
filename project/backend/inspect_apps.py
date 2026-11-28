import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'head -n 80 /home/ec2-user/cloud-sustainability-project/worker_app.py')
print("=== WORKER_APP.PY ===")
print(res['stdout'])

res2 = run_ssm('ap-south-2', 'head -n 80 /home/ec2-user/cloud-sustainability-project/router_app.py')
print("=== ROUTER_APP.PY ===")
print(res2['stdout'])
