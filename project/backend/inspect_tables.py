import sqlite3

conn = sqlite3.connect(r'c:\Users\Chethan.T\Downloads\project\project\backend\greencloud.db')
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print("Tables in greencloud.db:")
for t in tables:
    if not t.startswith('sqlite'):
        c.execute(f"SELECT count(*) FROM {t}")
        print(f"  {t}: {c.fetchone()[0]} rows")
