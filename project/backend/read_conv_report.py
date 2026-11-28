import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -n -A 40 "def convert_billing_report_to_inr" /home/ec2-user/cloud-sustainability-project/currency_converter.py')
print(res['stdout'])
