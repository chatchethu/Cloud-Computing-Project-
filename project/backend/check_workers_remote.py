import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

print("=== MUMBAI ===")
res1 = run_ssm('ap-south-1', 'ps aux | grep -i uvicorn; ls -la /home/ec2-user/cloud-sustainability-project/worker_app.py 2>/dev/null; curl -s http://127.0.0.1:8000/health 2>/dev/null || echo NO_8000')
print(res1['stdout'])

print("=== FRANKFURT ===")
res2 = run_ssm('eu-central-1', 'ps aux | grep -i uvicorn; ls -la /home/ec2-user/cloud-sustainability-project/worker_app.py 2>/dev/null; curl -s http://127.0.0.1:8000/health 2>/dev/null || echo NO_8000')
print(res2['stdout'])
