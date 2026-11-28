from app.aws.workloads import _run_ssm_command
import base64

py_code = """import sqlite3
with sqlite3.connect('/home/ec2-user/cloud-sustainability-project/workload_history.db') as conn:
    conn.execute("DELETE FROM workloads WHERE workload_id='test_b64_w1'")
    conn.commit()
print('DELETED SUCCESS')
"""

b64 = base64.b64encode(py_code.encode("utf-8")).decode("ascii")
cmd = f"python3 -c \"import base64; exec(base64.b64decode('{b64}').decode('utf-8'))\""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("OUT:", res.get('Out'))
