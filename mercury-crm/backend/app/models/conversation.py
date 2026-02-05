from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base

class ConversationStatus(str, enum.Enum):
    UNREAD = "unread"
    READ = "read"
    REPLIED = "replied"
    CONVERTED = "converted"
    ARCHIVED = "archived"

class MessageType(str, enum.Enum):
    SENT = "sent"           # Mensaje enviado por nosotros
    RECEIVED = "received"    # Mensaje recibido del lead
    AUTO_REPLY = "auto_reply"  # ⭐ Respuesta automática de IA

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, index=True)
    
    # Relaciones
    user_id = Column(String, index=True)  # Dueño de la cuenta
    account_id = Column(String, ForeignKey("accounts.id"))  # Cuenta de IG que maneja el chat
    lead_id = Column(String, ForeignKey("leads.id"))  # Lead con quien se habla
    
    # account = relationship("Account") # Avoid circular dep
    # lead = relationship("Lead") # Avoid circular dep
    
    # Estado
    status = Column(SQLEnum(ConversationStatus), default=ConversationStatus.UNREAD)
    is_auto_reply_enabled = Column(Boolean, default=True)  # ⭐ Auto-reply con IA
    
    # Métricas
    message_count = Column(Integer, default=0)
    unread_count = Column(Integer, default=0)
    sentiment_score = Column(Float, default=0.0)  # -1 a 1
    conversion_score = Column(Float, default=0.0)  # 0-100
    priority_score = Column(Float, default=50.0)  # 0-100 (para sorting)
    
    # Timestamps
    first_message_at = Column(DateTime)
    last_message_at = Column(DateTime)
    last_reply_at = Column(DateTime)
    converted_at = Column(DateTime)
    
    # Tags/labels
    tags = Column(JSON, default=[])
    assigned_to_user_id = Column(String)  # Para team collaboration
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relation back to messages
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")

class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), index=True)
    
    type = Column(SQLEnum(MessageType))
    content = Column(Text)
    
    # Metadata
    is_read = Column(Boolean, default=False)
    was_auto_generated = Column(Boolean, default=False)  # ⭐ Si fue generado por IA
    generation_confidence = Column(Float)  # Confianza de la IA (0-1)
    
    # Legacy fields mapping (if needed to migrate from old schema, kept for safety)
    is_sender = Column(Boolean, default=True) 
    lead_id = Column(String, ForeignKey("leads.id"), nullable=True)
    lead = relationship("Lead", back_populates="messages")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    read_at = Column(DateTime)
    
    conversation = relationship("Conversation", back_populates="messages")
