from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.workload import WorkloadCreate, WorkloadResponse
from app.models.workload import Workload
from typing import List
import uuid

router = APIRouter()

@router.post("/workloads/", response_model=WorkloadResponse)
def create_workload(workload: WorkloadCreate, db: Session = Depends(get_db)):
    db_workload = Workload(**workload.model_dump())
    db.add(db_workload)
    db.commit()
    db.refresh(db_workload)
    return db_workload

@router.get("/workloads/", response_model=List[WorkloadResponse])
def get_workloads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Workload).offset(skip).limit(limit).all()
