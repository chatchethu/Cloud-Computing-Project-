import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'sed -n "190,262p" /home/ec2-user/cloud-sustainability-project/sustainability_engine.py')
print(res['stdout'])
