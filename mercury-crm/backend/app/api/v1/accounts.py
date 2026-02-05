from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.account import Account
from app.services.warmup_strategy import WarmupStrategy
from app.workers.sender_worker import initialize_warmup_for_account
from datetime import datetime

router = APIRouter()

@router.get("/accounts/{account_id}/warmup-status")
async def get_warmup_status(
    account_id: str,
    db: Session = Depends(get_db)
):
    """
    Obtiene el estado actual del warmup de una cuenta
    """
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    warmup_service = WarmupStrategy(db)
    
    # Ensure warmup metrics key is secure
    try:
        warmup_plan = warmup_service.get_warmup_plan(account)
    except Exception as e:
        warmup_plan = {"error": str(e), "max_dms_today": 0}
    
    account_age_days = (datetime.utcnow() - account.created_at).days
    
    return {
        "account_id": account_id,
        "username": account.username,
        "account_age_days": account_age_days,
        "is_warmed_up": account.is_warmed_up,
        "status": account.status,
        "warmup_plan": warmup_plan,
        "today_stats": {
            "messages_sent": account.messages_sent_today,
            "limit": warmup_plan.get("max_dms_today", 0),
            "percentage": round((account.messages_sent_today / max(1, warmup_plan.get("max_dms_today", 1))) * 100, 1)
        }
    }

@router.post("/accounts/{account_id}/start-warmup")
async def start_warmup(
    account_id: str,
    db: Session = Depends(get_db)
):
    """
    Inicia el proceso de warmup para una cuenta
    """
    # Trigger celery task
    task = initialize_warmup_for_account.delay(account_id)
    
    return {
        "success": True,
        "task_id": task.id,
        "message": "Warmup initialized"
    }
