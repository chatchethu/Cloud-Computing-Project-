import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'cat /home/ec2-user/cloud-sustainability-project/aws_billing.py | head -60; echo "=== CARBON ==="; cat /home/ec2-user/cloud-sustainability-project/aws_carbon.py | head -60')
print(res['stdout'])
