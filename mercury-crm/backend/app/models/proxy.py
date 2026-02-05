from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base

class ProxyStatus(str, enum.Enum):
    ACTIVE = "active"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    OFFLINE = "offline"

class ProxyType(str, enum.Enum):
    RESIDENTIAL = "residential"
    DATACENTER = "datacenter"
    MOBILE = "mobile"

class Proxy(Base):
    __tablename__ = "proxies"

    id = Column(String, primary_key=True, index=True)
    
    # Credentials (encrypted)
    host = Column(String, nullable=False)
    port = Column(Integer, nullable=False)
    username = Column(String)
    password_encrypted = Column(String)
    
    # Metadata
    provider = Column(String)  # "Decodo", "Oxylabs", etc.
    proxy_type = Column(SQLEnum(ProxyType), default=ProxyType.RESIDENTIAL)
    location_country = Column(String)
    location_city = Column(String)
    timezone = Column(String)
    
    # Health Scoring
    status = Column(SQLEnum(ProxyStatus), default=ProxyStatus.ACTIVE)
    health_score = Column(Float, default=100.0)  # 0-100
    latency_ms = Column(Float, default=0.0)
    success_rate = Column(Float, default=100.0)
    error_count = Column(Integer, default=0)
    consecutive_failures = Column(Integer, default=0)
    
    # Rate limiting
    requests_today = Column(Integer, default=0)
    max_requests_per_day = Column(Integer, default=5000)
    
    # Timestamps
    last_health_check = Column(DateTime)
    last_used = Column(DateTime)
    last_error = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    accounts = relationship("Account", back_populates="proxy")
