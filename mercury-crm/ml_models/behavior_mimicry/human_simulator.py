import time
import random
import math
import numpy as np
from datetime import datetime, timedelta
from typing import List, Optional
from dataclasses import dataclass
from enum import Enum

from .jitter import AdaptiveJitter

class PersonalityType(Enum):
    CAUTIOUS = "cautious"
    NORMAL = "normal"
    ACTIVE = "active"

@dataclass
class SessionConfig:
    min_duration_minutes: int
    max_duration_minutes: int
    actions_per_minute: float
    break_probability: float

class HumanSimulator:
    """
    Simulates human behavior patterns using statistical distributions.
    """
    
    PERSONALITIES = {
        PersonalityType.CAUTIOUS: {
            "gamma_shape": 2.0, "gamma_scale": 1.0, 
            "session": SessionConfig(5, 20, 2.0, 0.4)
        },
        PersonalityType.NORMAL: {
            "gamma_shape": 1.5, "gamma_scale": 0.8,
            "session": SessionConfig(15, 45, 5.0, 0.2)
        },
        PersonalityType.ACTIVE: {
            "gamma_shape": 1.2, "gamma_scale": 0.5,
            "session": SessionConfig(30, 90, 8.0, 0.1)
        }
    }

    def __init__(self, personality: PersonalityType = PersonalityType.NORMAL):
        self.personality = personality
        self.params = self.PERSONALITIES[personality]
        self.jitter = AdaptiveJitter()

    def get_time_between_actions(self) -> float:
        """
        Returns a time delay (seconds) based on Gamma distribution.
        Gamma is better than Gaussian for human reaction times (right-skewed).
        """
        shape = self.params["gamma_shape"]
        scale = self.params["gamma_scale"]
        # Base reaction time from Gamma
        delay = np.random.gamma(shape, scale)
        return max(0.5, delay) # Minimum 0.5s human reaction limit

    def is_active_hour(self, current_time: datetime) -> bool:
        """
        Determines if the simulated human is active based on circadian rhythm.
        Sinusoidal probability + Perlin-like noise.
        """
        hour = current_time.hour
        # Peak activity 9am-12pm and 6pm-9pm
        # Low activity 12am-6am
        
        # Simple probability curve based on hour
        if 0 <= hour < 6:
            base_prob = 0.05
        elif 9 <= hour <= 12 or 18 <= hour <= 21:
            base_prob = 0.95
        else:
            base_prob = 0.60
            
        return random.random() < base_prob

    def generate_session_plan(self) -> dict:
        """
        Generates a plan for a user session.
        """
        config: SessionConfig = self.params["session"]
        
        # Log-normal distribution for session duration
        # We target the range [min, max] roughly
        mu = math.log( (config.min_duration_minutes + config.max_duration_minutes) / 2 )
        sigma = 0.5
        duration_minutes = np.random.lognormal(mu, sigma)
        duration_minutes = max(config.min_duration_minutes, min(config.max_duration_minutes, duration_minutes))
        
        # Poisson distribution for number of actions
        expected_actions = int(duration_minutes * config.actions_per_minute)
        num_actions = np.random.poisson(expected_actions)
        
        return {
            "duration_minutes": round(duration_minutes, 2),
            "num_actions": num_actions,
            "personality": self.personality.value
        }

    def should_take_micro_break(self, actions_since_last_break: int) -> bool:
        """
        Decides if a micro-break (coffee sip, distraction) occurs.
        """
        # Linear probability increase
        prob = actions_since_last_break * 0.05
        return random.random() < prob

    def suggest_next_delay(self, action_type: str, account_health: float = 1.0, success_rate: float = 1.0) -> float:
        """
        Combines Gamma distribution reaction time with Adaptive Jitter integration.
        """
        reaction_time = self.get_time_between_actions()
        jitter_delay = self.jitter.calculate_delay(action_type, account_health, success_rate)
        
        return reaction_time + jitter_delay
