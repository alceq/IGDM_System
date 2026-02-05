from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base

class AccountStatus(str, enum.Enum):
    ACTIVE = "active"
    WARMING_UP = "warming_up"
    COOLING_DOWN = "cooling_down"
    BANNED = "banned"
    SUSPENDED = "suspended"

class Account(Base):
    __tablename__ = "accounts"

    id = Column(String, primary_key=True, index=True)
    
    # Credentials
    email = Column(String, unique=True, nullable=False)
    password_encrypted = Column(String, nullable=False)
    username = Column(String)
    
    # Instagram Info
    follower_count = Column(Integer, default=0)
    following_count = Column(Integer, default=0)
    post_count = Column(Integer, default=0)
    is_verified = Column(Boolean, default=False)
    ban_count = Column(Integer, default=0)
    
    # Customization (Signatures, Personas, etc.)
    from sqlalchemy import JSON
    configuration = Column(JSON, default={})

    # Sticky Session -> Proxy
    proxy_id = Column(String, ForeignKey("proxies.id"), nullable=True)
    proxy = relationship("Proxy", back_populates="accounts")
    
    # Status
    status = Column(SQLEnum(AccountStatus), default=AccountStatus.ACTIVE)
    health_score = Column(Float, default=100.0)
    success_rate = Column(Float, default=1.0)
    
    # Rate limiting
    messages_sent_today = Column(Integer, default=0)
    max_messages_per_day = Column(Integer, default=150)
    last_daily_reset = Column(DateTime, default=datetime.utcnow)
    
    # Warmup
    is_warmed_up = Column(Boolean, default=False)
    warmup_started_at = Column(DateTime)
    
    # Timestamps
    last_activity = Column(DateTime)
    last_message_sent = Column(DateTime)
    banned_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
