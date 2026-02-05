from typing import List, Dict

class ResponseSuggester:
    """
    Mock implementation of an AI response suggester (like BERT/GPT).
    """
    
    def __init__(self):
        # In a real impl, load model here
        pass

    def suggest_responses(self, conversation_context: str, num_suggestions: int = 3) -> List[Dict[str, float]]:
        """
        Returns a list of suggested responses with confidence scores.
        """
        # Mock logic
        suggestions = [
            {"text": "Gracias por tu mensaje, lo revisaremos pronto.", "score": 0.95},
            {"text": "¿Podrías darnos más detalles sobre tu consulta?", "score": 0.88},
            {"text": "Claro, aquí tienes la información solicitada.", "score": 0.75},
        ]
        
        return suggestions[:num_suggestions]
