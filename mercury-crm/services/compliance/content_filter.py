import re
from typing import List

class ContentFilter:
    """
    Basic regex-based content moderation.
    """
    
    FORBIDDEN_WORDS = [
        "free money", "winner", "lottery", "urgent", "click here", "password"
    ]
    
    SUSPICIOUS_LINKS = [
        r"bit\.ly", r"tinyurl\.com"
    ]

    def validate_content(self, text: str) -> bool:
        """
        Returns True if content is safe. False if it violates rules.
        """
        lower_text = text.lower()
        
        # 1. Check prohibited keywords
        for word in self.FORBIDDEN_WORDS:
            if word in lower_text:
                return False
                
        # 2. Check suspicious links
        for pattern in self.SUSPICIOUS_LINKS:
            if re.search(pattern, lower_text):
                return False
                
        return True
