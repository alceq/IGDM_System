from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.proxy import Proxy, ProxyStatus, ProxyType
import uuid

router = APIRouter()

# Pydantic Schemas
class ProxyCreate(BaseModel):
    host: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None
    provider: Optional[str] = None
    proxy_type: ProxyType = ProxyType.RESIDENTIAL
    location_country: Optional[str] = "US"

class ProxyResponse(BaseModel):
    id: str
    host: str
    port: int
    status: ProxyStatus
    health_score: float
    latency_ms: float
    location_country: Optional[str]
    
    class Config:
        orm_mode = True

@router.get("/proxies", response_model=List[ProxyResponse])
async def get_proxies(db: Session = Depends(get_db)):
    """List all proxies"""
    return db.query(Proxy).all()

@router.post("/proxies", response_model=ProxyResponse)
async def create_proxy(proxy: ProxyCreate, db: Session = Depends(get_db)):
    """Add a new proxy"""
    db_proxy = Proxy(
        id=str(uuid.uuid4()),
        host=proxy.host,
        port=proxy.port,
        username=proxy.username,
        # TODO: Encrypt password in real implementation
        password_encrypted=proxy.password, 
        provider=proxy.provider,
        proxy_type=proxy.proxy_type,
        location_country=proxy.location_country,
        status=ProxyStatus.ACTIVE
    )
    db.add(db_proxy)
    db.commit()
    db.refresh(db_proxy)
    return db_proxy

@router.delete("/proxies/{proxy_id}")
async def delete_proxy(proxy_id: str, db: Session = Depends(get_db)):
    """Delete a proxy"""
    proxy = db.query(Proxy).filter(Proxy.id == proxy_id).first()
    if not proxy:
        raise HTTPException(status_code=404, detail="Proxy not found")
    db.delete(proxy)
    db.commit()
    return {"status": "success"}
