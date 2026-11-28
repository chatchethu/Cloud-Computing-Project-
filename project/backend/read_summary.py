import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'head -n 50 /home/ec2-user/cloud-sustainability-project/results_summary.py; head -n 50 /home/ec2-user/cloud-sustainability-project/regional_optimizer.py')
print(res['stdout'])
