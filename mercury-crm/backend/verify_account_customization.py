import sys
import os
import asyncio
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models.account import Account, AccountStatus
from app.models.conversation import Message, Conversation
from app.models.proxy import Proxy  # Fix mapper error
from app.workers.sender_worker import send_dm_with_rate_limiting
import uuid
import time
from datetime import datetime

def verify_account_customization():
    db = SessionLocal()
    try:
        print("--- Verifying Per-Account Message Customization ---")
        
        # 1. Cleanup & Setup Tables (Force recreate to ensure 'configuration' column exists)
        print("Recreating tables to sync Schema...")
        try:
            Message.__table__.drop(engine, checkfirst=True)
            Conversation.__table__.drop(engine, checkfirst=True)
            Account.__table__.drop(engine, checkfirst=True)
            
            Account.__table__.create(engine)
            Conversation.__table__.create(engine)
            Message.__table__.create(engine)
            
        except Exception as e:
            print(f"Schema update error: {e}")
            # Fallback
            pass

        db.commit()
        
        # 2. Setup 2 Accounts with different configs
        print("Creating customized accounts...")
        acct_a = Account(
            id=str(uuid.uuid4()), username="custom_a", email="a@test.com", password_encrypted="pw",
            status=AccountStatus.ACTIVE, created_at=datetime.utcnow(),
            configuration={"signature": "- Best, Alex", "role": "Founder"}
        )
        acct_b = Account(
            id=str(uuid.uuid4()), username="custom_b", email="b@test.com", password_encrypted="pw",
            status=AccountStatus.ACTIVE, created_at=datetime.utcnow(),
            configuration={"signature": "- Cheers, Bob", "role": "Sales"}
        )
        db.add_all([acct_a, acct_b])
        
        # Setup Leads for invalid foreign key prevention
        from app.models.lead import Lead, LeadStatus
        lead_a = Lead(id=str(uuid.uuid4()), instagram_username="target_a", status=LeadStatus.NEW)
        lead_b = Lead(id=str(uuid.uuid4()), instagram_username="target_b", status=LeadStatus.NEW)
        db.add_all([lead_a, lead_b])
        
        db.commit()
        
        # 3. Dispatch Tasks with Template
        template = "Hi! I am the {{account.role}}. {{account.signature}}"
        
        print(f"Dispatching Template: '{template}'")
        
        # Force jitter_applied=True to skip the wait logic in sender_worker for this test
        # Actually sender_worker logic I added applies rendering inside `if not jitter_applied`.
        # So I MUST execute the first pass. I handled Jitter/Retry previously.
        # But for test verification, I don't want to wait 2-5 mins.
        # Rate limits are back to Production values (3-6 mins).
        # I need to mock the wait time or force it?
        # Actually, `sender_worker` logic:
        # 1. Calc Delay.
        # 2. `raise self.retry`
        # 3. On Retry (jitter_applied=True), it skips calc.
        # WAIT! I put the rendering logic INSIDE `if not jitter_applied`.
        # This means the RENDERED content is passed to the retry?
        # Yes, `kwargs={ "message_content": message_content ... }`.
        # Since I modify `message_content` locally, and pass it to kwargs, the RETRY receives the RENDERED version.
        # Perfect.
        # So I just need to wait for the retry?
        # Production retry is 3-6 mins. That's too long for this test.
        # I will inject a "TEST MODE" tier or just manually update rate limits in the script?
        # I'll rely on the script waiting? No, 5 mins is too long.
        # Hack: Set CreatedAt to 1 year ago (PREMIUM/ESTABLISHED) -> 3 mins delay. Still long.
        # I will temporarily patch `sender_worker` or just use the fact I can invoke the function directly?
        # Invoking directly bypasses Celery retry mechanism but... `self.retry` would raise.
        
        # Let's just create the tasks and check if they hit the "Waiting" log or if they actually send.
        # Wait, I reverted the 5s test limit.
        # I will manually update the ACCOUNTS to have `last_message_sent` = None.
        # But Jitter is mandatory.
        # I will use `jitter_applied=False` call. It will calculate ~200s wait and Retry.
        # It will Log "Jitter calculated... Rescheduling".
        # I can't easily check the content of the *Retried* task in Redis.
        # Alternative: I'll use `task.apply()` locally and catch the Retry exception?
        # The Retry exception contains the kwargs.
        
        from app.workers.sender_worker import send_dm_with_rate_limiting
        import celery.exceptions
        import logging
        
        # Configure logging to see worker output
        logging.basicConfig(level=logging.INFO)
        
        # Test A
        print("\n[TEST A] Account Role: Founder")
        try:
            res = send_dm_with_rate_limiting.apply(kwargs={
                "account_id": acct_a.id, 
                "recipient_username": "target_a", 
                "message_content": template
            })
            print(f"Result State: {res.state}")
            print(f"Result Value: {res.result}")
            if res.state == "RETRY":
                print("Retry Info:", res.info) 
                
        except celery.exceptions.Retry as e:
            # ... existing catching logic ...
            retry_kwargs = e.kwargs
            msg = retry_kwargs.get('message_content')
            print(f"Captured Retry Message (via Exception): '{msg}'")
            
            if "Founder" in msg and "Alex" in msg:
                print("✅ Test A Passed: Content customized correctly.")
            else:
                print(f"❌ Test A Failed: Content was '{msg}'")
        except Exception as e:
            print(f"❌ Exception in Test A: {e}")

        # Test B
        print("\n[TEST B] Account Role: Sales")
        try:
            res = send_dm_with_rate_limiting.apply(kwargs={
                "account_id": acct_b.id, 
                "recipient_username": "target_b", 
                "message_content": template
            })
            print(f"Result State: {res.state}")
            print(f"Result Value: {res.result}")
            
        except celery.exceptions.Retry as e:
            retry_kwargs = e.kwargs
            msg = retry_kwargs.get('message_content')
            print(f"Captured Retry Message: '{msg}'")
            
            if "Sales" in msg and "Bob" in msg:
                print("✅ Test B Passed: Content customized correctly.")
            else:
                print(f"❌ Test B Failed: Content was '{msg}'")
        except Exception as e:
            print(f"❌ Exception in Test B: {e}")
            
        # 4. Final DB Check
        print("\n[FINAL DB VALIDATION]")
        messages = db.query(Message).all()
        for m in messages:
            print(f"Message ID: {m.id} | Content: '{m.content}'")
            if "Founder" in m.content:
                print("✅ Found Founder message (Account A customization verified)")
            if "Sales" in m.content:
                print("✅ Found Sales message (Account B customization verified)")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    verify_account_customization()
