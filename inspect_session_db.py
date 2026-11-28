import sqlite3

with sqlite3.connect(r'C:\Users\Chethan.T\.aws\cli\cache\session.db') as conn:
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    print('tables:', cur.fetchall())
    for t in ['session', 'credentials']:
        try:
            cur.execute(f"SELECT * FROM {t}")
            print(f'{t}:', cur.fetchall())
        except Exception as e:
            print(f'{t} err:', e)
