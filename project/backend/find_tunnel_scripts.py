import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -rn "18000" /home/ec2-user/cloud-sustainability-project/ 2>/dev/null; ls -la /home/ec2-user/*.sh 2>/dev/null; cat /home/ec2-user/*.sh 2>/dev/null')
print(res['stdout'])
