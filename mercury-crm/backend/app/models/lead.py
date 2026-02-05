from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, JSON, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base

class LeadQuality(str, enum.Enum):
    HOT = "hot"        # Score > 80
    WARM = "warm"      # Score 50-80
    COLD = "cold"      # Score < 50

class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    REPLIED = "replied"
    CONVERTED = "converted"
    UNRESPONSIVE = "unresponsive"
    OPTED_OUT = "opted_out"
    PENDING = "pending" # Keep for compatibility if needed
    QUEUED = "queued"   # Keep for compatibility if needed
    FAILED = "failed"   # Keep for compatibility if needed
    IGNORED = "ignored" # Keep for compatibility if needed

class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, index=True)
    
    # Info básica
    instagram_username = Column(String, unique=True, index=True)
    full_name = Column(String)
    bio = Column(String)
    profile_pic_url = Column(String)
    platform_id = Column(String) # Instagram ID
    
    # Métricas de perfil
    follower_count = Column(Integer)
    following_count = Column(Integer)
    post_count = Column(Integer)
    engagement_rate = Column(Float)  # ⭐ InstaDM NO calcula esto
    
    # ⭐ AI Scoring (InstaDM NO tiene)
    conversion_score = Column(Float, default=0.0)  # 0-100
    quality_tier = Column(SQLEnum(LeadQuality), nullable=True)
    ai_reasoning = Column(JSON, default=[])  # Razones del score
    
    # Enriquecimiento
    estimated_location = Column(String)
    interests = Column(JSON, default=[])  # Array de intereses detectados
    likely_profession = Column(String)
    
    # Origen del lead
    source = Column(String)  # "post_comments", "hashtag", etc.
    source_url = Column(String)  # URL del post/hashtag de origen
    scraped_at = Column(DateTime, default=datetime.utcnow)
    
    # Estado de contacto
    status = Column(SQLEnum(LeadStatus), default=LeadStatus.NEW)
    times_contacted = Column(Integer, default=0)
    last_contacted_at = Column(DateTime)
    replied_at = Column(DateTime)
    converted_at = Column(DateTime)
    
    # Datos enriquecidos
    email = Column(String)
    phone = Column(String)
    linkedin_url = Column(String)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    messages = relationship("Message", back_populates="lead")
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=True)
    campaign = relationship("Campaign", back_populates="leads")
