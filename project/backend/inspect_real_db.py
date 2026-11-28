from app.aws.workloads import _run_ssm_command

cmd = """python3 -c "
import sqlite3
conn = sqlite3.connect('/home/ec2-user/cloud-sustainability-project/workload_history.db')
c = conn.cursor()
c.execute('PRAGMA table_info(workloads)')
cols = [r[1] for r in c.fetchall()]
print('Columns:', cols)
c.execute('SELECT count(*) FROM workloads')
print('Total real workloads:', c.fetchone()[0])
c.execute('SELECT * FROM workloads ORDER BY rowid DESC LIMIT 3')
for r in c.fetchall():
    print(dict(zip(cols, r)))
"
"""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("=== REAL WORKLOADS ON HYDERABAD ===")
print(res.get('Out'))
