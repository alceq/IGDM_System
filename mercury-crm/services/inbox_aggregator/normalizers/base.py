from abc import ABC, abstractmethod
from typing import Any, List
from ..models import UnifiedMessage

class BaseAdapter(ABC):
    """
    Abstract base class for platform-specific message normalizers.
    """
    
    @abstractmethod
    def normalize_message(self, raw_data: Any) -> UnifiedMessage:
        """
        Converts raw platform data into a UnifiedMessage.
        """
        pass
        
    @abstractmethod
    def normalize_thread(self, raw_data: Any) -> Any:
        """
        Normalizes thread/conversation data.
        """
        pass
