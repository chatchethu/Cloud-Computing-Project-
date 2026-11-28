from app.aws.workloads import _run_ssm_command

cmd = """
grep -n "st.sidebar" /home/ec2-user/cloud-sustainability-project/dashboard.py;
grep -n "elif page" /home/ec2-user/cloud-sustainability-project/dashboard.py;
grep -n "if page" /home/ec2-user/cloud-sustainability-project/dashboard.py;
"""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("=== DASHBOARD.PY PAGES ===")
print(res.get('Out'))
