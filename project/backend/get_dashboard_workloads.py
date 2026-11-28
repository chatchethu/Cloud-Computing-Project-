from app.aws.workloads import _run_ssm_command

cmd = """python3 -c "
with open('/home/ec2-user/cloud-sustainability-project/dashboard.py') as f:
    lines = f.readlines()
print(''.join(lines[1064:1138]))
"
"""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("=== DASHBOARD.PY WORKLOADS SECTION ===")
print(res.get('Out'))
