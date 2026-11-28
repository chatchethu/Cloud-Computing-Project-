import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

res = run_ssm('ap-south-2', 'curl -s http://127.0.0.1:9000/workers/status || echo ROUTER_DOWN; ps aux | grep -E "ssh|tunnel|socat|18000|18001"')
print(res['stdout'])
