with open('project/backend/app/aws/workloads.py', 'r', encoding='utf-8') as f:
    code = f.read()

target = '''def _record_workload_in_local_db(
    w_id: str,
    region: str,
    instance_id: str,
    iterations: int,
    worker_ms: float,
    router_ms: float,
    timestamp: str,
    cpu_required: Optional[float] = None,
    ram_required: Optional[float] = None,
    custom_name: Optional[str] = None,
):
    """Record single real workload in local SQLite greencloud.db."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "greencloud.db")
    if not os.path.exists(db_path):
        return

    region_label = "Hyderabad" if region == "ap-south-2" else "Mumbai" if region == "ap-south-1" else "Tokyo" if region == "ap-northeast-1" else "Frankfurt"
    name = custom_name if custom_name else f"AWS-{region_label}-test-{w_id[:6]}"
    
    if cpu_required is not None and float(cpu_required) > 0:
        cpu_req = round(float(cpu_required), 2)
    else:
        cpu_req = min(max(round(worker_ms / 200.0, 2), 0.25), 1.50)

    ram_req = round(float(ram_required), 2) if (ram_required is not None and float(ram_required) > 0) else 0.25
    runtime_min = max(round(router_ms / 60000.0, 4), 0.001)

    clean_time = timestamp.replace("+00:00", "")

    with sqlite3.connect(db_path, timeout=5) as conn:
        conn.execute("""
            INSERT OR REPLACE INTO workloads (
                id, workload_name, cpu_required, ram_required, storage_required,
                network_required, runtime_minutes, priority, sla_latency_ms,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            w_id, name, cpu_req, ram_req, 1.0, 0.1, runtime_min, 5, 200.0,
            "COMPLETED", clean_time, clean_time
        ))
        conn.execute("""
            INSERT OR REPLACE INTO workload_allocations (
                id, workload_id, server_id, allocation_time, status, objective_value
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            f"alloc-{w_id[:8]}", w_id, instance_id, clean_time, "COMPLETED", 0.05
        ))'''

replacement = '''def _record_workload_in_local_db(
    w_id: str,
    region: str,
    instance_id: str,
    iterations: int,
    worker_ms: float,
    router_ms: float,
    timestamp: str,
    cpu_required: Optional[float] = None,
    ram_required: Optional[float] = None,
    custom_name: Optional[str] = None,
):
    """Record single real workload in local database using SQLAlchemy SessionLocal."""
    region_label = "Hyderabad" if region == "ap-south-2" else "Mumbai" if region == "ap-south-1" else "Tokyo" if region == "ap-northeast-1" else "Frankfurt"
    name = custom_name if custom_name else f"AWS-{region_label}-test-{w_id[:6]}"
    
    if cpu_required is not None and float(cpu_required) > 0:
        cpu_req = round(float(cpu_required), 2)
    else:
        cpu_req = min(max(round(worker_ms / 200.0, 2), 0.25), 1.50)

    ram_req = round(float(ram_required), 2) if (ram_required is not None and float(ram_required) > 0) else 0.25
    runtime_min = max(round(router_ms / 60000.0, 4), 0.001)

    try:
        from app.database.session import SessionLocal
        from app.models import Workload, WorkloadAllocation
        db = SessionLocal()
        wl = Workload(
            id=w_id,
            workload_name=name,
            cpu_required=cpu_req,
            ram_required=ram_req,
            storage_required=1.0,
            network_required=0.1,
            runtime_minutes=runtime_min,
            priority=5,
            sla_latency_ms=200.0,
            status="COMPLETED",
        )
        db.merge(wl)
        alloc = WorkloadAllocation(
            id=f"alloc-{w_id[:8]}",
            workload_id=w_id,
            server_id=instance_id,
            status="COMPLETED",
            objective_value=0.05
        )
        db.merge(alloc)
        db.commit()
        db.close()
    except Exception as e:
        logger.warning(f"Failed to record in local db: {e}")'''

target_norm = target.replace('\r\n', '\n')
code_norm = code.replace('\r\n', '\n')
if target_norm in code_norm:
    code_norm = code_norm.replace(target_norm, replacement)
    with open('project/backend/app/aws/workloads.py', 'w', encoding='utf-8') as f:
        f.write(code_norm)
    print('SUCCESSfully updated _record_workload_in_local_db!')
else:
    print('Target not found in workloads.py')
