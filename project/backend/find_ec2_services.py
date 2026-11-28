from app.aws.workloads import _run_ssm_command

cmd = """
pkill -f "streamlit run" || true
sleep 1
cd /home/ec2-user/cloud-sustainability-project
nohup /home/ec2-user/cloud-sustainability-project/.venv/bin/streamlit run /home/ec2-user/cloud-sustainability-project/dashboard.py --server.port 8501 --server.address 0.0.0.0 --server.headless true > /home/ec2-user/cloud-sustainability-project/dashboard.log 2>&1 &
sleep 3
ps aux | grep streamlit | grep -v grep
"""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("=== STREAMLIT LAUNCH OUTPUT ===")
print(res.get('Out'))
