from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
import uuid

from app.database.session import get_db
from app.models import Server
from app.schemas.server import ServerCreate, ServerUpdate, ServerResponse, ServerListResponse

router = APIRouter(prefix="/servers", tags=["Servers"])


@router.post("/", response_model=ServerResponse, status_code=201)
def register_server(payload: ServerCreate, db: Session = Depends(get_db)):
    """Register a new server or VM pool."""
    sv = Server(id=str(uuid.uuid4()), **payload.model_dump())
    db.add(sv)
    db.commit()
    db.refresh(sv)
    return sv


@router.get("/", response_model=ServerListResponse)
def list_servers(
    region: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Server)
    if region:
        q = q.filter(Server.region == region)
    if status is not None:
        if status.lower() != "all":
            q = q.filter(Server.status == status)
    else:
        # Default to active live infrastructure
        q = q.filter(Server.status == "active")
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return ServerListResponse(total=total, items=items)


@router.get("/{server_id}", response_model=ServerResponse)
def get_server(server_id: str, db: Session = Depends(get_db)):
    sv = db.query(Server).filter(Server.id == server_id).first()
    if not sv:
        raise HTTPException(status_code=404, detail=f"Server '{server_id}' not found")
    return sv


@router.patch("/{server_id}", response_model=ServerResponse)
def update_server(server_id: str, payload: ServerUpdate, db: Session = Depends(get_db)):
    sv = db.query(Server).filter(Server.id == server_id).first()
    if not sv:
        raise HTTPException(status_code=404, detail=f"Server '{server_id}' not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(sv, field, value)
    db.commit()
    db.refresh(sv)
    return sv


@router.delete("/{server_id}", status_code=204)
def deactivate_server(server_id: str, db: Session = Depends(get_db)):
    sv = db.query(Server).filter(Server.id == server_id).first()
    if not sv:
        raise HTTPException(status_code=404, detail=f"Server '{server_id}' not found")
    sv.status = "inactive"
    db.commit()
