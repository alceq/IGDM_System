from fastapi import APIRouter, Depends, WebSocket, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.inbox_aggregator import UnifiedInbox
from app.models.conversation import Conversation, Message
from typing import List, Optional
import uuid
from datetime import datetime

router = APIRouter()

@router.get("/inbox/conversations")
async def get_conversations(
    status: str = "all",
    sort_by: str = "last_message",
    db: Session = Depends(get_db)
):
    """
    Retorna todas las conversaciones del inbox unificado
    """
    inbox = UnifiedInbox(db, user_id="current_user")
    conversations = inbox.get_all_conversations(
        status_filter=status,
        sort_by=sort_by
    )
    return conversations

@router.get("/inbox/conversations/{conversation_id}")
async def get_conversation_detail(
    conversation_id: str,
    db: Session = Depends(get_db)
):
    """
    Retorna una conversación con su historial completo
    """
    inbox = UnifiedInbox(db, user_id="current_user")
    detail = inbox.get_conversation_with_messages(conversation_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return detail

@router.post("/inbox/conversations/{conversation_id}/reply")
async def send_manual_reply(
    conversation_id: str,
    message: str, # In body maybe?
    db: Session = Depends(get_db)
):
    # For now accept message as query param for simplicity or body if we defined a model
    # Moving to body in real implementation
    import uuid
    from app.models.conversation import MessageType
    
    msg = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        type=MessageType.SENT,
        content=message,
        created_at=datetime.utcnow(),
        is_read=True
    )
    db.add(msg)
    
    # Update conversation
    conv = db.query(Conversation).get(conversation_id)
    conv.last_message_at = datetime.utcnow()
    conv.last_reply_at = datetime.utcnow()
    conv.status = "replied"
    
    db.commit()
    return {"success": True}

@router.post("/inbox/conversations/{conversation_id}/toggle-auto-reply")
async def toggle_auto_reply(
    conversation_id: str,
    enabled: bool,
    db: Session = Depends(get_db)
):
    """
    Activa/desactiva auto-reply para una conversación específica
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
         raise HTTPException(status_code=404, detail="Conversation not found")
            
    conversation.is_auto_reply_enabled = enabled
    db.commit()
    
    return {"success": True, "auto_reply_enabled": enabled}
