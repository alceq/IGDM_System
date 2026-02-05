from app.workers.celery_app import celery_app
from app.services.ai_auto_reply import AIAutoReply
from app.models.conversation import Conversation, Message, MessageType, ConversationStatus
from app.core.database import SessionLocal
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

@celery_app.task(name="process_incoming_message")
def process_incoming_message( # Made synchronous for Celery, calling async inside if needed or blocking
    conversation_id: str,
    message_content: str
):
    """
    Procesa mensaje entrante y decide si auto-responder.
    Note: To properly run async code in Celery, we usually use `asgiref.sync.async_to_sync` or run in a thread.
    For simplicity in this mock-up, we assume the service methods are blocking or handled.
    (In real implementation, AI calls are IO bound so async is better, but Celery is sync by default).
    Let's shim it or assume we use asyncio.run()
    """
    import asyncio
    
    async def _async_process():
        db = SessionLocal()
        try:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).first()
            
            if not conversation or not conversation.is_auto_reply_enabled:
                return
            
            # Decidir si auto-responder
            ai_reply = AIAutoReply(db)
            should_reply = await ai_reply.should_auto_reply(conversation, message_content)
            
            if should_reply:
                brand_context = {
                    "name": "Mercury CRM",
                    "industry": "Tech",
                    "tone": "helpful"
                }
                
                reply_content = await ai_reply.generate_reply(
                    conversation,
                    message_content,
                    brand_context
                )
                
                # Guardar respuesta
                import uuid
                auto_reply_msg = Message(
                    id=str(uuid.uuid4()),
                    conversation_id=conversation_id,
                    type=MessageType.AUTO_REPLY,
                    content=reply_content,
                    was_auto_generated=True,
                    created_at=datetime.utcnow(),
                    is_read=True 
                )
                db.add(auto_reply_msg)
                
                conversation.status = ConversationStatus.REPLIED
                conversation.last_reply_at = datetime.utcnow()
                conversation.last_message_at = datetime.utcnow()
                
                db.commit()
                logger.info(f"✅ Auto-replied to conversation {conversation_id}")
            else:
                conversation.status = ConversationStatus.UNREAD
                conversation.priority_score = 90.0
                db.commit()
                logger.info(f"🔔 Conversation {conversation_id} escalated to human")
        
        finally:
            db.close()

    asyncio.run(_async_process())
