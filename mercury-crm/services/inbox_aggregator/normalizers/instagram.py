from datetime import datetime
from typing import Any
from ..models import UnifiedMessage, Platform, Contact, MessageContent
from .base import BaseAdapter

class InstagramAdapter(BaseAdapter):
    """
    Normalizer for Instagram Graph API webhooks/responses.
    """
    
    def normalize_message(self, raw_data: Any) -> UnifiedMessage:
        """
        Expects a dict mimicking an Instagram Webhook message object.
        """
        # Mocking extraction logic based on typical Graph API structure
        msg_id = raw_data.get('mid', 'unknown_id')
        text = raw_data.get('text', '')
        sender_id = raw_data.get('sender_id', 'unknown_sender')
        thread_id = raw_data.get('recipient_id', 'unknown_thread') # Simplified
        timestamp_ms = raw_data.get('timestamp', 0)
        
        # Determine content type
        content = MessageContent(text=text)
        attachments = raw_data.get('attachments', [])
        if attachments:
            att = attachments[0]
            content.media_type = att.get('type')
            content.media_url = att.get('payload', {}).get('url')

        return UnifiedMessage(
            message_id=msg_id,
            thread_id=thread_id,
            platform=Platform.INSTAGRAM,
            sender=Contact(id=sender_id),
            recipient_id="me", # Placeholder
            content=content,
            timestamp=datetime.fromtimestamp(timestamp_ms / 1000.0) if timestamp_ms else datetime.now(),
            is_incoming=True,
            metadata={"raw_source": "instagram_webhook"}
        )

    def normalize_thread(self, raw_data: Any) -> Any:
        pass
