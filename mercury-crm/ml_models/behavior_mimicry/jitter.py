import random
import math
from datetime import datetime, time
from typing import Dict, Optional

class AdaptiveJitter:
    """
    Jitter that learns from successful patterns and dynamically adjusts its parameters.
    """
    
    BASE_DELAYS = {
        "like": 2.0,
        "follow": 5.0,
        "dm": 15.0,
        "comment": 10.0,
        "view": 3.0,
        "scroll": 1.5
    }

    def __init__(self, aggressiveness: float = 0.5):
        """
        :param aggressiveness: 0.0 (very conservative) to 1.0 (very aggressive)
        """
        self.aggressiveness = aggressiveness

    def calculate_delay(
        self,
        action_type: str,
        account_health: float,  # 0.0 - 1.0 (1.0 is healthy)
        recent_success_rate: float, # 0.0 - 1.0
        time_of_day: Optional[datetime] = None
    ) -> float:
        """
        Calculates adaptive delay considering:
        - Action Type: DM, follow, like have different patterns.
        - Account Health: Burned accounts need more caution.
        - Recent Success Rate: Low success rate (blocks) => slow down.
        - Time of Day: Circadian patterns.
        
        Returns: seconds to wait.
        """
        if time_of_day is None:
            time_of_day = datetime.now()

        base = self.BASE_DELAYS.get(action_type, 5.0)
        
        # 1. Account Health Factor (Healthier = Faster)
        # If health is 1.0, factor is 1.0. If health is 0.5, factor is 2.0 (slower).
        health_factor = 1.0 + (1.0 - account_health) * 2.0
        
        # 2. Success Rate Factor (Higher Success = Faster)
        # If success is 1.0, factor is 1.0. If success is 0.8, factor is 1.25.
        # If success drops below 0.8, we slow down significantly.
        success_factor = 1.0
        if recent_success_rate < 0.95:
             success_factor = 1.0 + (0.95 - recent_success_rate) * 5.0
        
        # 3. Time of Day Factor (Circadian Rhythm)
        # Slower at night (00:00 - 06:00), Normal during day.
        hour = time_of_day.hour
        circadian_factor = 1.0
        if 0 <= hour < 6:
            circadian_factor = 1.5 # 50% slower at night
        elif 9 <= hour <= 12 or 18 <= hour <= 21:
            circadian_factor = 0.9 # Slightly faster during active hours
            
        # 4. Random Noise (Gamma Distribution approximation for right-skew)
        # We want a delay that is usually around the target, but sometimes longer.
        # simple randomization: +/- 30% then add a localized 'think time' spike
        random_factor = random.uniform(0.7, 1.3)
        
        # Occasional "distraction" (10% chance to add 5-20s extra delay)
        distraction_delay = 0
        if random.random() < 0.1:
            distraction_delay = random.uniform(5.0, 20.0)

        total_delay = (base * health_factor * success_factor * circadian_factor * random_factor) + distraction_delay
        
        return max(1.0, total_delay) # Never less than 1 second
