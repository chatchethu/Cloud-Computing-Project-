import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'grep -rn "18000" /home/ec2-user/ 2>/dev/null | head -30; cat /home/ec2-user/cloud-sustainability-project/experiment_protocol.md 2>/dev/null | head -50; cat /home/ec2-user/cloud-sustainability-project/project_report.md 2>/dev/null | head -50')
print(res['stdout'])
