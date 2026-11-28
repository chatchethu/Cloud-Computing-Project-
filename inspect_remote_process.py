import sys, os
sys.path.insert(0, os.path.abspath('project/backend'))
from app.aws.workloads import _run_ssm_command, TARGET_INSTANCES

# Query Hyderabad's running process listening on port 8000
cmd = "ps aux | grep 8000; lsof -i :8000; head -n 35 /home/ec2-user/cloud-sustainability-project/worker_agent.py 2>/dev/null || true"
res = _run_ssm_command("ap-south-2", TARGET_INSTANCES["ap-south-2"]["instance_id"], cmd)
print("Hyderabad Port 8000 Process:")
print(res.get("Out"))
