import urllib.request
import json
import time

def get(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode('utf-8'))

def post(url, data):
    body = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode('utf-8'))

print("1. Checking current workloads in DB...")
w_data = get("http://127.0.0.1:8000/api/v1/workloads?limit=100")
print(f"Total current workloads: {w_data.get('total')}, items length: {len(w_data.get('items', []))}")

print("\n2. Routing a real test workload via router...")
payload = {
    "iterations": 100000,
    "mode": "automatic",
    "traffic_type": "project_test",
    "cpu_required": 0.5,
    "ram_required": 0.25,
    "workload_name": f"Auto-Verified-Test-{int(time.time())}"
}
start_t = time.time()
route_res = post("http://127.0.0.1:8000/api/v1/aws/workloads/route", payload)
elapsed = time.time() - start_t
print(f"Route call finished in {elapsed:.2f}s!")
print(f"Status: {route_res.get('status')}")
print(f"Workload ID: {route_res.get('workload_id')}")
print(f"Selected Region: {route_res.get('selected_region')} ({route_res.get('location')})")
print(f"Instance ID: {route_res.get('instance_id')}")
print(f"Worker MS: {route_res.get('worker_processing_ms')} ms")
print(f"Router Elapsed MS: {route_res.get('router_elapsed_ms')} ms")

print("\n3. Verifying local greencloud.db persistence via GET /api/v1/workloads...")
w_after = get("http://127.0.0.1:8000/api/v1/workloads?limit=100")
print(f"Total workloads in DB after route: {w_after.get('total')}")
for it in w_after.get('items', [])[:3]:
    print(f"  - ID: {it.get('id')}, Name: {it.get('workload_name')}, Status: {it.get('status')}, Created: {it.get('created_at')}")

print("\n4. Verifying history endpoint via GET /api/v1/aws/workloads/history...")
hist_res = get("http://127.0.0.1:8000/api/v1/aws/workloads/history?limit=25")
print(f"History count: {hist_res.get('count')}")
for h in hist_res.get('workloads', [])[:3]:
    print(f"  - ID: {h.get('workload_id')}, Region: {h.get('selected_region')}, Worker MS: {h.get('worker_processing_ms')}, Time: {h.get('timestamp')}")
