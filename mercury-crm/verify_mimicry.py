import sys
import os
import time
import numpy as np
from collections import Counter

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'mercury-crm')))

try:
    from ml_models.behavior_mimicry.human_simulator import HumanSimulator, PersonalityType
    from ml_models.behavior_mimicry.jitter import AdaptiveJitter
    from services.message_orchestrator.proxy_manager import ProxyManager
    from services.message_orchestrator.circuit_breaker import SmartCircuitBreaker
except ImportError as e:
    print(f"Error importing modules: {e}")
    sys.exit(1)

def verify_mimicry_distribution():
    print("--- Verifying Mimicry Distribution ---")
    sim = HumanSimulator(PersonalityType.NORMAL)
    
    delays = []
    for _ in range(1000):
        # Simulate actions
        d = sim.suggest_next_delay("like")
        delays.append(d)
        
    delays = np.array(delays)
    mean = np.mean(delays)
    std = np.std(delays)
    cv = std / mean  # Coefficient of Variation
    
    print(f"Mean Delay: {mean:.2f}s")
    print(f"Std Dev: {std:.2f}s")
    print(f"Coeff of Variation: {cv:.2f}")
    
    if cv > 0.3:
        print("SUCCESS: High variability detected (CV > 0.3)")
    else:
        print("WARNING: Low variability detected.")
        
    # Check for identical delays
    unique_delays = len(set(delays))
    if unique_delays == len(delays):
        print("SUCCESS: No identical delays generated.")
    else:
        print(f"WARNING: {len(delays) - unique_delays} collisions detected.")

def verify_proxy_manager():
    print("\n--- Verifying Proxy Manager ---")
    proxies = [
        {'url': 'http://p1.com', 'country_code': 'US'},
        {'url': 'http://p2.com', 'country_code': 'US'},
        {'url': 'http://p3.com', 'country_code': 'DE'}
    ]
    pm = ProxyManager(proxies)
    
    # Test Sticky
    p1 = pm.get_proxy_for_account("acc1", "US")
    print(f"Account 1 assigned: {p1.url}")
    
    p1_again = pm.get_proxy_for_account("acc1", "US")
    print(f"Account 1 retry: {p1_again.url}")
    
    assert p1.url == p1_again.url, "Sticky session failed"
    print("SUCCESS: Sticky session working.")
    
    # Test Geo-matching
    p_de = pm.get_proxy_for_account("acc2", "DE")
    print(f"Account 2 (DE) assigned: {p_de.url}")
    assert p_de.country_code == 'DE', "Geo-matching failed"
    print("SUCCESS: Geo-matching working.")

def verify_circuit_breaker():
    print("\n--- Verifying Circuit Breaker ---")
    cb = SmartCircuitBreaker(failure_threshold=3, recovery_timeout=2)
    
    # Fail 3 times
    try: cb.call(lambda: 1/0)
    except: pass
    try: cb.call(lambda: 1/0)
    except: pass
    try: cb.call(lambda: 1/0)
    except: pass
    
    print(f"CB State after 3 fails: {cb.state}")
    
    if cb.can_execute():
        print("FAIL: Circuit should be open/degraded")
    else:
        print("SUCCESS: Circuit is blocking requests.")

if __name__ == "__main__":
    verify_mimicry_distribution()
    verify_proxy_manager()
    verify_circuit_breaker()
