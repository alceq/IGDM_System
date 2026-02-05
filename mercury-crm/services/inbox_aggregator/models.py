from dataclasses import dataclass, field
from typing import Dict, Optional, Any
from enum import Enum
from datetime import datetime
import uuid

class Platform(Enum):
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    FACEBOOK = "facebook"
    WHATSAPP = "whatsapp"
    EMAIL = "email"

@dataclass
class Contact:
    id: str  # Platform specific ID
    username: Optional[str] = None
    full_name: Optional[str] = None
    profile_pic_url: Optional[str] = None
    is_verified: bool = False

@dataclass
class MessageContent:
    text: str
    media_url: Optional[str] = None
    media_type: Optional[str] = None # 'image', 'video', 'audio', 'file'
    voice_duration_seconds: Optional[int] = None

@dataclass
class UnifiedMessage:
    message_id: str
    thread_id: str
    platform: Platform
    sender: Contact
    recipient_id: str # The account ID owned by us
    content: MessageContent
    timestamp: datetime
    is_incoming: bool # True if received, False if sent by us
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # AI Enrichment
    sentiment_score: Optional[float] = None # -1.0 to 1.0
    intent_classification: Optional[str] = None # 'question', 'complaint', 'lead', 'spam'
    
    uuid: str = field(default_factory=lambda: str(uuid.uuid4()))
