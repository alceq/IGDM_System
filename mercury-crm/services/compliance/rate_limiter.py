import time
from typing import Dict, Optional
from dataclasses import dataclass

@dataclass
class RateLimitConfig:
    limit: int
    window_seconds: int

class SmartRateLimiter:
    """
    Hierarchical Token Bucket Rate Limiter.
    Tiers: Global System -> User/Plan -> Proxy IP -> Specific Account
    """
    
    def __init__(self):
        # In-memory storage for demo. Prod uses Redis.
        self._counters: Dict[str, list] = {} 

    def check_and_consume(self, resource_keys: Dict[str, str], limits: Dict[str, RateLimitConfig]) -> bool:
        """
        Checks ALL tiers. If ANY fail, returns False.
        resource_keys: {'global': 'sys', 'proxy': '1.2.3.4', 'account': 'acc_123'}
        """
        now = time.time()
        
        # 1. Check all limits without consuming
        for tier, key in resource_keys.items():
            if tier in limits:
                config = limits[tier]
                history = self._counters.get(f"{tier}:{key}", [])
                
                # Prune old timestamps
                valid_history = [t for t in history if t > now - config.window_seconds]
                
                if len(valid_history) >= config.limit:
                    return False # Limit Exceeded
        
        # 2. Consume tokens (add timestamp) if all checks passed
        for tier, key in resource_keys.items():
            if tier in limits:
                db_key = f"{tier}:{key}"
                history = self._counters.get(db_key, [])
                history = [t for t in history if t > now - limits[tier].window_seconds]
                history.append(now)
                self._counters[db_key] = history
                
        return True
