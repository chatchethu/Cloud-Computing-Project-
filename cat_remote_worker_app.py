import sys, os
sys.path.insert(0, os.path.abspath('project/backend'))
from app.aws.workloads import _run_ssm_command, TARGET_INSTANCES

cmd = "cat /home/ec2-user/cloud-sustainability-project/worker_app.py"
res = _run_ssm_command("ap-south-2", TARGET_INSTANCES["ap-south-2"]["instance_id"], cmd)
print("Remote worker_app.py:")
print(res.get("Out"))
