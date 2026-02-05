import pytest
from datetime import datetime, timedelta
# Import all models to ensure registry is populated
from app.models.proxy import Proxy 
from app.models.account import Account
from app.services.warmup_strategy import WarmupStrategy
from app.core.rate_limits import AccountTier

def test_established_account_warmup():
    """
    Verifica que cuentas de 1+ año tengan warmup acelerado
    """
    # Simular cuenta de 400 días
    account = Account(
        id="test-123",
        created_at=datetime.utcnow() - timedelta(days=400),
        health_score=85.0,
        follower_count=500,
        is_verified=False,
        ban_count=0,
        warmup_started_at=datetime.utcnow()
    )
    
    # Día 1 de warmup
    warmup_service = WarmupStrategy(db=None)
    plan = warmup_service._established_account_warmup(account, None)
    
    # Debe empezar con 10 DMs (testing phase)
    assert plan["phase"] == "testing"
    assert plan["max_dms_today"] == 10
    
    # Simular día 10
    account.warmup_started_at = datetime.utcnow() - timedelta(days=10)
    plan = warmup_service._established_account_warmup(account, None)
    
    # Debe estar en ramp_up_accelerated con ~90 DMs
    assert plan["phase"] == "ramp_up_accelerated"
    assert plan["max_dms_today"] >= 80

def test_new_account_warmup():
    """Verifica que cuentas nuevas tengan warmup lento"""
    account = Account(
        id="new-123",
        created_at=datetime.utcnow() - timedelta(days=5),
        health_score=100.0,
        warmup_started_at=datetime.utcnow()
    )
    
    # Get config for NEW tier
    from app.core.rate_limits import get_rate_limit_config
    config = get_rate_limit_config(AccountTier.NEW)
    
    warmup_service = WarmupStrategy(db=None)
    plan = warmup_service._new_account_warmup(account, config)
    assert plan["max_dms_today"] <= 10
