from celery import Task
from sqlalchemy.orm import Session
from app.workers.celery_app import app
from app.core.database import SessionLocal
from app.models.account import Account, AccountStatus
from app.models.conversation import Message
from app.models.lead import Lead
from app.models.campaign import Campaign
from app.services.warmup_strategy import WarmupStrategy
from app.core.rate_limits import calculate_account_tier, get_rate_limit_config
from app.utils.jitter import AdaptiveJitter
from datetime import datetime, timedelta
import logging
import asyncio

logger = logging.getLogger(__name__)

@app.task(bind=True, max_retries=None)
def send_dm_with_rate_limiting(
    self,
    account_id: str,
    recipient_username: str,
    message_content: str,
    campaign_id: str = None,
    jitter_applied: bool = False
):
    """
    Envía DM respetando límites de warmup y rate limits de Instagram.
    Uses non-blocking retries for delays > 5s.
    """
    db = SessionLocal()
    
    try:
        # 1. Obtener cuenta y warmup plan
        account = db.query(Account).filter(Account.id == account_id).first()
        if not account:
            # If account missing, fail hard (don't retry endlessly)
            logger.error(f"Account {account_id} not found")
            return {"success": False, "reason": "account_not_found"}

        # RENDER OPTION: Modify message based on Account Configuration
        # Always run this (idempotent if no tags)
        if account.configuration and isinstance(account.configuration, dict):
            for key, value in account.configuration.items():
                placeholder = f"{{{{account.{key}}}}}"
                if placeholder in message_content:
                    message_content = message_content.replace(placeholder, str(value))
        
        warmup_service = WarmupStrategy(db)
        warmup_plan = warmup_service.get_warmup_plan(account)
        
        # 2. Verificar límites del plan de warmup
        if account.messages_sent_today >= warmup_plan["max_dms_today"]:
            logger.warning(
                f"Account {account_id} reached warmup limit: "
                f"{account.messages_sent_today}/{warmup_plan['max_dms_today']}"
            )
            # Re-queue for tomorrow? Or just fail this specific attempt?
            # For a campaign dispatch, failure is better so we don't clog queue.
            # The campaign engine should reschedule.
            return {
                "success": False,
                "reason": "warmup_daily_limit_reached",
                "limit": warmup_plan["max_dms_today"]
            }
        
        # 3. Verificar límites por hora
        # 3. Verificar límites por hora
        # Note: Message does not have account_id, so we join Conversation
        from app.models.conversation import Conversation
        messages_last_hour = db.query(Message).join(Conversation).filter(
            Conversation.account_id == account_id,
            Message.sent_at >= datetime.utcnow() - timedelta(hours=1)
        ).count()
        
        if messages_last_hour >= warmup_plan["max_dms_per_hour"]:
            logger.warning(
                f"Account {account_id} reached hourly limit: "
                f"{messages_last_hour}/{warmup_plan['max_dms_per_hour']}"
            )
            # Retrasar el task 15 minutos (Non-blocking)
            raise self.retry(countdown=900)
        
        # 4. Calcular delay adaptativo (Solo si no se ha aplicado ya)
        if not jitter_applied:
            tier = calculate_account_tier(
                account_age_days=(datetime.utcnow() - account.created_at).days,
                follower_count=account.follower_count or 0,
                is_verified=account.is_verified or False,
                health_score=account.health_score,
                ban_history_count=account.ban_count or 0
            )
            
            config = get_rate_limit_config(tier)
        
            # 2a. SECURITY: Enforce Min Delay between messages (Sequential Spacing)
            if account.last_message_sent:
                time_since_last = (datetime.utcnow() - account.last_message_sent).total_seconds()
                if time_since_last < config.min_delay_between_dms:
                    wait_time = config.min_delay_between_dms - time_since_last + 5 # +5s buffer
                    logger.warning(f"Account {account_id} sending too fast. Enforcing spacing. Wait {wait_time}s")
                    raise self.retry(countdown=wait_time)

            jitter = AdaptiveJitter(profile="normal")
            
            base_delay = config.min_delay_between_dms
            adaptive_delay = jitter.calculate_delay(
                action_type="dm",
                account_health=account.health_score,
                recent_success_rate=account.success_rate or 1.0,
                time_of_day=datetime.utcnow()
            )
            final_delay = max(base_delay, adaptive_delay)
            
            logger.info(
                f"Account {account_id} ({tier.value}): "
                f"Jitter calculated {final_delay:.1f}s. "
                f"Rescheduling (non-blocking)."
            )
            
            # Non-blocking wait: Retry with updated flag
            # We pass jitter_applied=True so next time check logic runs but jitter is skipped/minimal
            raise self.retry(
                countdown=final_delay, 
                kwargs={
                    "account_id": account_id, 
                    "recipient_username": recipient_username,
                    "message_content": message_content,
                    "campaign_id": campaign_id,
                    "jitter_applied": True
                }
            )
        
        # 5. Ejecutar envío
        # TODO: Implementar envío real con Playwright
        import time
        # Small technical delay just to be safe if jitter passed
        time.sleep(1.0) 
        
        success = True
        
        if success:
            # 6. Actualizar contadores
            account.messages_sent_today += 1
            account.last_message_sent = datetime.utcnow()
            account.last_activity = datetime.utcnow()
            
            # Reset contador diario si es un nuevo día
            if account.last_daily_reset and \
               (datetime.utcnow() - account.last_daily_reset).days >= 1:
                account.messages_sent_today = 1
                account.last_daily_reset = datetime.utcnow()
            
            db.commit()
            
            # --- PERSISTENCE: Create Message & Conversation Record ---
            from app.models.conversation import Conversation, ConversationStatus, MessageType
            import uuid
            
            # 1. Find Lead
            lead = db.query(Lead).filter(Lead.instagram_username == recipient_username).first()
            if lead:
                # 2. Find/Create Conversation
                conversation = db.query(Conversation).filter(
                    Conversation.account_id == account_id,
                    Conversation.lead_id == lead.id
                ).first()
                
                if not conversation:
                    conversation = Conversation(
                        id=str(uuid.uuid4()),
                        account_id=account_id,
                        lead_id=lead.id,
                        status=ConversationStatus.UNREAD,
                        created_at=datetime.utcnow(),
                        first_message_at=datetime.utcnow()
                    )
                    db.add(conversation)
                    db.flush() # get ID
                
                # 3. Create Message
                new_message = Message(
                    id=str(uuid.uuid4()),
                    conversation_id=conversation.id,
                    type=MessageType.SENT,
                    content=message_content, # The RENDERED content
                    is_sender=True,
                    sent_at=datetime.utcnow(),
                    created_at=datetime.utcnow()
                )
                db.add(new_message)
                
                # 4. Update Conversation Metadata
                conversation.last_message_at = datetime.utcnow()
                conversation.message_count += 1
                
                db.commit()
                logger.info(f"💾 Message saved to DB (ID: {new_message.id})")

            logger.info(
                f"✅ DM sent successfully to {recipient_username}."
            )
            
            return {
                "success": True,
                "warmup_phase": warmup_plan["phase"]
            }
        
    except Exception as exc:
        # Avoid retry loops on fatal errors
        if "warmup_daily_limit_reached" in str(exc) or "Retry" in str(type(exc)):
            raise exc
        logger.error(f"Error sending DM: {exc}")
        # Retry on unknown errors with backoff
        raise self.retry(exc=exc, countdown=300)
    
    finally:
        db.close()

@app.task
def initialize_warmup_for_account(account_id: str):
    """
    Inicializa el proceso de warmup para una cuenta
    Detecta automáticamente si la cuenta necesita warmup completo o acelerado
    """
    db = SessionLocal()
    
    try:
        account = db.query(Account).filter(Account.id == account_id).first()
        if not account:
            raise Exception(f"Account {account_id} not found")
        
        # Marcar inicio de warmup
        account.warmup_started_at = datetime.utcnow()
        account.status = AccountStatus.WARMING_UP
        
        # Calcular tier
        account_age_days = (datetime.utcnow() - account.created_at).days
        tier = calculate_account_tier(
            account_age_days=account_age_days,
            follower_count=account.follower_count or 0,
            is_verified=account.is_verified or False,
            health_score=account.health_score,
            ban_history_count=account.ban_count or 0
        )
        
        db.commit()
        
        warmup_service = WarmupStrategy(db)
        warmup_plan = warmup_service.get_warmup_plan(account)
        
        logger.info(
            f"🚀 Warmup initialized for account {account_id}\n"
            f"   Tier: {tier.value}\n"
            f"   Age: {account_age_days} days\n"
            f"   Phase: {warmup_plan['phase']}\n"
            f"   Day 1 limit: {warmup_plan['max_dms_today']} DMs\n"
            f"   Estimated completion: {warmup_plan['estimated_completion']}"
        )
        
        return {
            "success": True,
            "tier": tier.value,
            "warmup_plan": warmup_plan
        }
    
    finally:
        db.close()
