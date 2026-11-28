import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'cat /home/ec2-user/cloud-sustainability-project/currency_converter.py | head -80')
print("=== CURRENCY CONVERTER ===")
print(res['stdout'])

res2 = run_ssm('ap-south-2', 'grep -A 30 "def calculate_financial_burn" /home/ec2-user/cloud-sustainability-project/sustainability_engine.py 2>/dev/null || cat /home/ec2-user/cloud-sustainability-project/sustainability_engine.py | head -80')
print("=== FINANCIAL BURN ===")
print(res2['stdout'])
