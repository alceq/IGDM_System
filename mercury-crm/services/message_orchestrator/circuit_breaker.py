import time
import random
from enum import Enum
from typing import Callable, Any

class State(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    OPEN = "open"  # Broken (no requests allowed)

class SmartCircuitBreaker:
    """
    Intelligent Circuit Breaker with:
    - Exponential backoff
    - Jittered retry
    - Health degradation states
    - Canary recovery
    """
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 30):
        self.state = State.HEALTHY
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.last_failure_time = 0
        self.consecutive_successes = 0

    def fail(self):
        """Record a failure."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        self.consecutive_successes = 0
        
        # Degrade health
        if self.failure_count >= self.failure_threshold: # 5
            self.state = State.OPEN
            print("Circuit Breaker: OPEN (Broken)")
        elif self.failure_count >= self.failure_threshold / 2: # 2-3
            self.state = State.DEGRADED

    def success(self):
        """Record a success."""
        self.consecutive_successes += 1
        
        if self.state == State.OPEN:
            # If we were open and succeeded (canary), move to degraded first
            self.state = State.DEGRADED
            self.failure_count = self.failure_threshold / 2 # Reset halfway
        elif self.state == State.DEGRADED and self.consecutive_successes > 3:
            self.state = State.HEALTHY
            self.failure_count = 0

    def can_execute(self) -> bool:
        """
        Check if execution is allowed.
        Handles checking recovery timeout and canary logic.
        """
        if self.state == State.HEALTHY:
            return True
            
        if self.state == State.DEGRADED:
            # Allow some requests through (probabilistic throttling?)
            # For now, allow but watch closely.
            return True

        if self.state == State.OPEN:
            elapsed = time.time() - self.last_failure_time
            if elapsed > self.get_current_backoff():
                # Allow 1 test request (Canary)
                # In a real concurrent system, would use a lock or atomic flag
                return True 
            return False
            
        return True

    def get_current_backoff(self) -> float:
        """
        Exponential backoff with jitter.
        Delay = Base * 2^retries + Jitter
        """
        # Cap retries for calc to avoid huge delays
        attempts = min(self.failure_count, 6) 
        base_delay = self.recovery_timeout
        
        exponential_delay = base_delay * (2 ** (attempts - self.failure_threshold))
        # Ensure we don't go below base delay once open
        delay = max(base_delay, exponential_delay)
        
        # Add +/- 30% Jitter
        jitter = random.uniform(0.7, 1.3)
        return delay * jitter

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Wrapper to execute a function protected by the breaker.
        """
        if not self.can_execute():
            raise Exception("Circuit Breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self.success()
            return result
        except Exception as e:
            self.fail()
            raise e
