from enum import Enum
from dataclasses import dataclass
from datetime import datetime, timedelta

class AccountTier(str, Enum):
    """Tier de cuenta basado en antigüedad y reputación"""
    NEW = "new"                    # <30 días
    WARMING = "warming"            # 30-180 días
    ESTABLISHED = "established"    # 180+ días, buena reputación
    VERIFIED = "verified"          # Verificada por Instagram
    PREMIUM = "premium"            # Cuenta premium con historial perfecto

@dataclass
class RateLimitConfig:
    """Configuración de límites por tier"""
    tier: AccountTier
    
    # Límites diarios
    max_dms_per_day: int
    max_follows_per_day: int
    max_likes_per_day: int
    max_comments_per_day: int
    
    # Límites por hora
    max_dms_per_hour: int
    max_actions_per_hour: int  # Total de acciones (DM + follow + like)
    
    # Velocidad mínima entre acciones (segundos)
    min_delay_between_dms: int
    min_delay_between_actions: int
    
    # Configuración de sesión
    max_session_duration_minutes: int
    min_session_break_minutes: int
    
    # Warmup específico
    warmup_daily_increment: int  # Cuánto aumentar por día

# ⭐ LÍMITES SEGUROS BASADOS EN INVESTIGACIÓN 2025-2026
RATE_LIMITS = {
    AccountTier.NEW: RateLimitConfig(
        tier=AccountTier.NEW,
        max_dms_per_day=40,
        max_follows_per_day=30,
        max_likes_per_day=100,
        max_comments_per_day=10,
        max_dms_per_hour=8,
        max_actions_per_hour=20,
        min_delay_between_dms=360,   # 6 minutos
        min_delay_between_actions=180,  # 3 minutos
        max_session_duration_minutes=20,
        min_session_break_minutes=60,
        warmup_daily_increment=5
    ),
    
    AccountTier.WARMING: RateLimitConfig(
        tier=AccountTier.WARMING,
        max_dms_per_day=75,
        max_follows_per_day=50,
        max_likes_per_day=200,
        max_comments_per_day=20,
        max_dms_per_hour=12,
        max_actions_per_hour=35,
        min_delay_between_dms=300,   # 5 minutos
        min_delay_between_actions=120,  # 2 minutos
        max_session_duration_minutes=35,
        min_session_break_minutes=45,
        warmup_daily_increment=10
    ),
    
    AccountTier.ESTABLISHED: RateLimitConfig(
        tier=AccountTier.ESTABLISHED,
        max_dms_per_day=150,  # ⭐ Para cuentas 1+ año
        max_follows_per_day=80,
        max_likes_per_day=400,
        max_comments_per_day=40,
        max_dms_per_hour=15,
        max_actions_per_hour=50,
        min_delay_between_dms=240,   # 4 minutos
        min_delay_between_actions=90,   # 1.5 minutos
        max_session_duration_minutes=45,
        min_session_break_minutes=30,
        warmup_daily_increment=15
    ),
    
    AccountTier.VERIFIED: RateLimitConfig(
        tier=AccountTier.VERIFIED,
        max_dms_per_day=200,
        max_follows_per_day=100,
        max_likes_per_day=500,
        max_comments_per_day=50,
        max_dms_per_hour=18,
        max_actions_per_hour=60,
        min_delay_between_dms=200,   # 3.3 minutos
        min_delay_between_actions=60,   # 1 minuto
        max_session_duration_minutes=60,
        min_session_break_minutes=20,
        warmup_daily_increment=20
    ),
    
    AccountTier.PREMIUM: RateLimitConfig(
        tier=AccountTier.PREMIUM,
        max_dms_per_day=250,  # Máximo absoluto
        max_follows_per_day=120,
        max_likes_per_day=600,
        max_comments_per_day=60,
        max_dms_per_hour=20,
        max_actions_per_hour=70,
        min_delay_between_dms=180,   # 3 minutos
        min_delay_between_actions=45,   # 45 segundos
        max_session_duration_minutes=90,
        min_session_break_minutes=15,
        warmup_daily_increment=25
    )
}

def get_rate_limit_config(tier: AccountTier) -> RateLimitConfig:
    """Retorna configuración de límites para un tier"""
    return RATE_LIMITS[tier]

def calculate_account_tier(
    account_age_days: int,
    follower_count: int,
    is_verified: bool,
    health_score: float,
    ban_history_count: int
) -> AccountTier:
    """
    Calcula el tier de una cuenta basado en múltiples factores
    """
    # Verificadas siempre son VERIFIED
    if is_verified:
        return AccountTier.VERIFIED
    
    # Cuentas con historial de baneos bajan de tier
    if ban_history_count > 2:
        return AccountTier.NEW  # Tratarla como nueva por seguridad
    
    # Cuentas con bajo health score son más conservadoras
    if health_score < 50:
        return AccountTier.NEW
    
    # Tier PREMIUM: cuenta perfecta
    if (account_age_days >= 365 and 
        follower_count >= 1000 and 
        health_score >= 90 and 
        ban_history_count == 0):
        return AccountTier.PREMIUM
    
    # Tier ESTABLISHED: 180+ días, buena reputación
    if account_age_days >= 180 and health_score >= 70:
        return AccountTier.ESTABLISHED
    
    # Tier WARMING: 30-180 días
    if account_age_days >= 30:
        return AccountTier.WARMING
    
    # Tier NEW: <30 días
    return AccountTier.NEW
