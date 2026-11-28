from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database.session import get_db
from app.models import Workload, WorkloadStatus, WorkloadAllocation
from app.schemas.workload import WorkloadCreate, WorkloadUpdate, WorkloadResponse, WorkloadListResponse
import uuid

router = APIRouter(prefix="/workloads", tags=["Workloads"])


@router.post("/", response_model=WorkloadResponse, status_code=201)
def create_workload(payload: WorkloadCreate, db: Session = Depends(get_db)):
    """Submit a new workload for allocation."""
    wl = Workload(id=str(uuid.uuid4()), **payload.model_dump())
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return wl


@router.get("/", response_model=WorkloadListResponse)
def list_workloads(
    status: Optional[str] = Query(None),
    sla_level: Optional[str] = Query(None),
    workload_type: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """List workloads with optional filtering."""
    q = db.query(Workload)
    if status:
        q = q.filter(Workload.status == status)
    if sla_level:
        q = q.filter(Workload.sla_latency_ms == int(sla_level))

    total = q.count()
    items = q.order_by(Workload.created_at.desc()).offset(skip).limit(limit).all()
    return WorkloadListResponse(total=total, items=items)


@router.get("/{workload_id}", response_model=WorkloadResponse)
def get_workload(workload_id: str, db: Session = Depends(get_db)):
    wl = db.query(Workload).filter(Workload.id == workload_id).first()
    if not wl:
        raise HTTPException(status_code=404, detail=f"Workload '{workload_id}' not found")
    return wl


@router.patch("/{workload_id}", response_model=WorkloadResponse)
def update_workload(workload_id: str, payload: WorkloadUpdate, db: Session = Depends(get_db)):
    wl = db.query(Workload).filter(Workload.id == workload_id).first()
    if not wl:
        raise HTTPException(status_code=404, detail=f"Workload '{workload_id}' not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(wl, field, value)
    db.commit()
    db.refresh(wl)
    return wl


@router.delete("/{workload_id}", status_code=204)
def cancel_workload(workload_id: str, db: Session = Depends(get_db)):
    wl = db.query(Workload).filter(Workload.id == workload_id).first()
    if not wl:
        raise HTTPException(status_code=404, detail=f"Workload '{workload_id}' not found")
    if wl.status == WorkloadStatus.RUNNING.value:
        raise HTTPException(status_code=409, detail="Cannot cancel a RUNNING workload directly")
    wl.status = WorkloadStatus.CANCELLED.value
    db.commit()


@router.post("/reset", status_code=200)
@router.delete("/purge-all", status_code=200)
def reset_all_workloads(db: Session = Depends(get_db)):
    """Drop and revoke all workloads and allocations to restart clean from 0."""
    try:
        db.query(WorkloadAllocation).delete()
        db.query(Workload).delete()
        db.commit()
        return {
            "status": "success",
            "message": "All workloads and allocations purged. Counter reset to 0.",
            "total": 0
        }
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(exc))

