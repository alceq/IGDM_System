import numpy as np
import sys
import os
from datetime import datetime

# Adjust path to find app module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.utils.jitter import AdaptiveJitter

def test_jitter_variability():
    """
    Verifica que el jitter tenga alta variabilidad (CV > 0.3)
    """
    jitter = AdaptiveJitter(profile="normal")
    
    delays = []
    for _ in range(1000):
        delay = jitter.calculate_delay(
            action_type="dm",
            account_health=80.0,
            recent_success_rate=0.95,
            time_of_day=datetime.now()
        )
        delays.append(delay)
    
    stats = jitter.get_statistics()
    
    # Coefficient of variation debe ser > 0.3
    print(f"Stats: {stats}")
    assert stats["cv"] > 0.3, f"CV muy bajo: {stats['cv']}"
    
    # No debe haber delays idénticos
    unique_delays = len(set(delays))
    assert unique_delays > 900, f"Muy pocos delays únicos: {unique_delays}"

def test_no_autocorrelation():
    """
    Verifica que no haya patrones detectables (autocorrelación baja)
    """
    jitter = AdaptiveJitter(profile="normal")
    
    delays = [
        jitter.calculate_delay("dm", 80.0, 0.95, datetime.now())
        for _ in range(500)
    ]
    
    # Calcular autocorrelación lag-1
    autocorr = np.corrcoef(delays[:-1], delays[1:])[0, 1]
    
    print(f"Autocorrelation: {autocorr}")
    # Autocorrelación debe ser cercana a 0
    assert abs(autocorr) < 0.2, f"Autocorrelación muy alta: {autocorr}"

if __name__ == "__main__":
    # Allow running directly for quick verification
    test_jitter_variability()
    test_no_autocorrelation()
    print("All tests passed manually!")
