import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime

@dataclass
class Proxy:
    id: str
    url: str
    country_code: str
    latency_ms: float = 0.0
    error_count: int = 0
    success_count: int = 0
    consecutive_errors: int = 0
    is_blocked: bool = False
    last_used: datetime = field(default_factory=datetime.now)

class ProxyManager:
    """
    Manages a pool of proxies with health monitoring and rotation strategies.
    """
    def __init__(self, proxies: List[Dict[str, str]]):
        """
        :param proxies: List of dicts with 'url' and 'country_code'
        """
        self.proxies: Dict[str, Proxy] = {
            p['url']: Proxy(id=p.get('id', p['url']), url=p['url'], country_code=p.get('country_code', 'US'))
            for p in proxies
        }
        # Map account_id to proxy_url for sticky sessions
        self.sticky_sessions: Dict[str, str] = {}
        
    def get_proxy_for_account(self, account_id: str, account_country: str = "US") -> Optional[Proxy]:
        """
        Returns a suitable proxy for the given account.
        Implements Sticky Pattern: 1 Account = 1 Proxy (until it dies).
        """
        # 1. Check existing sticky proxy
        if account_id in self.sticky_sessions:
            proxy_url = self.sticky_sessions[account_id]
            proxy = self.proxies.get(proxy_url)
            if proxy and self._is_healthy(proxy):
                proxy.last_used = datetime.now()
                return proxy
            else:
                # Proxy dead or removed, unstick
                print(f"Proxy {proxy_url} unhealthy for account {account_id}, rotating.")
                del self.sticky_sessions[account_id]

        # 2. Find new best proxy (Geo-matched + Healthy)
        new_proxy = self._find_best_proxy(account_country)
        if new_proxy:
            self.sticky_sessions[account_id] = new_proxy.url
            new_proxy.last_used = datetime.now()
            return new_proxy
            
        return None

    def report_result(self, proxy_url: str, success: bool, latency_ms: float = 0.0):
        """
        Update proxy stats after a request.
        """
        proxy = self.proxies.get(proxy_url)
        if not proxy:
            return

        # Update latency (moving average)
        if latency_ms > 0:
            if proxy.latency_ms == 0:
                proxy.latency_ms = latency_ms
            else:
                proxy.latency_ms = (proxy.latency_ms * 0.9) + (latency_ms * 0.1)

        if success:
            proxy.success_count += 1
            proxy.error_count = 0  # Reset consecutive on success? Maybe not completely.
            proxy.consecutive_errors = 0
        else:
            proxy.error_count += 1
            proxy.consecutive_errors += 1
            
            # Circuit break individual proxy logic
            if proxy.consecutive_errors > 5:
                proxy.is_blocked = True
                print(f"Proxy {proxy.url} marked as BLOCKED due to consecutive errors.")

    def _is_healthy(self, proxy: Proxy) -> bool:
        """
        Determine if proxy is usable.
        """
        if proxy.is_blocked:
            return False
        if proxy.consecutive_errors > 3:
            return False
        # Latency check (e.g. > 3s is bad)
        if proxy.latency_ms > 3000:
            return False
        return True

    def _find_best_proxy(self, target_country: str) -> Optional[Proxy]:
        """
        Simple scoring algorithm to find best proxy.
        """
        candidates = [p for p in self.proxies.values() if self._is_healthy(p)]
        
        # Filter by country if possible
        geo_matches = [p for p in candidates if p.country_code == target_country]
        pool = geo_matches if geo_matches else candidates
        
        if not pool:
            return None
            
        # Sort by load (random for now to distribute) and health
        # In real system: check concurrent usages.
        return random.choice(pool)
