import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -E "(18000|18001|ssh -N|-L)" /home/ec2-user/.bash_history 2>/dev/null; cat /home/ec2-user/.bash_history | head -50')
print(res['stdout'])
