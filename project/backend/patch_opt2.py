import os

p = os.path.join(os.path.dirname(__file__), "app", "api", "v1", "optimization.py")
with open(p, "r", encoding="utf-8") as f:
    text = f.read()

target = """    # ── Load workloads ──────────────────────────────────────────────────────
    q = db.query(Workload).filter(Workload.status == "PENDING")
    if payload.workload_ids:
        q = q.filter(Workload.id.in_(payload.workload_ids))
    workloads = q.all()"""

replacement = """    # ── Load workloads ──────────────────────────────────────────────────────
    from sqlalchemy import func
    if payload.workload_ids:
        q = db.query(Workload).filter(Workload.id.in_(payload.workload_ids))
    else:
        q = db.query(Workload).filter(func.lower(Workload.status) == "pending")
    workloads = q.all()"""

if target in text:
    text = text.replace(target, replacement)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("optimization.py successfully patched")
else:
    print("Target not found, text snippet:", repr(text[1900:2100]))
