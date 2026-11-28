import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'find /home/ec2-user/cloud-sustainability-project -maxdepth 2 -name "*.py"')
print(res['stdout'])
