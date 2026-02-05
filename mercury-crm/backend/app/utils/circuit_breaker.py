from enum import Enum
from datetime import datetime, timedelta
from typing import Callable, Any
import asyncio
import numpy as np

class CircuitState(Enum):
    CLOSED = "closed"        # Funcionando normalmente
    OPEN = "open"            # Bloqueado por errores
    HALF_OPEN = "half_open"  # Probando recuperación

class SmartCircuitBreaker:
    """
    Circuit breaker con:
    - Exponential backoff
    - Jittered retry
    - Health degradation states
    - Auto-recovery con canary requests
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 300,  # 5 minutos
        expected_exception: Exception = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
        self.consecutive_successes = 0
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Ejecuta función con circuit breaker protection
        """
        
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            self._on_success()
            return result
        
        except self.expected_exception as e:
            self._on_failure()
            raise e
    
    def _on_success(self):
        """Maneja ejecución exitosa"""
        self.failure_count = 0
        self.consecutive_successes += 1
        
        if self.state == CircuitState.HALF_OPEN and self.consecutive_successes >= 3:
            self.state = CircuitState.CLOSED
            self.consecutive_successes = 0
    
    def _on_failure(self):
        """Maneja fallos con exponential backoff"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        self.consecutive_successes = 0
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
    
    def _should_attempt_reset(self) -> bool:
        """
        Decide si intentar recuperación usando:
        - Exponential backoff: 2^n * base_timeout
        - Jittered delay: ±30% aleatorio
        """
        if not self.last_failure_time:
            return True
        
        # Exponential backoff
        backoff_multiplier = 2 ** min(self.failure_count - self.failure_threshold, 5)
        backoff_seconds = self.recovery_timeout * backoff_multiplier
        
        # Jitter (±30%)
        jitter = np.random.uniform(0.7, 1.3)
        backoff_seconds *= jitter
        
        elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
        
        return elapsed >= backoff_seconds
