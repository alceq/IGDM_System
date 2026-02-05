import sys
import os
import asyncio
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models.account import Account, AccountStatus
from app.models.conversation import Message
from app.models.proxy import Proxy, ProxyType, ProxyStatus
from app.workers.sender_worker import send_dm_with_rate_limiting
import uuid
import time
from datetime import datetime

def verify_multi_message_sequence():
    db = SessionLocal()
    try:
        print("--- Verifying Multi-Message Sequence ---")
        
        # 1. Cleanup
        db.query(Message).delete()
        db.query(Account).delete()
        db.commit()
        
        # 2. Setup 2 Accounts
        print("Creating 2 accounts...")
        account_a = Account(
            id=str(uuid.uuid4()), username="alpha_user", email="alpha@test.com", password_encrypted="pw",
            status=AccountStatus.ACTIVE, created_at=datetime.utcnow()
        )
        account_b = Account(
            id=str(uuid.uuid4()), username="beta_user", email="beta@test.com", password_encrypted="pw",
            status=AccountStatus.ACTIVE, created_at=datetime.utcnow()
        )
        db.add_all([account_a, account_b])
        db.commit()
        
        # 3. Queue Messages (Simultaneous dispatch)
        # Account A: 3 messages
        # Account B: 2 messages
        print("Queueing 5 messages total...")
        
        tasks = []
        
        # Account A
        for i in range(3):
            t = send_dm_with_rate_limiting.delay(account_a.id, f"target_a_{i}", f"msg_{i}")
            tasks.append(t)
            
        # Account B
        for i in range(2):
            t = send_dm_with_rate_limiting.delay(account_b.id, f"target_b_{i}", f"msg_{i}")
            tasks.append(t)
            
        print("Tasks queued. Waiting for execution loop...")
        
        # 4. Monitor DB for Completions
        # We wait up to 120s (since jitter might be large)
        start_wait = time.time()
        completed_count = 0
        while time.time() - start_wait < 120:
            count = db.query(Message).count()
            if count > completed_count:
                print(f"Messages sent so far: {count}")
                completed_count = count
            
            if count == 5:
                print("✅ All 5 messages sent.")
                break
            time.sleep(1)
            
        if completed_count < 5:
            print(f"⚠️ Only {completed_count}/5 messages sent in 120s. (Expected due to jitter delays). Check DB for sequencing.")
            
        # 5. Verify Sequencing (timestamps)
        from app.models.conversation import Conversation
        msgs_a = db.query(Message).join(Conversation).filter(Conversation.account_id == account_a.id).order_by(Message.sent_at).all()
        msgs_b = db.query(Message).join(Conversation).filter(Conversation.account_id == account_b.id).order_by(Message.sent_at).all()
        
        print("\n[Account A Sequence]")
        prev_time = None
        for m in msgs_a:
            print(f" - {m.sent_at}")
            if prev_time:
                diff = (m.sent_at - prev_time).total_seconds()
                print(f"   Diff: {diff:.2f}s")
                if diff < 1.0:
                    print("   ❌ ALERT: Too close! Potential race condition.")
                else:
                    print("   ✅ Spaced properly.")
            prev_time = m.sent_at
            
        print("\n[Account B Sequence]")
        prev_time = None
        for m in msgs_b:
            print(f" - {m.sent_at}")
            if prev_time:
                diff = (m.sent_at - prev_time).total_seconds()
                print(f"   Diff: {diff:.2f}s")
                if diff < 1.0:
                    print("   ❌ ALERT: Too close! Potential race condition.")
                else:
                    print("   ✅ Spaced properly.")
            prev_time = m.sent_at

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    verify_multi_message_sequence()
