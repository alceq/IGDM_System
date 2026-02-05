import sys
import os
import asyncio
from datetime import datetime

# Add Backend to Path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'backend')))

from app.models.proxy import Proxy, ProxyStatus, ProxyType
from app.models.account import Account
from app.services.proxy_manager import ProxyManager
from app.core.security import encrypt_field

# Mock DB Session for verification
class MockSession:
    def __init__(self):
        self.proxies = []
        self.dirty = False
    
    def query(self, model):
        return self
    
    def filter(self, *args, **kwargs):
        # Very basic mock filter for the specific logic in ProxyManager
        # Assuming we just return all for this simple test or filter manually
        return self
    
    def order_by(self, *args):
        return self

    def all(self):
        # Return only active proxies for the "get_best_proxy" test
        return [p for p in self.proxies if p.status in [ProxyStatus.ACTIVE, ProxyStatus.DEGRADED]]

    def add(self, obj):
        self.proxies.append(obj)
    
    def commit(self):
        self.dirty = False

async def verify_proxy_logic():
    print("\n--- Verifying Proxy Logic ---")
    
    session = MockSession()
    manager = ProxyManager(db=session)
    
    # 1. Create Mock Proxy
    proxy = Proxy(
        id="proxy_1",
        host="1.2.3.4",
        port=8080,
        username="user",
        password_encrypted=encrypt_field("pass123"),
        provider="Oxylabs",
        location_country="US",
        status=ProxyStatus.ACTIVE,
        health_score=95.0,
        requests_today=100
    )
    session.add(proxy)
    
    # 2. Test Selection
    print("Testing Proxy Selection...")
    best = await manager.get_best_proxy_for_account("US")
    
    if best:
        print(f"Selected Proxy: {best.id} (Score: {best.health_score})")
        assert best.id == "proxy_1"
    else:
        print("FAILED: No proxy selected")
        return

    # 3. Test Health Calculation
    print("Testing Health Score Calculation...")
    proxy.latency_ms = 200 # Good latency
    proxy.success_rate = 99.0
    proxy.consecutive_failures = 0
    
    score = manager._calculate_health_score(proxy)
    print(f"Health Score (Good): {score}")
    assert score > 70
    
    proxy.latency_ms = 1500 # Bad latency
    proxy.consecutive_failures = 2
    score_bad = manager._calculate_health_score(proxy)
    print(f"Health Score (Bad): {score_bad}")
    assert score_bad < score
    
    print("SUCCESS: Proxy logic verified.")

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    loop.run_until_complete(verify_proxy_logic())
