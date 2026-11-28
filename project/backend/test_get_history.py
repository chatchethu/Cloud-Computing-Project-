from app.aws.workloads import get_workload_history
import json

res = get_workload_history(limit=100)
workloads = res.get("workloads", [])
print(f"Retrieved {len(workloads)} real workloads from Hyderabad router.")
for w in workloads[:3]:
    print(w)
