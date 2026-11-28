import sqlite3
conn = sqlite3.connect('greencloud.db')
conn.execute("UPDATE workloads SET status = 'PENDING'")
conn.execute("DELETE FROM workload_allocations")
conn.execute("DELETE FROM optimization_runs")
conn.commit()
conn.close()
