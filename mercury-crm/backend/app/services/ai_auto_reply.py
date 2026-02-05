import openai
import json
from typing import Dict, Optional
from sqlalchemy.orm import Session
from app.models.conversation import Conversation, Message, MessageType
import os

class AIAutoReply:
    """
    Responde automáticamente a mensajes usando OpenAI API (Migrated from Claude)
    """
    
    def __init__(self, db: Session):
        self.db = db
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = openai.OpenAI(api_key=api_key)
        else:
            self.client = None
    
    async def should_auto_reply(
        self,
        conversation: Conversation,
        incoming_message: str
    ) -> bool:
        """
        Decide si debe responder automáticamente o escalar a humano
        """
        if not self.client:
            return False # No API key, safe default

        prompt = f"""
        Analiza este mensaje entrante y determina si puede responderse automáticamente:
        
        Mensaje: "{incoming_message}"
        
        Contexto de conversación:
        - Número de mensajes previos: {conversation.message_count}
        - Sentiment previo: {conversation.sentiment_score}
        
        Retorna JSON:
        {{
            "can_auto_reply": true/false,
            "reason": "explicación",
            "requires_human": true/false
        }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "eres un asistente de análisis de CRM."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content)
            return result.get("can_auto_reply", False) and not result.get("requires_human", False)
        except:
            return False
    
    async def generate_reply(
        self,
        conversation: Conversation,
        incoming_message: str,
        brand_context: Dict
    ) -> str:
        """
        Genera respuesta automática contextual
        """
        if not self.client:
            return "Thanks for your message! A team member will get back to you shortly."

        # Obtener historial de conversación
        previous_messages = self.db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at.asc()).limit(10).all()
        
        history_text = "\n".join([
            f"{'Lead' if msg.type == MessageType.RECEIVED else 'Us'}: {msg.content}"
            for msg in previous_messages
        ])
        
        prompt = f"""
        Genera una respuesta natural y profesional a este mensaje de Instagram DM.
        
        Contexto de marca:
        - Nombre: {brand_context.get('name')}
        - Industria: {brand_context.get('industry')}
        
        Historial de conversación:
        {history_text}
        
        Mensaje entrante:
        "{incoming_message}"
        
        Retorna solo la respuesta, sin explicaciones.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Eres un experto en customer success."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content.strip()
        except:
            return "Received, thank you!"
