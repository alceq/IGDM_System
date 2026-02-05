import re
import random
from datetime import datetime
from typing import Dict, Any

class MacroEngine:
    """
    Renders messages with dynamic placeholders, spintax, and intelligent fills.
    """
    
    EMOJIS = {
        "happy": ["😊", "😄", "✨", "🙌"],
        "professional": ["👋", "🤝", "🚀", "💡"],
        "urgent": ["⚠️", "⌛", "🔥", "📣"]
    }

    def render_macro(self, template: str, context: Dict[str, Any]) -> str:
        """
        Main rendering pipeline.
        """
        # 1. Spintax: {spintax:option1|option2|option3}
        template = self._process_spintax(template)
        
        # 2. Random Emojis: {random_emoji:category}
        template = self._process_emojis(template)
        
        # 3. Dynamic Context: {time_of_day}
        template = self._process_dynamic(template)

        # 4. Standard Placeholders: {first_name}, etc.
        # Using format() is risky if {} are used for other things, so we use simpler replace for now
        # or SafeSubstitute logic.
        for key, value in context.items():
            if value:
                template = template.replace(f"{{{key}}}", str(value))
            # Handle fallback? for now leave placeholder if missing or implement fallback syntax
            
        return template

    def _process_spintax(self, text: str) -> str:
        """
        Replaces {spintax:a|b|c} with random choice of a, b, or c.
        Recursive to handle nested? For simplicity: single level regex.
        """
        pattern = r"\{spintax:(.*?)\}"
        
        def replace(match):
            variants = match.group(1).split('|')
            return random.choice(variants)
            
        return re.sub(pattern, replace, text)

    def _process_emojis(self, text: str) -> str:
        """
        Replaces {random_emoji:category} with random emoji from category.
        """
        pattern = r"\{random_emoji:(.*?)\}"
        
        def replace(match):
            category = match.group(1)
            choices = self.EMOJIS.get(category, [""])
            return random.choice(choices)
            
        return re.sub(pattern, replace, text)

    def _process_dynamic(self, text: str) -> str:
        """
        Handles computed fields like {time_of_day}.
        """
        if "{time_of_day}" in text:
            hour = datetime.now().hour
            if 5 <= hour < 12:
                greeting = "Buenos días"
            elif 12 <= hour < 20:
                greeting = "Buenas tardes"
            else:
                greeting = "Buenas noches"
            text = text.replace("{time_of_day}", greeting)
            
        return text
