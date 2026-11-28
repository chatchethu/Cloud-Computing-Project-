import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'cat /home/ec2-user/cloud-sustainability-project/aws_carbon.py')
print("=== AWS_CARBON.PY ===")
print(res['stdout'])

res2 = run_ssm('ap-south-2', 'cat /home/ec2-user/cloud-sustainability-project/aws_carbon_results.json 2>/dev/null | head -n 40')
print("=== AWS_CARBON_RESULTS.JSON ===")
print(res2['stdout'])
