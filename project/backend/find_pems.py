import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'find /home/ec2-user -name "*.pem"; unzip -l /home/ec2-user/hyderabad-project.zip 2>/dev/null | head -30')
print(res['stdout'])
