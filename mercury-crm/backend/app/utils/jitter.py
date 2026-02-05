import numpy as np
from datetime import datetime, time
from typing import Literal, Dict, Any
import random

class AdaptiveJitter:
    """
    Sistema de delays adaptativos que simula comportamiento humano real
    usando distribuciones estadísticas avanzadas
    """
    
    # Perfiles de comportamiento
    PROFILES: Dict[str, Dict[str, float]] = {
        "cauteloso": {"alpha": 3.0, "beta": 60.0, "base_delay": 90},
        "normal": {"alpha": 2.0, "beta": 40.0, "base_delay": 45},
        "activo": {"alpha": 1.5, "beta": 25.0, "base_delay": 25}
    }
    
    # Diferentes delays por tipo de acción
    ACTION_MULTIPLIERS = {
        "dm": 1.0,
        "follow": 0.7,
        "like": 0.5,
        "comment": 1.2,
        "story_view": 0.6
    }
    
    def __init__(self, profile: Literal["cauteloso", "normal", "activo"] = "normal"):
        self.profile_params = self.PROFILES[profile]
        self.history = []  # Historial de delays para análisis
    
    def calculate_delay(
        self,
        action_type: str,
        account_health: float,
        recent_success_rate: float,
        time_of_day: datetime
    ) -> float:
        """
        Calcula delay adaptativo en segundos
        
        Factores considerados:
        - Tipo de acción (DM tarda más que like)
        - Salud de la cuenta (0-100, menor = más conservador)
        - Success rate reciente (si hay fallos, slow down)
        - Hora del día (actividad circadiana)
        """
        
        # 1. Delay base usando distribución Gamma
        alpha = self.profile_params["alpha"]
        beta = self.profile_params["beta"]
        base_delay = np.random.gamma(alpha, beta)
        
        # 2. Multiplicador por tipo de acción
        action_multiplier = self.ACTION_MULTIPLIERS.get(action_type, 1.0)
        
        # 3. Penalty por baja salud de cuenta
        health_factor = 1.0 + (1.0 - account_health / 100.0)  # 1.0 a 2.0
        
        # 4. Penalty por baja success rate
        success_factor = 1.0
        if recent_success_rate < 0.8:
            success_factor = 1.5  # Slow down 50%
        elif recent_success_rate < 0.5:
            success_factor = 2.5  # Slow down 150%
        
        # 5. Factor circadiano (hora del día)
        circadian_factor = self._calculate_circadian_factor(time_of_day.time())
        
        # 6. Calcular delay final
        total_delay = (
            base_delay *
            action_multiplier *
            health_factor *
            success_factor *
            circadian_factor
        )
        
        # 7. Añadir ruido Perlin para naturalidad (±15%)
        perlin_noise = np.random.uniform(0.85, 1.15)
        final_delay = total_delay * perlin_noise
        
        # 8. Guardar en historial
        self.history.append(final_delay)
        
        return max(10.0, final_delay)  # Mínimo 10 segundos
    
    def _calculate_circadian_factor(self, time_of_day: time) -> float:
        """
        Simula patrones de actividad humana:
        - Alta actividad: 9am-12pm, 6pm-9pm
        - Baja actividad: 12am-6am
        - Media: resto del día
        """
        hour = time_of_day.hour
        
        # Curva sinusoidal con picos en horarios realistas
        # Normalizada entre 0.5 (mínimo) y 1.5 (máximo)
        base_curve = 1.0 + 0.5 * np.sin((hour - 6) * np.pi / 12)
        
        # Penalties específicos
        if 0 <= hour < 6:  # Madrugada
            return 0.3  # Muy poca actividad
        elif 9 <= hour < 12 or 18 <= hour < 21:  # Picos
            return 1.5
        else:
            return base_curve
    
    def get_statistics(self) -> dict:
        """Retorna estadísticas del historial de delays"""
        if not self.history:
            return {}
        
        return {
            "mean": np.mean(self.history),
            "std": np.std(self.history),
            "cv": np.std(self.history) / np.mean(self.history),  # Coefficient of variation
            "min": np.min(self.history),
            "max": np.max(self.history),
            "count": len(self.history)
        }
