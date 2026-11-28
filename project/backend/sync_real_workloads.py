import sqlite3
import json
from app.aws.workloads import get_workload_history

def sync_real_workloads_to_db():
    db_path = r'c:\Users\Chethan.T\Downloads\project\project\backend\greencloud.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Clean out legacy fake servers (keep only the 4 real AWS instances)
    cur.execute("DELETE FROM servers WHERE id NOT IN ('i-07cd48c11a85f8c78', 'i-01f1e67c6e1719f60', 'i-05d29a9481e8a30c4', 'i-0db4be9413297c018')")

    # 2. Fetch real workloads from Hyderabad central router
    history_res = get_workload_history(limit=100)
    real_workloads = history_res.get("workloads", [])
    print(f"Fetched {len(real_workloads)} real workloads from router.")

    # 3. Clean out legacy fake seeded workloads
    cur.execute("DELETE FROM workload_allocations")
    cur.execute("DELETE FROM optimization_runs")
    cur.execute("DELETE FROM workloads")

    # 4. Insert each real workload
    for w in real_workloads:
        w_id = w["workload_id"]
        reg = w.get("selected_region", "ap-south-2")
        region_label = "Hyderabad" if reg == "ap-south-2" else "Mumbai" if reg == "ap-south-1" else "Tokyo" if reg == "ap-northeast-1" else "Frankfurt"
        name = f"AWS-{region_label}-{w.get('traffic_type', 'test')}-{w_id[:6]}"
        
        cpu_req = max(round((w.get("cpu_average_percent") or 1.0) / 50.0, 2), 0.1)
        ram_req = 0.25
        storage_req = 1.0
        net_req = 0.1
        runtime_min = max(round((w.get("router_elapsed_ms") or 20.0) / 60000.0, 4), 0.001)
        priority = 5
        sla_ms = 200.0
        
        raw_status = (w.get("status") or "completed").upper()
        if raw_status in ("COMPLETED", "SUCCESS"):
            status = "COMPLETED"
        elif raw_status in ("RUNNING", "ACTIVE"):
            status = "RUNNING"
        elif raw_status in ("PENDING", "QUEUED"):
            status = "PENDING"
        else:
            status = "FAILED"
            
        created_at = w.get("timestamp", "").replace("+00:00", "")

        cur.execute("""
            INSERT INTO workloads (
                id, workload_name, cpu_required, ram_required, storage_required,
                network_required, runtime_minutes, priority, sla_latency_ms,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            w_id, name, cpu_req, ram_req, storage_req,
            net_req, runtime_min, priority, sla_ms,
            status, created_at, created_at
        ))

        inst_id = w.get("instance_id")
        if inst_id:
            cur.execute("""
                INSERT INTO workload_allocations (
                    id, workload_id, server_id, allocation_time, status, objective_value
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                f"alloc-{w_id[:8]}", w_id, inst_id, created_at, "COMPLETED", 0.05
            ))

    conn.commit()
    print(f"Successfully synced {len(real_workloads)} REAL workloads with valid uppercase statuses!")
    conn.close()

if __name__ == "__main__":
    sync_real_workloads_to_db()
