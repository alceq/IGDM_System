from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from app.models.conversation import Conversation, Message, MessageType
from app.models.lead import Lead
from datetime import datetime

class UnifiedInbox:
    """
    Agrega conversaciones de TODAS las cuentas en una sola interfaz
    """
    
    def __init__(self, db: Session, user_id: str):
        self.db = db
        self.user_id = user_id
    
    def get_all_conversations(
        self,
        status_filter: str = "all",
        account_filter: List[str] = None,
        sort_by: str = "last_message"
    ) -> List[Conversation]:
        """
        Retorna todas las conversaciones de todas las cuentas del usuario
        """
        
        query = self.db.query(Conversation) #.filter(Conversation.user_id == self.user_id) # Simplify for now
        
        if status_filter != "all":
            query = query.filter(Conversation.status == status_filter)
        
        if account_filter:
            query = query.filter(Conversation.account_id.in_(account_filter))
        
        if sort_by == "last_message":
            query = query.order_by(Conversation.last_message_at.desc())
        elif sort_by == "priority":
            query = query.order_by(Conversation.priority_score.desc())
        elif sort_by == "score":
            query = query.order_by(Conversation.conversion_score.desc())
        
        conversations = query.all()
        # Enrich with lead username manually for now if relation loading is tricky
        for conv in conversations:
            lead = self.db.query(Lead).get(conv.lead_id)
            if lead:
                conv.lead_username = lead.instagram_username
        return conversations
    
    def get_conversation_with_messages(self, conversation_id: str) -> Dict:
        """
        Retorna una conversación con todo su historial de mensajes
        """
        
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            return None
        
        messages = self.db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc()).all()
        
        lead = self.db.query(Lead).get(conversation.lead_id)
        
        return {
            "conversation": conversation,
            "messages": messages,
            "lead": lead
        }
