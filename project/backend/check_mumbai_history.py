import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-1', 'ls -la /home/ec2-user/; cat /home/ec2-user/.bash_history | tail -30')
print("=== MUMBAI HISTORY ===")
print(res['stdout'])
