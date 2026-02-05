from datetime import datetime
from typing import Set, Dict

class ConsentManager:
    """
    Manages user consent, blocklists, and Right to Erasure (GDPR).
    """
    
    def __init__(self):
        # Mock DB
        self._blocklist: Set[str] = set()
        self._audit_log: list = []

    def load_blocklist(self, items: list):
        self._blocklist.update(items)

    def process_opt_out(self, contact_id: str, source: str = "STOP_KEYWORD") -> bool:
        """
        Adds contact to blocklist and logs the event.
        """
        if contact_id in self._blocklist:
            return False # Already blocked
            
        self._blocklist.add(contact_id)
        
        # Audit Log
        entry = {
            "contact_id": contact_id,
            "action": "OPT_OUT",
            "source": source,
            "timestamp": datetime.now().isoformat()
        }
        self._audit_log.append(entry)
        return True

    def check_consent(self, contact_id: str) -> bool:
        """
        Returns True if we are allowed to message this contact.
        """
        return contact_id not in self._blocklist

    def export_data(self, contact_id: str) -> Dict:
        """
        GDPR Right to Access
        """
        # Mock retrieval
        return {"contact_id": contact_id, "status": "blocked" if contact_id in self._blocklist else "active"}

    def erase_data(self, contact_id: str):
        """
        GDPR Right to Erasure
        """
        # In reality, this would delete from SQL/Redis
        # We keep the blocklist entry to prevent re-importing!
        self._audit_log.append({
            "contact_id": contact_id, 
            "action": "ERASE_DATA",
            "timestamp": datetime.now().isoformat()
        })
