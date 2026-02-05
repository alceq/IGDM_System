import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict

class HumanBehaviorSimulator:
    """
    Simula patrones de comportamiento humano realistas:
    - Sesiones de actividad
    - Micro-pausas
    - Variación natural
    """
    
    def generate_session_plan(
        self,
        total_actions: int,
        session_duration_minutes: int = None
    ) -> List[Dict]:
        """
        Genera un plan de sesión realista con:
        - Duración aleatoria (log-normal)
        - Número de acciones (Poisson)
        - Micro-pausas distribuidas
        """
        
        # Duración de sesión (distribución log-normal: 5-45 min)
        if not session_duration_minutes:
            session_duration_minutes = int(np.random.lognormal(mean=3.2, sigma=0.6))
            session_duration_minutes = max(5, min(45, session_duration_minutes))
        
        # Número de acciones en esta sesión (Poisson)
        lambda_param = total_actions / 5.0  # Asume ~5 sesiones
        actions_in_session = min(
            total_actions,
            int(np.random.poisson(lambda_param))
        )
        # Ensure at least one action if total_actions > 0
        if total_actions > 0 and actions_in_session == 0:
            actions_in_session = 1
        
        # Generar timestamps de acciones
        session_plan = []
        current_time = datetime.utcnow()
        
        for i in range(actions_in_session):
            # Delay entre acciones (Gamma distribution)
            delay_seconds = np.random.gamma(shape=2.0, scale=30.0)
            
            # Micro-pausa cada 5-10 acciones
            if i > 0 and i % np.random.randint(5, 11) == 0:
                delay_seconds += np.random.uniform(180, 900)  # 3-15 min
            
            current_time += timedelta(seconds=delay_seconds)
            
            session_plan.append({
                "action_number": i + 1,
                "scheduled_time": current_time,
                "delay_from_previous": delay_seconds
            })
        
        return session_plan
    
    def should_take_break(self, actions_completed: int) -> bool:
        """
        Decide si es momento de tomar un break largo
        Probabilidad aumenta con número de acciones
        """
        # Cada 20-30 acciones, 60% de probabilidad de break
        if actions_completed > 0 and actions_completed % np.random.randint(20, 31) == 0:
            return np.random.random() < 0.6
        return False
    
    def generate_break_duration(self) -> int:
        """Genera duración de break en segundos (30 min - 3 horas)"""
        return int(np.random.uniform(1800, 10800))
