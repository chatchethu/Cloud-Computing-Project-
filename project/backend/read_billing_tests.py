import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'head -n 60 /home/ec2-user/cloud-sustainability-project/test_aws_billing.py; echo "=== TRENDS ==="; head -n 60 /home/ec2-user/cloud-sustainability-project/test_financial_trends.py')
print(res['stdout'])
