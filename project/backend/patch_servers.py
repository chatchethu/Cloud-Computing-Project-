path = r'c:\Users\Chethan.T\Downloads\project\project\backend\app\api\v1\servers.py'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

old_block = """    q = db.query(Server)
    if region:
        q = q.filter(Server.region == region)
    if status is not None:
        q = q.filter(Server.status == status)"""

new_block = """    q = db.query(Server)
    if region:
        q = q.filter(Server.region == region)
    if status is not None:
        if status.lower() != "all":
            q = q.filter(Server.status == status)
    else:
        # Default to active live infrastructure
        q = q.filter(Server.status == "active")"""

text = text.replace(old_block, new_block)
with open(path, 'w', encoding='utf-8') as f:
    f.write(text)
print("SUCCESS: servers.py defaults to active live infrastructure")
