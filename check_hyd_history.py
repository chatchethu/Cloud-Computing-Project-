import urllib.request, json
req = urllib.request.Request("http://127.0.0.1:8000/api/v1/aws/workloads/history?limit=100")
res = urllib.request.urlopen(req)
data = json.loads(res.read().decode())
print("Hyderabad history count:", data.get("count"))
if data.get("workloads"):
    print("First 3:", data["workloads"][:3])
