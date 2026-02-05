import re
import random
from typing import List, Set

class AdvancedSpintax:
    """
    Spintax Engine v2.0
    Supports nested variations: {Hola|{Buenas|Qué tal}}
    """

    def parse(self, text: str) -> str:
        """
        Recursively parses spintax.
        """
        pattern = r"\{([^{}]*)\}"
        
        while True:
            match = re.search(pattern, text)
            if not match:
                break
            
            options = match.group(1).split('|')
            choice = random.choice(options)
            
            # Replace only the first occurrence found
            text = text[:match.start()] + choice + text[match.end():]
            
        return text

    def generate_variations(
        self, 
        template: str, 
        num_variations: int, 
        uniqueness_threshold: float = 0.7
    ) -> List[str]:
        """
        Generates N unique variations ensuring diversity.
        """
        variations = set()
        attempts = 0
        max_attempts = num_variations * 10 
        
        while len(variations) < num_variations and attempts < max_attempts:
            candidate = self.parse(template)
            
            # Check uniqueness against existing
            if self._is_unique(candidate, variations, uniqueness_threshold):
                variations.add(candidate)
            
            attempts += 1
            
        return list(variations)

    def _is_unique(self, candidate: str, existing: Set[str], threshold: float) -> bool:
        if not existing:
            return True
            
        candidate_tokens = set(candidate.lower().split())
        
        for item in existing:
            item_tokens = set(item.lower().split())
            
            # Jaccard Similarity
            intersection = len(candidate_tokens.intersection(item_tokens))
            union = len(candidate_tokens.union(item_tokens))
            
            similarity = intersection / union if union > 0 else 1.0
            
            if similarity > threshold:
                return False # Too similar
                
        return True
