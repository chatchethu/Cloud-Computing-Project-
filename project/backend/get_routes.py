import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -E "@app\.(get|post)" /home/ec2-user/cloud-sustainability-project/router_app.py')
print(res['stdout'])
