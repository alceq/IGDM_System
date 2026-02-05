import sys
import os
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models.proxy import Proxy, ProxyStatus, ProxyType
from app.models.account import Account
from app.services.proxy_manager import ProxyManager
import uuid
import time

# Ensure tables exist
Base.metadata.create_all(bind=engine)

import asyncio

async def verify_proxy_scale():
    db = SessionLocal()
    try:
        print("--- Verifying Proxy Scale (target: 50) ---")
        
        # 1. Clear existing proxies for clean test
        db.query(Proxy).delete()
        db.commit()
        
        # 2. Bulk Create 50 Proxies
        print("Creating 50 mock proxies...")
        proxies = []
        for i in range(50):
            proxy = Proxy(
                id=str(uuid.uuid4()),
                host=f"192.168.1.{100+i}",
                port=8080,
                username=f"user{i}",
                password_encrypted=f"pass{i}",
                proxy_type=ProxyType.DATACENTER,
                status=ProxyStatus.ACTIVE,
                latency_ms=100 + i,
                location_country="US",
                requests_today=i # Vary load to test sorting
            )
            proxies.append(proxy)
        
        db.add_all(proxies)
        db.commit()
        
        count = db.query(Proxy).count()
        print(f"Total Proxies in DB: {count}")
        
        # 3. Test Proxy Manager Selection
        manager = ProxyManager(db)
        print("Testing Proxy Selection...")
        
        # Simulate getting proxies for 50 different accounts (or requests)
        # Since get_best_proxy_for_account sorts by load, it should pick different ones if we exclude used ones
        # typically sticky session logic handles the "rotation" by assigning a proxy to an account.
        
        selected_proxies = set()
        
        # We simulate selecting a proxy for a new session
        start_time = time.time()
        for i in range(50):
            # To force rotation in this test, we can simulate excluding the ones we just picked, 
            # OR we rely on the load balancer logic (requests_today). 
            # Since requests_today is static here, it will always pick the same "best" one unless we exclude.
            # Real rotation happens via: exclude_ids=[currently_failing_proxy] OR via sticky assignment.
            # Here we test "Capacity": can we pick from the 50?
            
            proxy = await manager.get_best_proxy_for_account(
                account_location="US",
                exclude_ids=list(selected_proxies)
            )
            
            if proxy:
                selected_proxies.add(proxy.id)
                # print(f"Selected: {proxy.host} (Load: {proxy.requests_today})")
            else:
                 print(f"❌ Failed to filter unique proxy at step {i}")
                 
        duration = time.time() - start_time
        print(f"Time to select 50 unique proxies: {duration:.4f}s")
        print(f"Unique proxies selected: {len(selected_proxies)}")
        
        if len(selected_proxies) == 50:
             print("✅ Scale Verified: System efficiently managed 50 unique proxies.")
        else:
             print(f"⚠️ Scale Warning: Only {len(selected_proxies)} unique proxies accessed.")

    except Exception as e:
        print(f"❌ Error during verification: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(verify_proxy_scale())
