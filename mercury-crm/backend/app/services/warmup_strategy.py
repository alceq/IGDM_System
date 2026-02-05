from datetime import datetime, timedelta
from typing import Dict, List
from sqlalchemy.orm import Session
from app.models.account import Account, AccountStatus
from app.core.rate_limits import calculate_account_tier, get_rate_limit_config, AccountTier

class WarmupStrategy:
    """
    Estrategia de warmup adaptativa para cuentas establecidas (1+ año)
    
    IMPORTANTE: Cuentas con 1+ año NO necesitan warmup desde 0.
    Pueden empezar directamente con volúmenes moderados.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_warmup_plan(self, account: Account) -> Dict:
        """
        Genera plan de warmup basado en la edad real de la cuenta
        """
        account_age_days = (datetime.utcnow() - account.created_at).days
        
        # Calcular tier dinámicamente
        tier = calculate_account_tier(
            account_age_days=account_age_days,
            follower_count=account.follower_count or 0,
            is_verified=account.is_verified or False,
            health_score=account.health_score,
            ban_history_count=account.ban_count or 0
        )
        
        config = get_rate_limit_config(tier)
        
        # ⭐ CUENTAS ESTABLECIDAS (1+ año): Warmup acelerado
        if tier in [AccountTier.ESTABLISHED, AccountTier.VERIFIED, AccountTier.PREMIUM]:
            return self._established_account_warmup(account, config)
        
        # Cuentas warming/new: warmup tradicional
        elif tier == AccountTier.WARMING:
            return self._warming_account_warmup(account, config)
        
        else:  # NEW
            return self._new_account_warmup(account, config)
    
    def _established_account_warmup(self, account: Account, config) -> Dict:
        """
        Warmup para cuentas ESTABLECIDAS (1+ año en Instagram)
        
        Estrategia:
        - Día 1-3: Empezar con 10 DMs/día (testing)
        - Día 4-7: Aumentar a 30 DMs/día
        - Día 8-14: Aumentar a 60 DMs/día
        - Día 15+: Aumentar a 100-150 DMs/día (límite establecido)
        
        Total warmup: ~14 días (mucho más rápido que cuentas nuevas)
        """
        days_in_system = (datetime.utcnow() - account.warmup_started_at).days if account.warmup_started_at else 0
        
        # Fase 1: Testing inicial (Días 1-3)
        if days_in_system < 3:
            return {
                "phase": "testing",
                "day": days_in_system + 1,
                "max_dms_today": 10,
                "max_dms_per_hour": 3,
                "recommended_actions": [
                    "Enviar DMs solo a seguidores mutuos",
                    "Responder a mensajes existentes",
                    "Interactuar orgánicamente (likes, views)"
                ],
                "estimated_completion": "2 días restantes"
            }
        
        # Fase 2: Ramp-up moderado (Días 4-7)
        elif days_in_system < 7:
            return {
                "phase": "ramp_up_moderate",
                "day": days_in_system + 1,
                "max_dms_today": 30,
                "max_dms_per_hour": 6,
                "recommended_actions": [
                    "Aumentar volumen gradualmente",
                    "Mezclar DMs fríos (50%) con respuestas (50%)",
                    "Mantener personalización alta"
                ],
                "estimated_completion": f"{7 - days_in_system} días restantes"
            }
        
        # Fase 3: Ramp-up acelerado (Días 8-14)
        elif days_in_system < 14:
            return {
                "phase": "ramp_up_accelerated",
                "day": days_in_system + 1,
                "max_dms_today": 60 + ((days_in_system - 7) * 10),  # 60, 70, 80...
                "max_dms_per_hour": 10,
                "recommended_actions": [
                    "Aumentar progresivamente hasta 100 DMs/día",
                    "Monitorear tasa de respuesta",
                    "Ajustar si hay señales de ban"
                ],
                "estimated_completion": f"{14 - days_in_system} días restantes"
            }
        
        # Fase 4: Full capacity (Día 15+)
        else:
            account.is_warmed_up = True
            account.status = AccountStatus.ACTIVE
            self.db.commit()
            
            return {
                "phase": "full_capacity",
                "day": days_in_system + 1,
                "max_dms_today": config.max_dms_per_day,  # 150 para ESTABLISHED
                "max_dms_per_hour": config.max_dms_per_hour,  # 15
                "recommended_actions": [
                    "Operar a capacidad completa",
                    "Mantener monitoreo de health score",
                    "Respetar siempre delays entre mensajes"
                ],
                "estimated_completion": "✅ Warmup completado"
            }
    
    def _warming_account_warmup(self, account: Account, config) -> Dict:
        """Warmup para cuentas de 30-180 días"""
        days_in_system = (datetime.utcnow() - account.warmup_started_at).days if account.warmup_started_at else 0
        
        # Warmup de 21 días para WARMING
        if days_in_system < 7:
            max_dms = 20
        elif days_in_system < 14:
            max_dms = 40
        elif days_in_system < 21:
            max_dms = 60
        else:
            account.is_warmed_up = True
            account.status = AccountStatus.ACTIVE
            self.db.commit()
            max_dms = config.max_dms_per_day  # 75
        
        return {
            "phase": "warming" if days_in_system < 21 else "full_capacity",
            "day": days_in_system + 1,
            "max_dms_today": max_dms,
            "max_dms_per_hour": min(max_dms // 8, config.max_dms_per_hour),
            "estimated_completion": f"{max(0, 21 - days_in_system)} días restantes"
        }
    
    def _new_account_warmup(self, account: Account, config) -> Dict:
        """Warmup tradicional para cuentas nuevas (<30 días)"""
        days_in_system = (datetime.utcnow() - account.warmup_started_at).days if account.warmup_started_at else 0
        
        # Warmup de 30 días para NEW
        if days_in_system < 7:
            max_dms = 10
        elif days_in_system < 14:
            max_dms = 20
        elif days_in_system < 21:
            max_dms = 30
        elif days_in_system < 30:
            max_dms = 35
        else:
            account.is_warmed_up = True
            account.status = AccountStatus.ACTIVE
            self.db.commit()
            max_dms = config.max_dms_per_day  # 40
        
        return {
            "phase": "new_account_warmup" if days_in_system < 30 else "full_capacity",
            "day": days_in_system + 1,
            "max_dms_today": max_dms,
            "max_dms_per_hour": min(max_dms // 8, config.max_dms_per_hour),
            "estimated_completion": f"{max(0, 30 - days_in_system)} días restantes"
        }
