import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -n -A 40 "def get_daily_billing_report" /home/ec2-user/cloud-sustainability-project/aws_billing.py; echo "=== TRENDS CODE ==="; grep -n -A 45 "def calculate_daily_financial_trends" /home/ec2-user/cloud-sustainability-project/sustainability_engine.py')
print(res['stdout'])
