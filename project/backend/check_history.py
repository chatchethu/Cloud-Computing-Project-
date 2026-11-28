import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'cat /home/ec2-user/.bash_history | tail -50; git -C /home/ec2-user/cloud-sustainability-project log -n 5 2>/dev/null || echo NO_GIT')
print(res['stdout'])
