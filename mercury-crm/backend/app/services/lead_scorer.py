from typing import Dict, List
import openai
import json
import os
from app.models.lead import Lead, LeadQuality

class AILeadScorer:
    """
    Usa OpenAI API para scoring predictivo de leads (Migrated from Claude)
    """
    
    def __init__(self):
        # Fallback to a key if not set, or handle gracefully
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = openai.OpenAI(api_key=api_key)
        else:
            self.client = None
    
    async def score_lead(self, lead_profile: Dict) -> Dict:
        """
        Analiza un perfil y retorna score, quality, reasoning.
        """
        if not self.client:
            # Mock response if no API key
            return {
                "conversion_score": 75.0,
                "quality_tier": "warm",
                "reasoning": ["Good engagement rate", "Relevant bio keywords"],
                "suggested_opener": "Hey, saw your post regarding tech!",
                "best_time_to_contact": "afternoon"
            }

        prompt = f"""
        Analiza este perfil de Instagram y determina qué tan probable es que responda positivamente a un DM de prospección.
        
        Perfil:
        - Username: {lead_profile.get('instagram_username')}
        - Bio: {lead_profile.get('bio')}
        - Seguidores: {lead_profile.get('follower_count')}
        - Siguiendo: {lead_profile.get('following_count')}
        - Posts: {lead_profile.get('post_count')}
        - Engagement rate: {lead_profile.get('engagement_rate')}%
        
        Retorna un JSON con:
        {{
            "conversion_score": <0-100>,
            "quality_tier": "hot" | "warm" | "cold",
            "reasoning": ["razón 1", "razón 2"],
            "suggested_opener": "mensaje personalizado",
            "best_time_to_contact": "mañana" | "tarde" | "noche"
        }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o", 
                messages=[
                    {"role": "system", "content": "Eres un analista de leads experto."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content)
            return result
        except Exception as e:
            print(f"Error scoring lead: {e}")
            return {
                "conversion_score": 50.0,
                "quality_tier": "cold",
                "reasoning": ["Error calling AI service"],
                "suggested_opener": "Hi!",
                "best_time_to_contact": "anytime"
            }
    
    async def generate_personalized_message(
        self,
        lead_profile: Dict,
        campaign_goal: str,
        brand_voice: str
    ) -> str:
        """
        Genera mensaje ultra-personalizado.
        """
        if not self.client:
            return f"Hey {lead_profile.get('instagram_username')}, saw you're interested in our niche. Let's chat!"

        prompt = f"""
        Genera un DM de Instagram personalizado para:
        
        Perfil del lead:
        - Username: @{lead_profile.get('instagram_username')}
        - Bio: {lead_profile.get('bio')}
        
        Objetivo de la campaña: {campaign_goal}
        Tono de marca: {brand_voice}
        
        Retorna solo el mensaje, sin explicaciones.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Eres un copywriter experto."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return "Hello! I'd love to connect."

