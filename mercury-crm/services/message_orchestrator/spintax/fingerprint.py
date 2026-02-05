import hashlib
import re

class ContentFingerprint:
    """
    Generates hashes of message content to detect duplicate logic/structure.
    """
    
    def calculate_hash(self, message: str) -> str:
        """
        Generates a hash based on structure, distinct from exact text.
        Structure includes: punctuation, sentence length, and simplified n-grams.
        """
        # 1. Normalize: lowercase
        text = message.lower()
        
        # 2. Extract structure (punctuation only)
        punctuation = re.sub(r'[a-zA-Z0-9\s]', '', text)
        
        # 3. Extract word lengths sequence
        words = text.split()
        word_lengths = "".join([str(len(w)) for w in words])
        
        # 4. Create composite string
        composite = f"{punctuation}|{word_lengths}"
        
        # 5. SHA-256 Hash
        return hashlib.sha256(composite.encode()).hexdigest()

class AntiSpamDB:
    """
    Mock DB interface for checking message history.
    """
    def __init__(self):
        self._seen_hashes = set()

    def is_spam(self, message: str) -> bool:
        msg_hash = ContentFingerprint().calculate_hash(message)
        if msg_hash in self._seen_hashes:
            return True
        self._seen_hashes.add(msg_hash)
        return False
