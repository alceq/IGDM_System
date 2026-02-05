import sys
import os
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models.account import Account, AccountStatus
from app.models.proxy import Proxy
from app.services.warmup_strategy import WarmupStrategy
from app.core.rate_limits import calculate_account_tier
from app.utils.jitter import AdaptiveJitter
import uuid
import time
from datetime import datetime, timedelta

def verify_compliance():
    db = SessionLocal()
    try:
        print("--- Verifying Compliance & Human Behavior ---")
        
        # 1. Setup a Test Account
        account_id = str(uuid.uuid4())
        account = Account(
            id=account_id,
            username="test_behavior_user",
            email="test_behavior@example.com",
            password_encrypted="dummy_encrypted_password",
            created_at=datetime.utcnow() - timedelta(days=2), # 2 days old
            messages_sent_today=0,
            status=AccountStatus.ACTIVE,
            health_score=100.0
        )
        db.add(account)
        db.commit()
        
        # 2. Verify Warmup Strategy
        print("\n[Warmup Strategy]")
        warmup = WarmupStrategy(db)
        plan = warmup.get_warmup_plan(account)
        print(f"Account Age: 2 days -> Phase: {plan.get('phase')}")
        print(f"Daily Limit: {plan.get('max_dms_today')}")
        
        # Assertions for a new account
        if plan.get('phase') == 'warmup_aggressive' or plan.get('max_dms_today') <= 20: # Assuming logic for new accounts
             print("✅ Warmup logic correctly restricts new account.")
        else:
             print(f"❌ Unexpected warmup plan for new account: {plan}")

        # 3. Verify Rate Limiting & Tier calculation
        print("\n[Rate Limiting]")
        tier = calculate_account_tier(
            account_age_days=2,
            follower_count=50,
            is_verified=False,
            health_score=100,
            ban_history_count=0
        )
        print(f"Calculated Tier: {tier}")
        if tier.value == "new": # Assuming 'new' or 'risk' based on logic
            print("✅ Tier calculation correct for low-trust account.")

        # 4. Verify Jitter (Human Behavior)
        print("\n[Human Behavior - Jitter]")
        jitter = AdaptiveJitter(profile="normal")
        
        delays = []
        print("Simulating 5 delay calculations...")
        for i in range(5):
            delay = jitter.calculate_delay(
                action_type="dm",
                account_health=100,
                recent_success_rate=1.0,
                time_of_day=datetime.utcnow()
            )
            delays.append(delay)
            print(f"   Delay {i+1}: {delay:.2f}s")
            
        # Check variance
        if len(set(delays)) == len(delays):
            print("✅ Jitter verified: Delays are variable (non-robotic).")
        else:
            print("❌ Jitter failed: Delays are identical.")
            
        avg_delay = sum(delays) / len(delays)
        print(f"   Average Delay: {avg_delay:.2f}s")

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        # Cleanup
        db.query(Account).filter(Account.id == account_id).delete()
        db.commit()
        db.close()

if __name__ == "__main__":
    verify_compliance()
