from datetime import datetime
from typing import Any
from ..models import UnifiedMessage, Platform, Contact, MessageContent
from .base import BaseAdapter

class LinkedInAdapter(BaseAdapter):
    """
    Normalizer for LinkedIn API responses.
    """
    
    def normalize_message(self, raw_data: Any) -> UnifiedMessage:
        """
        Expects a dict mimicking a LinkedIn message object.
        """
        msg_id = raw_data.get('id', 'unknown_id')
        body = raw_data.get('body', {})
        text = body.get('text', '')
        
        sender_urn = raw_data.get('createdFrom', {}).get('personURN', 'unknown_sender')
        thread_urn = raw_data.get('conversationUrn', 'unknown_thread')
        timestamp_ms = raw_data.get('createdAt', 0)

        return UnifiedMessage(
            message_id=msg_id,
            thread_id=thread_urn,
            platform=Platform.LINKEDIN,
            sender=Contact(id=sender_urn),
            recipient_id="me", 
            content=MessageContent(text=text),
            timestamp=datetime.fromtimestamp(timestamp_ms / 1000.0) if timestamp_ms else datetime.now(),
            is_incoming=True,
            metadata={"urn": sender_urn}
        )

    def normalize_thread(self, raw_data: Any) -> Any:
        pass
