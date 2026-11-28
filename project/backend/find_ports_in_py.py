import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -E "(18000|18001|8000|9000|tunnel|ssh)" /home/ec2-user/cloud-sustainability-project/*.py 2>/dev/null | grep -v "/\.venv"')
print(res['stdout'])
