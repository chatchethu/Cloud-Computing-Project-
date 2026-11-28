import sys
from app.aws.workloads import _run_ssm_command

cmd = """python3 -c "
with open('/home/ec2-user/cloud-sustainability-project/dashboard.py') as f:
    for i, line in enumerate(f, 1):
        if any(k in line for k in ['sidebar.radio', 'page ==', 'def ']):
            print(f'{i}: {line.strip()}')
"
"""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("=== DASHBOARD.PY STRUCTURE ===")
print(res.get('Out'))
