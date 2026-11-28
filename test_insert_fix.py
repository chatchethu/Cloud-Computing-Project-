import sys, os
sys.path.insert(0, os.path.abspath('project/backend'))

from datetime import datetime, timezone
from app.database.session import SessionLocal
from app.models import Workload, WorkloadAllocation, WorkloadStatus, AllocationStatus

db = SessionLocal()
now_iso = datetime.now(timezone.utc).isoformat()
w_id = "test-wkl-001"

try:
    wl = Workload(
        id=w_id,
        workload_name="Test-Workload",
        cpu_required=1.0,
        ram_required=0.5,
        storage_required=1.0,
        network_required=0.1,
        runtime_minutes=0.05,
        priority=5,
        sla_latency_ms=200.0,
        status=WorkloadStatus.COMPLETED.value,
        created_at=now_iso,
        updated_at=now_iso,
    )
    db.merge(wl)

    alloc = WorkloadAllocation(
        id=f"alloc-{w_id[:8]}",
        workload_id=w_id,
        server_id="i-07cd48c11a85f8c78",
        allocation_time=now_iso,
        status=AllocationStatus.COMPLETED.value,
        objective_value=0.05,
    )
    db.merge(alloc)
    db.commit()
    print("SUCCESS: Workload and Allocation committed cleanly!")

    # Verify query
    q = db.query(Workload).all()
    print(f"Total workloads in DB now: {len(q)}")
    for item in q:
        print(" ", item.id, item.workload_name, item.status, item.created_at)

    # Clean up test row
    db.query(WorkloadAllocation).filter(WorkloadAllocation.workload_id == w_id).delete()
    db.query(Workload).filter(Workload.id == w_id).delete()
    db.commit()
    print("Cleaned up test row.")
except Exception as e:
    db.rollback()
    print("FAILED:", e)
finally:
    db.close()
